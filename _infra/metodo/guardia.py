"""Guardia del Metodo Yaoki (R04, punto G.1, piano B): controllo al commit, per qualsiasi IA o persona.

Ogni commit che modifica una lista ACCETTAZIONE dichiara chi lo fa, con una riga nel messaggio:
    Punto: C.13        sessione di lavoro: può cambiare solo la riga C.13
    Regia: Prodotto       Regia del progetto: nessun limite
Senza dichiarazione il commit è fermato. Cambiare altre righe, aggiungerne, toccare Rotta o
intestazione con 'Punto:' è fermato. Prima di 'blocco_dal' (guardia.json) la guardia avvisa soltanto.

Piano B (12/10/2026, deciso dal pilota): un hook di Claude Code vale solo per Claude e non è scattato
nella prova in una sessione dell'app; il commit invece passa sempre da qui, chiunque lo faccia.

G.12 (15/10/2026): in CI (ci_metodo.py) il giorno del giudizio è la data del commit rigiocato,
passata nella variabile METODO_DATA_COMMIT; in locale è sempre oggi.

Uso: .githooks/commit-msg chiama  sh _infra/metodo/lancia.sh _infra/metodo/guardia.py <file del messaggio>
"""
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONF_FILE = HERE / "guardia.json"
LOG_FILE = HERE / "log" / "guardia.log"
# Only this code blocks: any other failure (a broken guard) lets the commit through with a warning (commit-msg).
BLOCK_CODE = 3
# G.12: set only by ci_metodo.py when it replays the hooks of a commit (its date, YYYY-MM-DD).
DATE_ENV = "METODO_DATA_COMMIT"
ALONE = (ImportError, OSError, AttributeError, KeyError, ValueError)  # R.5: no dictionary next to the copy, or an older one

LIST_NAME = re.compile(r"ACCETTAZIONE-[^/\\\s]*\.md$", re.IGNORECASE)
ROW_ID = re.compile(r"^\|\s*([A-Za-z]+[.\-]\d+[a-z]?)\s*(?:\([^)]*\))?\s*\|")
PUNTO = re.compile(r"^Punto:\s*(\S+)\s*$", re.IGNORECASE | re.MULTILINE)
REGIA = re.compile(r"^Regia:\s*\S.*$", re.IGNORECASE | re.MULTILINE)


@dataclass
class Decision:
    """The verdict of a guard: what to do and why."""
    action: str   # consenti | avvisa | blocca
    reason: str = ""


def _msg(key: str, **fields) -> str:
    """R.5: a line of the single dictionary, for the four guards; without it the key with its data: a guard never stops blocking for a word."""
    try:
        import testi
        return testi.messaggio(key, **fields)
    except ALONE:
        return f"{key}: {fields}"


def rows(text: str) -> tuple[dict[str, str], list[str]]:
    """Split a list into {row id: line} and the other (non-row) lines."""
    by_id, other = {}, []
    for line in text.splitlines():
        m = ROW_ID.match(line)
        if m and not set(line.replace("|", "").strip()) <= set("-: "):
            by_id[m.group(1)] = line
        else:
            other.append(line)
    return by_id, other


def changed(before: str, after: str) -> tuple[set[str], bool]:
    """Row ids added, removed or changed, and whether any non-row line changed."""
    b, bo = rows(before)
    a, ao = rows(after)
    ids = {k for k in b.keys() | a.keys() if b.get(k) != a.get(k)}
    return ids, [l.rstrip() for l in bo] != [l.rstrip() for l in ao]


def git(repo: Path, *args: str) -> str:
    """Output of a git command in repo ('' when it fails, e.g. file not in HEAD)."""
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    return r.stdout if r.returncode == 0 else ""


def check_commit(repo: Path, message: str, conf: dict, today: date) -> Decision:
    """Verdict on the staged changes of repo for this commit message (nothing is written)."""
    lists = [p for p in git(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMRD").splitlines()
             if LIST_NAME.search(p)]
    if not lists or REGIA.search(message):
        return Decision("consenti")
    m = PUNTO.search(message)
    if not m:
        reason = _msg("script.guardia.no_declaration")
    else:
        punto, problems = m.group(1), []
        for path in lists:
            ids, other = changed(git(repo, "show", f"HEAD:{path}"), git(repo, "show", f":{path}"))
            foreign = sorted(i for i in ids if i != punto)
            if foreign:
                problems.append(_msg("script.guardia.foreign_rows", file=Path(path).name, rows=", ".join(foreign)))
            if other:
                problems.append(_msg("script.guardia.outside_table", file=Path(path).name))
        if not problems:
            return Decision("consenti")
        reason = _msg("script.guardia.only_own_row", item=punto, problems="; ".join(problems))
    blocco_dal = date.fromisoformat(conf.get("blocco_dal", "9999-12-31"))
    return Decision("blocca" if today >= blocco_dal else "avvisa", reason)


def judgement_day() -> date:
    """G.12: the day a commit is judged on: today, or in CI the date of the replayed commit."""
    try:
        return date.fromisoformat(os.environ.get(DATE_ENV, ""))
    except ValueError:
        return date.today()


def load(path: Path, default: dict) -> dict:
    """JSON file or the default when missing/broken."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def main(argv: list[str]) -> int:
    """commit-msg entry point: exit BLOCK_CODE blocks the commit; warnings are printed and logged."""
    sys.stderr.reconfigure(errors="replace")  # a console that can't print a character must not break the guard
    repo = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or ".")
    message = Path(argv[0]).read_text(encoding="utf-8", errors="replace") if argv else ""
    conf = load(CONF_FILE, {})
    d = check_commit(repo, message, conf, judgement_day())
    if d.action == "consenti":
        return 0
    LOG_FILE.parent.mkdir(exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as log:
        log.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\t{d.action}\tG.1\t{d.reason}\n")
    if d.action == "blocca":
        print(_msg("script.guardia.blocked", reason=d.reason), file=sys.stderr)
        return BLOCK_CODE
    print(_msg("script.guardia.warning", day=conf.get("blocco_dal"), reason=d.reason), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
