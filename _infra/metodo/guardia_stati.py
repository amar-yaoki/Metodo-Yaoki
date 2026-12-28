"""Guardia degli stati che invecchiano (Metodo Yaoki R04, punto G.7).

Lo stato dei lavori sta solo nella lista ACCETTAZIONE (R03). Stati e numeri scritti altrove
(«STAND-BY», «COMPLETATA», «447 test», «v2.0.0», «alembic 0049») invecchiano e dicono il falso.
Il pre-commit del repo documentale chiama questa guardia: nelle righe AGGIUNTE dal commit a
    CLAUDE.md, AGENTS.md, PJ-*/CLAUDE.md, PJ-*/AGENTS.md, _docs/PROGETTI.md, _backup-claude-memory/*.md
cerca le regole di .githooks/stati-patterns.txt; le righe che contengono una frase di
.githooks/stati-eccezioni.txt passano. Prima di 'blocco_dal' (guardia.json, come G.1) avvisa soltanto.
In CI (G.12) il giorno del giudizio è la data del commit rigiocato, come in G.1.
N.19: nelle liste ACCETTAZIONE una riga AGGIUNTA con uno stato fuori dall'elenco del nucleo (§2) segue la stessa strada (avviso, poi blocco).
G.49: nella tabella Obiettivo 8+ un punto inesistente, NON approvato o superato che entra col commit segue la stessa strada.
Le righe già scritte non bloccano: l'elenco completo lo dà  sh _infra/metodo/lancia.sh _infra/metodo/stati_vecchi.py

Uso: .githooks/pre-commit chiama  sh _infra/metodo/lancia.sh _infra/metodo/guardia_stati.py
"""
import re
import sys
from datetime import date, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from guardia import BLOCK_CODE, Decision, _msg, git, judgement_day, load  # noqa: E402

CONF_FILE = HERE / "guardia.json"
LOG_FILE = HERE / "log" / "guardia.log"
LISTS = re.compile(r"(^|/)ACCETTAZIONE-[^/]*-R\d+-[^/]*\.md$")
ROW_ID = re.compile(r"^\+\|\s*([^|(]+?)\s*(?:\([^|]*\))?\s*\|")
WATCHED = re.compile(r"^((PJ-[^/]+/)?(CLAUDE|AGENTS)\.md|_docs/PROGETTI\.md|_backup-claude-memory/[^/]+\.md)$")


def rules(repo: Path, name: str) -> list[re.Pattern]:
    """Case-insensitive regexes from .githooks/<name> of the repository, else from the copy next to the guard (one per line, # = comment)."""
    f = next((c for c in (repo / ".githooks" / name, HERE / name) if c.exists()), repo / ".githooks" / name)
    out = []
    for line in f.read_text(encoding="utf-8").splitlines() if f.exists() else []:
        line = line.strip()
        if line and not line.startswith("#"):
            try:
                out.append(re.compile(line, re.IGNORECASE))
            except re.error:
                pass
    return out


def hits(line: str, pats: list[re.Pattern], excs: list[re.Pattern]) -> list[str]:
    """Stale words found in one line (none if the line matches an exception)."""
    if any(e.search(line) for e in excs):
        return []
    return [m.group(0) for p in pats for m in [p.search(line)] if m]


def unknown_states(repo: Path, path: str) -> list[str]:
    """N.19: rows ADDED by the staged change of a list whose state is not in the list of states (nucleo §2)."""
    sys.path.insert(0, str(HERE.parent / "piano"))
    import gen_piano
    added = set()
    for line in git(repo, "diff", "--cached", "-U0", "--", path).splitlines():
        m = ROW_ID.match(line) if line.startswith("+") and not line.startswith("+++") else None
        if m:
            added.add(m.group(1))
    data = gen_piano.parse(git(repo, "show", f":{path}"))
    return [_msg("script.guardia_stati.unknown_state", file=path, item=it["id"], state=it["stato_testo"])
            for sec in data["sections"] for it in sec["items"] if it["stato"] == "altro" and it["id"] in added]


def bad_goal_points(repo: Path, path: str) -> list[str]:
    """G.49: points missing, NOT approved or superseded that enter the Obiettivo 8+ table with the staged change (the ones of HEAD do not block)."""
    sys.path.insert(0, str(HERE.parent / "piano"))
    import gen_piano
    import obiettivo
    before = {(area, p) for area, p, _ in obiettivo.punti_non_validi(gen_piano.parse(git(repo, "show", f"HEAD:{path}")))}
    return [f"{path}: {area} → {p} ({state or '—'})"
            for area, p, state in obiettivo.punti_non_validi(gen_piano.parse(git(repo, "show", f":{path}"))) if (area, p) not in before]


def check_staged(repo: Path, conf: dict, today: date) -> Decision:
    """Verdict on the lines added by the staged changes of repo (nothing is written)."""
    pats, excs = rules(repo, "stati-patterns.txt"), rules(repo, "stati-eccezioni.txt")
    found, states, points = [], [], []
    staged = git(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR").splitlines()
    for path in (p for p in staged if LISTS.search(p)):
        states += unknown_states(repo, path)
        points += bad_goal_points(repo, path)
    for path in (p for p in staged if WATCHED.match(p)):
        diff = git(repo, "diff", "--cached", "-U0", "--", path)
        for line in diff.splitlines():
            if line.startswith("+") and not line.startswith("+++"):
                for word in hits(line[1:], pats, excs):
                    found.append(f"{path}: «{word}»")
    if not found and not states and not points:
        return Decision("consenti")
    parts = []
    if found:
        parts.append(_msg("script.guardia_stati.stale", found="; ".join(found)))
    if states:
        parts.append(_msg("script.guardia_stati.unknown_states", found="; ".join(states)))
    if points:
        parts.append(_msg("script.guardia_stati.bad_goal_points", found="; ".join(points)))
    reason = " | ".join(parts)
    blocco_dal = date.fromisoformat(conf.get("blocco_dal", "9999-12-31"))
    return Decision("blocca" if today >= blocco_dal else "avvisa", reason)


def scan_all(repo: Path) -> list[tuple[str, int, str]]:
    """Every stale word already written in the watched files: (path, line number, word)."""
    pats, excs = rules(repo, "stati-patterns.txt"), rules(repo, "stati-eccezioni.txt")
    out = []
    for path in sorted(git(repo, "ls-files").splitlines()):
        if WATCHED.match(path) and (repo / path).is_file():
            for n, line in enumerate((repo / path).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                out += [(path, n, w) for w in hits(line, pats, excs)]
    return out


def main() -> int:
    """pre-commit entry point: exit BLOCK_CODE blocks the commit; warnings are printed and logged."""
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    repo = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or ".")
    conf = load(CONF_FILE, {})
    d = check_staged(repo, conf, judgement_day())
    if d.action == "consenti":
        return 0
    LOG_FILE.parent.mkdir(exist_ok=True)
    with LOG_FILE.open("a", encoding="utf-8") as log:
        log.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\t{d.action}\tG.7\t{d.reason}\n")
    if d.action == "blocca":
        print(_msg("script.guardia_stati.blocked", reason=d.reason), file=sys.stderr)
        return BLOCK_CODE
    print(_msg("script.guardia_stati.warning", day=conf.get("blocco_dal"), reason=d.reason), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
