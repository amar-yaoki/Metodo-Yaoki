"""Prova del pilota per N.7 (Metodo Yaoki R04): ogni messaggio tra sessioni ha la sua conferma «LETTO».

Crea il registro finto di una Regia con cinque messaggi ricevuti e controlla che la macchina li
classifichi bene. Poi riassume il controllo vero (dettaglio: sh _infra/metodo/lancia.sh _infra/metodo/controlla_letto.py).
Non scrive nulla.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_letto.py
"""
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controlla_letto as cl  # noqa: E402
import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def got(sender: str, when: str, body: str) -> dict:
    text = f'<cross-session-message from="{sender}" name="{sender}">\n{body}\n</cross-session-message>'
    return {"type": "user", "sessionId": "regia", "timestamp": when, "message": {"content": text}}


def send(to: str, when: str, text: str) -> dict:
    return {"type": "assistant", "sessionId": "regia", "timestamp": when,
            "message": {"content": [{"type": "tool_use", "name": "SendMessage", "input": {"to": to, "message": text}}]}}


LOG = [
    got("C.10", "2026-10-13T10:00:00Z", "NOTA PER LA REGIA: C.20 rimandato alla v2"),
    send("C.10", "2026-10-13T10:01:00Z", "LETTO: C.20 rimandato alla v2. Lo segno."),
    got("H.3", "2026-10-13T11:00:00Z", "NOTA PER LA REGIA: H.3 provato"),
    send("H.3", "2026-10-13T11:30:00Z", "Ok, fatto"),
    got("Q.1", "2026-10-13T12:00:00Z", "Nota a metà lavoro: Q.1 bloccato"),
    got("C.10", "2026-10-13T13:00:00Z", "LETTO: grazie"),
]
# (sender, what it is, expected outcome)
CASES = [
    ("C.10", "script.prova_letto.case_c10", "letto"),
    ("H.3", "script.prova_letto.case_h3", "risposta senza LETTO"),
    ("Q.1", "script.prova_letto.case_q1", "senza risposta"),
]


def main() -> int:
    """Run the cases, then summarise the real check."""
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="prova-letto-") as tmp:
        (Path(tmp) / "regia.jsonl").write_text("\n".join(json.dumps(e) for e in LOG), encoding="utf-8")
        rows = cl.check(Path(tmp), datetime(2026, 10, 14, tzinfo=timezone.utc))
    out = {r["da"]: r["esito"] for r in rows}
    shown = {sender: testi.messaggio(cl.ESITO_CHIAVI[esito], ROOT) for sender, esito in out.items()}
    ok = True
    print(testi.messaggio("script.prova_letto.header", ROOT))
    for sender, what, expected in CASES:
        good = out.get(sender) == expected
        ok &= good
        print(testi.messaggio("script.prova_letto.case_line", ROOT,
                              mark="✓" if good else "✗", what=testi.messaggio(what, ROOT),
                              outcome=shown.get(sender, testi.messaggio("script.prova_letto.not_seen", ROOT))))
    good = len(rows) == 3
    ok &= good
    print(testi.messaggio("script.prova_letto.extra_line", ROOT, mark="✓" if good else "✗"))
    real = cl.check(cl.REGISTRI, datetime.now(timezone.utc))
    bad = [r for r in real if r["esito"] != "letto"]
    print(testi.messaggio("script.prova_letto.real_line", ROOT,
                          day=f"{cl.DAL:%d/%m}", n=len(real), bad=len(bad)))
    print(testi.messaggio("script.prova_letto.esito_ok" if ok else "script.prova_letto.esito_bad", ROOT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
