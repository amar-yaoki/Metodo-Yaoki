"""N.5 e N.6 (lista METODO): la regola del consumo misurata sui registri delle sessioni Claude.

N.5: per ogni sessione il contesto massimo raggiunto (token in ingresso di una risposta: input +
cache creata + cache letta) diviso la finestra del modello; oltre il 50% la sessione è segnalata.
Modello con finestra sconosciuta: solo i token, nessuna percentuale inventata.
N.6: una sessione nata come copia contiene messaggi con l'identificativo di un'altra sessione.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import misura_sessioni as ms  # noqa: E402

NOW = datetime(2026, 10, 12, 20, 0, tzinfo=timezone.utc)


def reply(sid: str, when: str, tokens: int, model: str = "claude-opus-5-5") -> dict:
    return {"type": "assistant", "sessionId": sid, "timestamp": when,
            "message": {"model": model, "usage": {"input_tokens": 2, "cache_creation_input_tokens": 1000,
                                                  "cache_read_input_tokens": tokens - 1002, "output_tokens": 50}}}


def write(folder: Path, sid: str, entries: list[dict]) -> None:
    (folder / f"{sid}.jsonl").write_text("\n".join(json.dumps(e) for e in entries) + "\n", encoding="utf-8")


def sessions(tmp_path: Path) -> list[dict]:
    write(tmp_path, "aaaa", [{"type": "custom-title", "customTitle": "Regia lunga", "sessionId": "aaaa"},
                             reply("aaaa", "2026-10-11T10:00:00Z", 300_000), reply("aaaa", "2026-10-11T18:00:00Z", 820_000)])
    write(tmp_path, "bbbb", [reply("aaaa", "2026-10-11T10:00:00Z", 300_000),  # copied from aaaa
                             {"type": "custom-title", "customTitle": "Q&A copia", "sessionId": "bbbb"},
                             reply("bbbb", "2026-10-11T19:00:00Z", 670_000)])
    write(tmp_path, "cccc", [{"type": "ai-title", "aiTitle": "Corta", "sessionId": "cccc"},
                             reply("cccc", "2026-10-12T09:00:00Z", 120_000)])
    write(tmp_path, "dddd", [reply("dddd", "2026-10-12T09:00:00Z", 150_000, model="claude-opus-4-6")])
    write(tmp_path, "eeee", [reply("eeee", "2026-09-01T09:00:00Z", 900_000)])  # outside the 7 days
    return ms.measure(tmp_path, NOW, days=7)


def by_id(rows: list[dict]) -> dict:
    return {r["id"]: r for r in rows}


def test_max_context_and_percent(tmp_path):
    rows = by_id(sessions(tmp_path))
    assert rows["aaaa"]["max_token"] == 820_000 and rows["aaaa"]["percento"] == 82
    assert rows["aaaa"]["titolo"] == "Regia lunga" and rows["cccc"]["titolo"] == "Corta"
    assert rows["aaaa"]["oltre"] and not rows["cccc"]["oltre"]


def test_copy_counts_only_its_own_replies(tmp_path):
    rows = by_id(sessions(tmp_path))
    assert rows["bbbb"]["copia_di"] == "aaaa" and rows["aaaa"]["copia_di"] is None
    assert rows["bbbb"]["max_token"] == 670_000


def test_unknown_window_gives_no_percent(tmp_path):
    rows = by_id(sessions(tmp_path))
    assert rows["dddd"]["percento"] is None and rows["dddd"]["oltre"] is False


def test_only_recent_sessions(tmp_path):
    assert "eeee" not in by_id(sessions(tmp_path))


def test_limit_is_50_percent():
    assert ms.LIMITE == 50
