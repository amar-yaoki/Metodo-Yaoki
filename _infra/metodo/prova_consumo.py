"""Prova del pilota per N.5 e N.6 (Metodo Yaoki R04): la regola del consumo misurata dalla macchina.

Crea registri finti di quattro sessioni in una cartella temporanea e controlla che la misura riconosca
la sessione oltre il 50%, quella sotto, la copia e il modello senza finestra misurata. Poi riassume la
misura vera degli ultimi 7 giorni (dettaglio: sh _infra/metodo/lancia.sh _infra/metodo/misura_sessioni.py). Non scrive nulla.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_consumo.py
"""
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import misura_sessioni as ms  # noqa: E402
import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def reply(sid: str, tokens: int, model: str = "claude-opus-5-5") -> dict:
    return {"type": "assistant", "sessionId": sid, "timestamp": "2026-10-12T10:00:00Z",
            "message": {"model": model, "usage": {"input_tokens": tokens}}}


SESSIONS = {
    "lunga": [reply("lunga", 820_000)],
    "copia": [reply("lunga", 300_000), reply("copia", 400_000)],
    "corta": [reply("corta", 120_000)],
    "altro": [reply("altro", 150_000, model="modello-senza-finestra")],
}
# (session, what it is, check on the measured row)
CASES = [
    ("lunga", "script.prova_consumo.case_long", lambda r: r["oltre"] and r["percento"] == 82),
    ("corta", "script.prova_consumo.case_short", lambda r: not r["oltre"] and r["percento"] == 12),
    ("copia", "script.prova_consumo.case_copy", lambda r: r["copia_di"] == "lunga" and r["percento"] == 40),
    ("altro", "script.prova_consumo.case_unknown", lambda r: r["percento"] is None),
]


def main() -> int:
    """Run the four cases, then summarise the real measure."""
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="prova-consumo-") as tmp:
        for sid, entries in SESSIONS.items():
            (Path(tmp) / f"{sid}.jsonl").write_text("\n".join(json.dumps(e) for e in entries), encoding="utf-8")
        rows = {r["id"]: r for r in ms.measure(Path(tmp), datetime(2026, 10, 12, 20, 0, tzinfo=timezone.utc))}
    ok = True
    print(testi.messaggio("script.prova_consumo.header", ROOT, limit=ms.LIMITE))
    for sid, what, check in CASES:
        good = sid in rows and check(rows[sid])
        ok &= good
        print(testi.messaggio("script.prova_consumo.case_line", ROOT,
                              mark="✓" if good else "✗", what=testi.messaggio(what, ROOT)))
    real = ms.measure(ms.REGISTRI, datetime.now(timezone.utc))
    oltre = [r for r in real if r["oltre"]]
    copie = [r for r in real if r["copia_di"]]
    print(testi.messaggio("script.prova_consumo.real_measure", ROOT, n=len(real),
                          over=len(oltre), limit=ms.LIMITE, copies=len(copie)))
    for r in oltre + [c for c in copie if c not in oltre]:
        copia = testi.messaggio("script.prova_consumo.copy_suffix", ROOT) if r["copia_di"] else ""
        print(testi.messaggio("script.prova_consumo.row", ROOT,
                              pct=r["percento"] if r["percento"] is not None else "?",
                              day=f"{r['ultimo']:%d/%m}", title=r["titolo"][:50], copy=copia))
    print(testi.messaggio("script.prova_consumo.esito_ok" if ok else "script.prova_consumo.esito_bad", ROOT))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
