"""Misura del consumo delle sessioni Claude (Metodo Yaoki R04, punti N.5 e N.6; base di M.4).

Legge in sola lettura i registri locali di Claude Code (~/.claude/projects/*/*.jsonl). Per ogni
sessione degli ultimi giorni: titolo, contesto massimo raggiunto (token in ingresso di una risposta:
input + cache creata + cache letta), percentuale sulla finestra del modello, e se è nata come copia
di un'altra sessione (contiene messaggi con l'identificativo di un'altra sessione).
Non legge né stampa il testo delle conversazioni (SICUREZZA.md, Regola 9).

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/misura_sessioni.py [--giorni 7]
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import percorsi
import testi

ROOT = Path(__file__).resolve().parents[2]
LIMITE = 50  # N.5: over ~50% of context the session is closed and restarted from the files
# Context window per model, only where measured (get_usage of the app, 12/10: claude-opus-5-5 = 1.000.000).
# Unknown model: tokens only, no invented percent.
FINESTRE = {"claude-opus-5-5": 1_000_000}
REGISTRI = percorsi.memoria()


def session_stats(path: Path) -> dict:
    """One session file: its own replies' max input context, model, title, last time, copied-from id."""
    sid, title, ai_title, best, model, last, foreign = path.stem, None, None, 0, None, None, {}
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        other = d.get("sessionId")
        if other and other != sid:
            foreign[other] = foreign.get(other, 0) + 1
            continue
        if d.get("type") == "custom-title":
            title = d.get("customTitle") or title
        elif d.get("type") == "ai-title":
            ai_title = d.get("aiTitle") or ai_title
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        u = msg.get("usage") if d.get("type") == "assistant" else None
        if u:
            tokens = u.get("input_tokens", 0) + u.get("cache_creation_input_tokens", 0) + u.get("cache_read_input_tokens", 0)
            if tokens >= best:
                best, model = tokens, msg.get("model") or model
        if d.get("timestamp"):
            when = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
            last = max(last, when) if last else when
    window = FINESTRE.get(model or "")
    pct = round(best * 100 / window) if window and best else None
    return {"id": sid, "titolo": title or ai_title or testi.messaggio("script.misura_sessioni.untitled", ROOT),
            "modello": model, "max_token": best,
            "percento": pct, "oltre": bool(pct is not None and pct > LIMITE), "ultimo": last,
            "copia_di": max(foreign, key=foreign.get) if foreign else None}


def measure(folder: Path, now: datetime, days: int = 7) -> list[dict]:
    """Sessions with own activity in the last `days` days, highest context first."""
    since = now - timedelta(days=days)
    rows = [session_stats(p) for p in sorted(folder.rglob("*.jsonl")) if "subagents" not in p.parts]
    rows = [r for r in rows if r["ultimo"] and r["ultimo"] >= since and r["max_token"]]
    return sorted(rows, key=lambda r: r["max_token"], reverse=True)


def main(argv: list[str]) -> int:
    """Print the measure in plain words."""
    sys.stdout.reconfigure(encoding="utf-8")
    days = int(argv[argv.index("--giorni") + 1]) if "--giorni" in argv else 7
    rows = measure(REGISTRI, datetime.now(timezone.utc), days)
    print(testi.messaggio("script.misura_sessioni.header", ROOT, days=days, n=len(rows), limit=LIMITE))
    for r in rows:
        pct = f"{r['percento']:>3}%" if r["percento"] is not None else "  ? "
        mark = "✗" if r["oltre"] else ("·" if r["percento"] is None else "✓")
        copia = testi.messaggio("script.misura_sessioni.copy_suffix", ROOT, id=r["copia_di"][:8]) if r["copia_di"] else ""
        print(testi.messaggio("script.misura_sessioni.row", ROOT, mark=mark, pct=pct,
                              tokens=f"{testi.numero(r['max_token'], ROOT):>9}", day=f"{r['ultimo']:%d/%m}",
                              title=r["titolo"][:50], copy=copia))
    oltre, copie = [r for r in rows if r["oltre"]], [r for r in rows if r["copia_di"]]
    ignote = sum(r["percento"] is None for r in rows)
    print(testi.messaggio("script.misura_sessioni.legend", ROOT, limit=LIMITE, unknown=ignote))
    print(testi.messaggio("script.misura_sessioni.esito", ROOT, over=len(oltre), limit=LIMITE, copies=len(copie)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
