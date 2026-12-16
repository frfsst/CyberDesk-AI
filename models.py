import json
import os
import re
from typing import Protocol

import httpx


# Evita che il modello locale ricopi una scheda come se fosse una decisione.
DECISION = {
    "oneOf": [
        {"type": "object", "properties": {"final": {"type": "string", "minLength": 1}},
         "required": ["final"], "additionalProperties": False},
        {"type": "object", "properties": {"tool": {"type": "string"}, "args": {"type": "object"}},
         "required": ["tool", "args"], "additionalProperties": False},
    ]
}


class Model(Protocol):
    def decide(self, messages: list) -> tuple[str, int | None]: ...


class Chat:
    def decide(self, messages):
        url = os.getenv("DESK_URL", "http://localhost:11434/v1/chat/completions")
        headers = {}
        if key := os.getenv("DESK_KEY"):
            headers["Authorization"] = "Bearer " + key
        # La generazione locale può richiedere piu tempo della connessione.
        timeout = httpx.Timeout(120, connect=5, read=float(os.getenv("DESK_READ_TIMEOUT", "120")))
        response_format = {"type": "json_object"}
        if os.getenv("DESK_LLAMA_CPP") == "1":
            response_format["schema"] = DECISION
        response = httpx.post(url, headers=headers, timeout=timeout, json={
            "model": os.getenv("DESK_MODEL", "qwen2.5:7b"),
            "messages": messages, "temperature": 0, "max_tokens": int(os.getenv("DESK_MAX_TOKENS", "220")),
            "response_format": response_format
        })
        response.raise_for_status()
        data = response.json()
        # Se il fornitore omette i consumi il log deve distnguerli da zero.
        self.usage = data.get("usage") or {}
        return data["choices"][0]["message"]["content"], self.usage.get("total_tokens")


class Demo:
    def decide(self, messages):
        return json.dumps(self.answer(messages), ensure_ascii=False), 0

    def answer(self, messages):
        question = messages[1]["content"].lower()
        if len(messages) > 2:
            result = json.loads(messages[-1]["content"])
            if "error" in result:
                return {"final": result["error"]}
            if question.startswith("analizza alert") and "asset_id" in result:
                return {"tool": "get_asset", "args": {"asset_id": result["asset_id"]}}
            return {"final": "Consultazione completata." if "status" not in result
                    else "Incidente " + result["status"]}

        if question.startswith("elenca alert"):
            args = {"severity": "alta"} if "alta" in question else {}
            if page := re.search(r"pagina (\d+)", question):
                args["page"] = int(page[1])
            return {"tool": "list_alerts", "args": args}
        commands = {
            "mostra alert": ("get_alert", "alert_id"),
            "analizza alert": ("get_alert", "alert_id"),
            "mostra asset": ("get_asset", "asset_id"),
            "mostra incidente": ("get_incident", "incident_id"),
            "apri incidente per alert": ("open_incident", "alert_id"),
            "chiudi incidente": ("close_incident", "incident_id")
        }
        for phrase, (tool, param) in commands.items():
            if match := re.fullmatch(phrase + r" (\d+)[.?]?", question):
                return {"tool": tool, "args": {param: int(match[1])}}
        if "incidente" in question:
            return {"final": "Specifica operazione e ID."}
        return {"final": "Richiesta fuori ambito."}
