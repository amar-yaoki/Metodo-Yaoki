"""Guardia del push (Metodo Yaoki R04, punto G.54): su main solo codice provato, di qualsiasi Regia.

La cartella è condivisa: un push porta via anche i commit delle altre sessioni. La guardia guarda tutti i commit che partono
verso `main`; se uno tocca `_infra` o `.githooks` il push passa solo con:
    la suite     un rapporto di suite.py verde e completo, committato tra i commit che partono, girato su un commit che lo contiene
    l'ok         METODO_OK_PUSH="<nome> <gg/mm>" con la data di oggi: è una dichiarazione, si scrive solo dopo il sì del pilota
Altrimenti si ferma (codice 3) e dice quali commit mancano di prova. Un push con soli documenti, liste e riassunti passa.
Un'unione conta solo se il suo codice è diverso da quello di ogni ramo unito. Il primo commit di un repository (la copia
appena installata) passa, come in ci_metodo.py; gli altri rami passano: li prova la CI della PR.

Uso: .githooks/pre-push chiama  sh _infra/metodo/lancia.sh _infra/metodo/guardia_push.py <remoto>
(le righe dei rami arrivano da git sullo standard input)
"""
import json
import os
import re
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from guardia import BLOCK_CODE, LOG_FILE, Decision, _msg, git, judgement_day  # noqa: E402

OK_ENV = "METODO_OK_PUSH"
MAIN = "refs/heads/main"
CODE = ("_infra", ".githooks")
REPORT = re.compile(r"^_docs/suite/SUITE-([0-9a-f]{7,40})\.json$")
OK = re.compile(r"^\s*\S.*\s(\d\d/\d\d)\s*$")


def leaving(repo: Path, remote: str, local: str, old: str) -> list[str]:
    """The arguments of git rev-list for the commits that this push takes to the remote."""
    known = old.strip("0") and git(repo, "rev-parse", "--verify", "-q", f"{old}^{{commit}}")
    return [local, "--not", *([old] if known else [f"--remotes={remote}"])]


class Blind(Exception):
    """A.14: git did not answer about a commit of this push."""


def readable(repo: Path, commit: str) -> str:
    """The commit, when git can walk it; else Blind."""
    if subprocess.run(["git", "-C", str(repo), "rev-list", "--objects", "-1", commit], capture_output=True).returncode != 0:
        raise Blind(commit[:8])
    return commit


def code_commits(repo: Path, span: list[str]) -> list[str]:
    """The leaving commits whose code is different from the code of every parent (the first commit of a repository is out)."""
    found = []
    for line in git(repo, "rev-list", "--full-history", "--parents", *span, "--", *CODE).splitlines():
        commit = line.split()[0]
        parents = git(repo, "rev-parse", f"{commit}^@").split()  # --parents rewrites them when paths are given
        if parents and all(git(repo, "diff", "--name-only", p, commit, "--", *CODE).strip() for p in parents):
            found.append(commit)
    return found


def green_suites(repo: Path, tip: str, span: list[str]) -> list[str]:
    """The leaving commits with a complete green report of suite.py, committed in the tip."""
    commits = git(repo, "rev-list", *span).split()
    green = []
    for path in git(repo, "ls-tree", "-r", "--name-only", tip, "--", "_docs/suite").splitlines():
        name = REPORT.match(path)
        full = next((c for c in commits if name and c.startswith(name[1])), None)
        if not full:
            continue
        try:
            data = json.loads(git(repo, "show", f"{tip}:{path}"))
            if (data["falliti"] == 0 and data["passati"] > 0 and data["comando"].endswith(" _infra")
                    and data["copie"]["esito"] != "ROSSO" and full.startswith(data["commit"])):
                green.append(full)
        except (ValueError, KeyError, TypeError, AttributeError):
            continue  # an unreadable report proves nothing
    return green


def contains(repo: Path, later: str, commit: str) -> bool:
    """True when commit is later or one of its ancestors."""
    return subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", commit, later], capture_output=True).returncode == 0


def check_push(repo: Path, remote: str, lines: str, ok: str, today: date) -> Decision:
    """Verdict on a push: lines are those git gives to pre-push (local ref, local sha, remote ref, remote sha)."""
    code: list[str] = []
    unproved: list[str] = []
    for local, ref, old in (line.split()[1:] for line in lines.splitlines() if len(line.split()) == 4):
        if ref != MAIN or not local.strip("0"):
            continue
        span = leaving(repo, remote, readable(repo, local), old)
        touched = code_commits(repo, span)
        suites = green_suites(repo, local, span) if touched else []
        code += touched
        unproved += [c for c in touched if not any(contains(repo, s, c) for s in suites)]
    if unproved:
        names = "\n".join("  " + git(repo, "log", "-1", "--format=%h %s", "--abbrev=8", c).strip() for c in unproved)
        return Decision("blocca", _msg("script.guardia_push.unproved", commits=names))
    said = OK.match(ok)
    if code and not (said and said[1] == f"{today:%d/%m}"):
        return Decision("blocca", _msg("script.guardia_push.no_ok", variable=OK_ENV, day=f"{today:%d/%m}"))
    return Decision("consenti", ok.strip() if code else "")


def main(argv: list[str]) -> int:
    """pre-push entry point: exit BLOCK_CODE stops the push; stops and pushes of code are logged."""
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    repo = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or ".")
    try:
        d = check_push(repo, argv[0] if argv else "origin", sys.stdin.read(), os.environ.get(OK_ENV, ""), judgement_day())
    except Blind as exc:
        print(_msg("script.guardia_push.blind", what=f"commit {exc}"), file=sys.stderr)
        return BLOCK_CODE
    if d.reason:
        LOG_FILE.parent.mkdir(exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as log:
            log.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\t{d.action}\tG.54\t{' '.join(d.reason.split())}\n")
    if d.action == "blocca":
        print(_msg("script.guardia_push.blocked", reason=d.reason), file=sys.stderr)
        return BLOCK_CODE
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
