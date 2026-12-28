"""Sigla con titolo anche in chat (Metodo Yaoki R04, punto G.30): hook Stop di Claude Code.

Il modo Easy (G.22) vuole ogni sigla di punto con il suo titolo: «M.8 — Piano leggero», mai «M.8» da sola.
A fine risposta questo hook legge dalla trascrizione il testo dell'ultima risposta (non i pensieri, non i
risultati degli strumenti). Se una sigla compare la PRIMA volta senza «— titolo» (o «– titolo»), blocca la fine
del turno e dice a Claude quali sigle riscrivere. Dopo la prima volta con il titolo, la sigla sola va bene.
G.33: una sigla che Claude ha già scritto con il titolo in una risposta precedente della stessa conversazione
non blocca più (il titolo scritto solo dal pilota non conta).
Non si guardano il codice tra backtick, i percorsi e i nomi di file (es. `BRIEF-METODO-G.28-…`).
Con `stop_hook_active` non blocca mai (niente giri infiniti); ogni errore di lettura = nessun blocco.

Uso (settings.json di Claude Code, hook «Stop»):
    py "$CLAUDE_PROJECT_DIR/_infra/metodo/controlla_sigle_chat.py"      riceve il JSON dell'hook su stdin
    py controlla_sigle_chat.py --testo <file>                 stampa le sigle senza titolo di un testo; codice 3 se ce ne sono
    py controlla_sigle_chat.py --conta [AAAA-MM-GG]           M.17: blocchi di quel giorno (oggi) per sessione, per il riassunto
M.20: se le ultime 3 sessioni registrate hanno più di 1 blocco ciascuna, il motivo chiede di riscrivere solo le righe
con la sigla (citate, poche e accorciate); il blocco resta sempre, e con storico insufficiente il motivo è quello di prima.
M.17: ogni blocco si scrive in `<temporanea>/metodo-yaoki/sigle-<giorno>.jsonl` (fuori dal repository).
"""
import json
import re
import sys
import tempfile
from datetime import date
from pathlib import Path

import testi

ROOT = Path(__file__).resolve().parents[2]
REFUSED_CODE = 3
FENCE = re.compile(r"```.*?```", re.S)
CODE = re.compile(r"`[^`\n]*`")
ITEM_ID = re.compile(r"(?<![\w./\\-])([A-Z]{1,2}\.\d{1,2}[a-z]?)(?!\w|\.\w)")
TITLE_AFTER = re.compile(r"^\**\s*[—–]\s+\S")
COUNT_DIR = Path(tempfile.gettempdir()) / "metodo-yaoki"  # M.17: outside every repository, like the pagella of N.27


def record(session: str, found: list[str], day: date | None = None) -> None:
    """M.17: one line per block (session, ids) in the file of the day; a write error never stops the hook."""
    day = day or date.today()
    try:
        COUNT_DIR.mkdir(parents=True, exist_ok=True)
        with (COUNT_DIR / f"sigle-{day.isoformat()}.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"sessione": session, "sigle": found}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def counts(day: date) -> dict[str, int]:
    """M.17: blocks per session in the file of the day (empty if there is none)."""
    out: dict[str, int] = {}
    f = COUNT_DIR / f"sigle-{day.isoformat()}.jsonl"
    for line in (f.read_text(encoding="utf-8").splitlines() if f.is_file() else []):
        try:
            session = json.loads(line)["sessione"]
        except (ValueError, KeyError, TypeError):
            continue
        out[session] = out.get(session, 0) + 1
    return out


def recent_counts(limit: int = 3) -> list[int]:
    """M.20: blocks of the last `limit` recorded sessions (by day, then order of writing); [] if unreadable."""
    last: dict[str, int] = {}  # session -> blocks; a session is moved to the end each time it writes
    try:
        for f in sorted(COUNT_DIR.glob("sigle-*.jsonl")):
            for line in f.read_text(encoding="utf-8").splitlines():
                try:
                    session = json.loads(line)["sessione"]
                except (ValueError, KeyError, TypeError):
                    continue
                last[session] = last.pop(session, 0) + 1
    except (OSError, ValueError):
        return []
    return list(last.values())[-limit:]


def rewrite_only_lines(recent: list[int], limit: int = 3) -> bool:
    """M.20: True when the last `limit` sessions all have more than 1 block (too few sessions = False)."""
    return len(recent) >= limit and all(n > 1 for n in recent[-limit:])


def sigla_lines(text: str, found: list[str], most: int = 3, width: int = 120) -> list[str]:
    """M.20: the lines of the text that contain one of the bare IDs, a few and shortened."""
    out = []
    for line in text.splitlines():
        if any(re.search(rf"(?<![\w./\\-]){re.escape(item)}(?!\w)", line) for item in found):
            line = line.strip()
            out.append(line if len(line) <= width else line[:width - 1] + "…")
    return out[:most]


def _mentions(text: str):
    """(item ID, has «— title» right after it) for every ID in the text, code spans and paths left out."""
    clean = CODE.sub(" ", FENCE.sub(" ", text))
    for m in ITEM_ID.finditer(clean):
        yield m.group(1), bool(TITLE_AFTER.match(clean[m.end():]))


def bare_ids(text: str) -> list[str]:
    """Item IDs whose first mention in the text has no «— title» right after it, in order of appearance."""
    seen: set[str] = set()
    bare = []
    for item, titled in _mentions(text):
        if item in seen:
            continue
        seen.add(item)
        if not titled:
            bare.append(item)
    return bare


def is_prompt(row: dict) -> bool:
    """True for a message typed by the user (not a tool result)."""
    content = (row.get("message") or {}).get("content")
    if isinstance(content, str):
        return True
    return isinstance(content, list) and not any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content)


