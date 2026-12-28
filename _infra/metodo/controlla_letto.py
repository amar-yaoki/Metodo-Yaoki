"""Conferma di lettura tra sessioni (Metodo Yaoki R04, punto N.7).

Legge in sola lettura i registri locali di Claude Code (~/.claude/projects/*/*.jsonl). Per ogni
messaggio ricevuto da un'altra sessione (<cross-session-message from="local_…">) dal giorno della
regola, guarda la prima risposta verso il mittente (SendMessage con to = id o nome):
    letto                 la prima risposta comincia con «LETTO»
    risposta senza LETTO  ha risposto, ma senza conferma
    senza risposta        nessuna risposta
Un messaggio che comincia con «LETTO» non si conferma. Vede solo le sessioni Claude di questo PC.
Stampa mittente, data e le prime parole del messaggio, mai il testo intero.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_letto.py [--giorni 7]
"""
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import percorsi
import testi

ROOT = Path(__file__).resolve().parents[2]
DAL = datetime(2026, 10, 13, tzinfo=timezone.utc)  # N.7 approved by the pilot 12/10, checked from the next day
REGISTRI = percorsi.memoria()
MSG = re.compile(r'<cross-session-message from="([^"]+)"(?: name="([^"]*)")?>\s*(.*?)\s*</cross-session-message>', re.DOTALL)


def texts(content) -> list[str]:
    """All text inside a user entry: plain string, text blocks, tool results (also nested)."""
    if isinstance(content, str):
        return [content]
    out = []
    for b in content or []:
        if isinstance(b, dict):
            out += texts(b.get("content")) if b.get("type") == "tool_result" else [b.get("text") or ""]
    return out


def session_messages(path: Path) -> list[dict]:
    """Messages received in one session, with the outcome of the first reply to their sender."""
    sid, received, seen = path.stem, [], set()
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if d.get("sessionId") not in (None, sid) or not d.get("timestamp"):
            continue  # copied from another session
        when = datetime.fromisoformat(d["timestamp"].replace("Z", "+00:00"))
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        att = d.get("attachment") if isinstance(d.get("attachment"), dict) else {}
        if d.get("type") in ("user", "attachment"):
            # «attachment»: a message delivered while the session was working (queued command)
            for text in texts(msg.get("content")) if d.get("type") == "user" else texts(att.get("prompt")):
                for sender, name, body in MSG.findall(text):
                    key = (sender, body[:200])
                    if key in seen or body.startswith("LETTO"):
                        continue
                    seen.add(key)
                    received.append({"sessione": sid, "da": sender, "nome": name, "quando": when,
                                     "inizio": " ".join(body.split()[:8]), "esito": "senza risposta"})
        elif d.get("type") == "assistant":
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "SendMessage":
                    to, text = (b.get("input") or {}).get("to", ""), (b.get("input") or {}).get("message", "")
                    for r in received:
                        if r["esito"] == "senza risposta" and to.split(" [")[0] in (r["da"], r["nome"]) and r["quando"] <= when:
                            r["esito"] = "letto" if text.lstrip().startswith("LETTO") else "risposta senza LETTO"
    return received


def check(folder: Path, now: datetime, days: int = 7) -> list[dict]:
    """Received messages from max(DAL, now - days), oldest first."""
    since = max(DAL, now - timedelta(days=days))
    rows = [r for p in sorted(folder.rglob("*.jsonl")) if "subagents" not in p.parts for r in session_messages(p)]
    return sorted((r for r in rows if r["quando"] >= since), key=lambda r: r["quando"])


ESITO_CHIAVI = {"letto": "script.controlla_letto.outcome_read",
                "risposta senza LETTO": "script.controlla_letto.outcome_reply_no_letto",
                "senza risposta": "script.controlla_letto.outcome_no_reply"}


def main(argv: list[str]) -> int:
    """Print the check in plain words."""
    sys.stdout.reconfigure(encoding="utf-8")
    days = int(argv[argv.index("--giorni") + 1]) if "--giorni" in argv else 7
    rows = check(REGISTRI, datetime.now(timezone.utc), days)
    print(testi.messaggio("script.controlla_letto.received_header", ROOT,
                          giorno=f"{max(DAL, datetime.now(timezone.utc) - timedelta(days=days)):%d/%m}",
                          n=len(rows)))
    for r in rows:
        esito = testi.messaggio(ESITO_CHIAVI[r["esito"]], ROOT)
        mark = "✓" if r["esito"] == "letto" else "✗"
        print(testi.messaggio("script.controlla_letto.row_line", ROOT, mark=mark,
                              quando=f"{r['quando']:%d/%m %H:%M}", nome=r["nome"] or r["da"],
                              inizio=r["inizio"], esito=esito))
    bad = [r for r in rows if r["esito"] != "letto"]
    print(testi.messaggio("script.controlla_letto.esito", ROOT, ok=len(rows) - len(bad), tot=len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
