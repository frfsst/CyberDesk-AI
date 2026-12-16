from pathlib import Path
import os
import sqlite3
from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field, BaseModel

Id = Annotated[int, Field(gt=0, strict=True)]
Severity = Literal["alta", "media", "bassa"]


class Alert(BaseModel):
    id: int
    asset_id: int
    severity: Severity
    title: str


class AlertDetail(Alert):
    incident_id: int | None
    reason: str | None
    closed_at: str | None


class AlertPage(BaseModel):
    result: list[Alert]
    total: int
    page: int
    pages: int


class Asset(BaseModel):
    id: int
    name: str
    criticality: Severity


class Incident(BaseModel):
    id: int
    alert_id: int
    status: Literal["aperto", "chiuso"]


class IncidentRow(Incident):
    asset: str
    title: str


class Desk:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        scripts = Path(__file__).resolve().parent / "database"
        schema = (scripts / "schema.sql").read_text(encoding="utf-8")
        seed = (scripts / "seed.sql").read_text(encoding="utf-8")
        # Il seed inserisce solo righe mancanti, senza riaprire incidenti chiusi.
        with self.db:
            self.db.executescript(schema + "\nBEGIN;\n" + seed + "COMMIT;")

    def one(self, sql, key):
        row = self.db.execute(sql, (key,)).fetchone()
        if row is None:
            raise ValueError("ID inesistente o stato incompatibile")
        return dict(row)

    def list_alerts(self, severity: Severity | None = None, page: Id = 1) -> AlertPage:
        """Elenca gli alert da gestire, 10 per pagina. Filtro facoltativo per gravità."""
        # Il conteggio e le righe devono riferirsi alla stessa fotografia della coda.
        rows = self.db.execute("""
            WITH queue AS (
                SELECT * FROM alert WHERE id NOT IN (SELECT alert_id FROM incident)
                AND id NOT IN (SELECT alert_id FROM dismissal)
                AND (? IS NULL OR severity=?)
            )
            SELECT totals.n, batch.* FROM (SELECT count(*) AS n FROM queue) AS totals
            LEFT JOIN (SELECT * FROM queue ORDER BY id LIMIT 10 OFFSET ?) AS batch ON 1
            ORDER BY batch.id
        """, (severity, severity, (page - 1) * 10)).fetchall()
        total = rows[0]["n"]
        return AlertPage(result=[Alert(**row) for row in rows if row["id"] is not None],
                         total=total, page=page, pages=(total+9)//10)

    def get_alert(self, alert_id: Id) -> AlertDetail:
        """Leggi un alert, incluso il riferimento al sistema coinvolto."""
        return AlertDetail(**self.one("""
            SELECT a.*, i.id AS incident_id, d.reason, d.closed_at
            FROM alert a LEFT JOIN incident i ON i.alert_id=a.id
            LEFT JOIN dismissal d ON d.alert_id=a.id
            WHERE a.id=?
        """, alert_id))

    def dismiss_alert(self, alert_id: Id) -> AlertDetail:
        """Chiudi un alert libero per falso positivo senza creare un incidente."""
        with self.db:
            # Ricontrola lo stato sotto lock dopo il tempo trascorso alla conferma.
            self.db.execute("BEGIN IMMEDIATE")
            alert = self.get_alert(alert_id)
            if alert.incident_id is not None:
                raise ValueError(f"Alert già associato all’incidente {alert.incident_id}")
            if alert.reason:
                raise ValueError("Alert già chiuso per falso positivo")
            self.db.execute("INSERT INTO dismissal(alert_id) VALUES (?)", (alert_id,))
            return self.get_alert(alert_id)

    def get_asset(self, asset_id: Id) -> Asset:
        """Consulta nome e criticità di un sistema."""
        return Asset(**self.one("SELECT * FROM asset WHERE id=?", asset_id))

    def list_incidents(self, status: Literal["aperto", "chiuso"] | None = None) -> list[IncidentRow]:
        """Elenca gli incidenti con sistema e titolo dell’alert. Stato facoltativo."""
        rows = self.db.execute("""
            SELECT i.id, i.alert_id, i.status, s.name AS asset, a.title
            FROM incident i
            JOIN alert a ON a.id = i.alert_id
            JOIN asset s ON s.id = a.asset_id
            WHERE ? IS NULL OR i.status = ?
            ORDER BY i.id
        """, (status, status))
        return [IncidentRow(**row) for row in rows]

    def get_incident(self, incident_id: Id) -> Incident:
        """Verifica lo stato di un incidente."""
        return Incident(**self.one("SELECT * FROM incident WHERE id=?", incident_id))

    def open_incident(self, alert_id: Id) -> Incident:
        """Apri un incidente per un alert privo di incidente."""
        try:
            with self.db:
                return Incident(**self.one("""
                    INSERT INTO incident(alert_id,status) VALUES (?,'aperto') RETURNING *
                """, alert_id))
        except sqlite3.IntegrityError as exc:
            if "falso positivo" in str(exc):
                raise ValueError("Alert già chiuso per falso positivo") from None
            raise ValueError("Alert assente o già associato") from None

    def close_incident(self, incident_id: Id) -> Incident:
        """Chiudi un incidente aperto."""
        # Il filtro sullo stato impedisce di confermare due volte chiusura.
        with self.db:
            return Incident(**self.one("""
                UPDATE incident SET status='chiuso'
                WHERE id=? AND status='aperto' RETURNING *
            """, incident_id))


if __name__ == "__main__":
    desk = Desk(os.getenv("DESK_DB", "soc.sqlite"))
    server = FastMCP("CyberDesk", log_level="ERROR")
    for action in (desk.list_alerts, desk.get_alert, desk.get_asset, desk.dismiss_alert,
                   desk.get_incident, desk.list_incidents, desk.open_incident, desk.close_incident):
        server.tool()(action)
    server.run()