def _split(transcript: Path) -> tuple[list[dict], list[dict]]:
    """Transcript rows (JSONL) before and after the last user prompt."""
    rows = []
    for line in Path(transcript).read_text(encoding="utf-8").splitlines():
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    start = max((i for i, r in enumerate(rows) if r.get("type") == "user" and is_prompt(r)), default=-1)
    return rows[:max(start, 0)], rows[start + 1:]


def _texts(rows: list[dict]) -> str:
    """The visible text Claude wrote in these rows (no thinking, no tool calls or results)."""
    texts = []
    for r in rows:
        content = (r.get("message") or {}).get("content") if r.get("type") == "assistant" else None
        if isinstance(content, list):
            texts += [b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"]
    return "\n".join(texts)


def last_reply(transcript: Path) -> str:
    """The visible text Claude wrote after the last user prompt in a Claude Code transcript (JSONL)."""
    return _texts(_split(transcript)[1])


def titled_before(transcript: Path) -> set[str]:
    """G.33: item IDs Claude already wrote with «— title» in an earlier reply of the same conversation."""
    return {item for item, titled in _mentions(_texts(_split(transcript)[0])) if titled}


def main(argv: list[str]) -> int:
    """Command line: see the module docstring."""
    sys.stdout.reconfigure(encoding="utf-8")
    if argv[:1] == ["--testo"] and len(argv) > 1:
        found = bare_ids(Path(argv[1]).read_text(encoding="utf-8"))
        for item in found:
            print(testi.messaggio("script.controlla_sigle_chat.item_untitled", ROOT, item=item))
        return REFUSED_CODE if found else 0
    if argv[:1] == ["--conta"]:
        day = date.fromisoformat(argv[1]) if len(argv) > 1 else date.today()
        per_session = counts(day)
        print(testi.messaggio("script.controlla_sigle_chat.counts_header", ROOT,
                              n=sum(per_session.values()), giorno=day.isoformat())
              + "".join(testi.messaggio("script.controlla_sigle_chat.counts_row", ROOT, sessione=s, n=n)
                        for s, n in per_session.items()))
        return 0
    try:
        payload = json.loads(sys.stdin.read() or "{}")
        if payload.get("stop_hook_active"):
            return 0
        path = Path(payload["transcript_path"])
        known = titled_before(path)
        reply = last_reply(path)
        found = [item for item in bare_ids(reply) if item not in known]
    except (OSError, ValueError, KeyError, TypeError):
        return 0
    if found:
        sigle = ", ".join(found)
        reason = testi.messaggio("script.controlla_sigle_chat.reason", ROOT, sigle=sigle)
        if rewrite_only_lines(recent_counts()):  # M.20
            quoted = " | ".join(sigla_lines(reply, found))
            reason = testi.messaggio("script.controlla_sigle_chat.reason_lines", ROOT,
                                     sigle=sigle, lines=quoted)
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))
        if payload.get("session_id"):  # only a real session counts (tests and manual runs have none)
            record(str(payload["session_id"]), found)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
