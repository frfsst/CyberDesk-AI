PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS asset(
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, criticality TEXT NOT NULL CHECK(criticality IN ('alta','media','bassa')));
CREATE TABLE IF NOT EXISTS alert(
    id INTEGER PRIMARY KEY, asset_id INTEGER NOT NULL REFERENCES asset,
    severity TEXT NOT NULL CHECK(severity IN ('alta','media','bassa')), title TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS incident(
    id INTEGER PRIMARY KEY, alert_id INTEGER NOT NULL UNIQUE REFERENCES alert,
    status TEXT NOT NULL CHECK(status IN ('aperto','chiuso')));

CREATE TABLE IF NOT EXISTS dismissal(
    alert_id INTEGER PRIMARY KEY REFERENCES alert(id),
    reason TEXT NOT NULL DEFAULT 'falso positivo' CHECK(reason='falso positivo'),
    closed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TRIGGER IF NOT EXISTS reject_assigned_alert
BEFORE INSERT ON dismissal
WHEN EXISTS (SELECT 1 FROM incident WHERE alert_id=NEW.alert_id)
BEGIN
    SELECT RAISE(ABORT, 'Alert già associato a un incidente');
END;

CREATE TRIGGER IF NOT EXISTS reject_dismissed_alert
BEFORE INSERT ON incident
WHEN EXISTS (SELECT 1 FROM dismissal WHERE alert_id=NEW.alert_id)
BEGIN
    SELECT RAISE(ABORT, 'Alert già chiuso per falso positivo');
END;
