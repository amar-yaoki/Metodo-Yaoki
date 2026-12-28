"""N.7 (lista METODO): ogni messaggio ricevuto da un'altra sessione ha come prima risposta un «LETTO».

Si leggono i registri locali delle sessioni Claude. Un messaggio ricevuto
(<cross-session-message from="local_…">) dal giorno della regola deve avere come prima risposta
verso il mittente (SendMessage con to = id o nome) un messaggio che comincia con «LETTO».
Un messaggio che comincia con «LETTO» non si conferma (niente giro infinito).
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_letto as cl  # noqa: E402

NOW = datetime(2026, 10, 14, 20, 0, tzinfo=timezone.utc)


def received(sid: str, when: str, sender: str, body: str, as_tool_result: bool = False) -> dict:
    text = f'Another Claude session sent a message:\n<cross-session-message from="{sender}" name="Regia">\n{body}\n</cross-session-message>'
    content = [{"type": "tool_result", "content": text}] if as_tool_result else text
    return {"type": "user", "sessionId": sid, "timestamp": when, "message": {"role": "user", "content": content}}


def queued(sid: str, when: str, sender: str, body: str) -> dict:
    """A message delivered while the session was working: saved as a queued command."""
    prompt = f'<cross-session-message from="{sender}" name="Regia">\n{body}\n</cross-session-message>'
    return {"type": "attachment", "sessionId": sid, "timestamp": when, "attachment": {"type": "queued_command", "prompt": prompt}}


def sent(sid: str, when: str, to: str, message: str) -> dict:
    return {"type": "assistant", "sessionId": sid, "timestamp": when,
            "message": {"content": [{"type": "tool_use", "name": "SendMessage", "input": {"to": to, "message": message}}]}}


def write(folder: Path, sid: str, entries: list[dict]) -> None:
    (folder / f"{sid}.jsonl").write_text("\n".join(json.dumps(e) for e in entries), encoding="utf-8")


def results(tmp_path: Path) -> dict:
    write(tmp_path, "s1", [
        received("s1", "2026-10-13T10:00:00Z", "local_a", "Nota: C.20 rimandato"),
        sent("s1", "2026-10-13T10:01:00Z", "local_a", "LETTO: C.20 rimandato. Segno e ti mando il commit"),
        received("s1", "2026-10-13T11:00:00Z", "local_b", "Nota: H.3 provato", as_tool_result=True),
        sent("s1", "2026-10-13T11:05:00Z", "Regia", "Fatto, commit abc"),          # replied, but not LETTO
        received("s1", "2026-10-13T12:00:00Z", "local_c", "Nota: Q.1 bloccato"),   # never answered
        received("s1", "2026-10-13T13:00:00Z", "local_a", "LETTO: grazie"),        # a LETTO is not confirmed
        received("s1", "2026-10-12T09:00:00Z", "local_d", "Prima della regola"),   # before the rule: not checked
        queued("s1", "2026-10-13T14:00:00Z", "local_e", "Seguito arrivato mentre lavoravi"),
        sent("s1", "2026-10-13T14:02:00Z", "local_e", "LETTO: il seguito"),
    ])
    return {r["da"]: r["esito"] for r in cl.check(tmp_path, NOW)}


def test_outcomes(tmp_path):
    assert results(tmp_path) == {"local_a": "letto", "local_b": "risposta senza LETTO", "local_c": "senza risposta", "local_e": "letto"}


def test_rule_starts_13_october():
    assert cl.DAL == datetime(2026, 10, 13, tzinfo=timezone.utc)
