"""Guardia della cartella (Metodo Yaoki R04, punto G.25): una cartella per sessione.

La radice condivisa (la cartella delle Regie) resta su main: un commit lì su un altro ramo è il segno
che una sessione di lavoro o una IA esterna ci sta lavorando invece di usare un worktree (visto il 18/10:
11 commit di un'altra Regia finiti sul ramo di D.6). Prima di 'cartella_blocco_dal' (guardia.json) la guardia
avvisa soltanto, poi blocca. In un worktree nessun limite.
Un commit che mette insieme file di aree diverse (Metodo e PJ-*, o due PJ-*) dà solo un avviso:
in stage condiviso le righe di un'altra Regia finiscono nel commit sbagliato (5baec2a).

Uso: .githooks/pre-commit chiama  sh _infra/metodo/lancia.sh _infra/metodo/guardia_cartella.py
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
MAIN_BRANCH = "main"
PROJECT = re.compile(r"^(PJ-[^/]+)/")


def is_main_folder(repo: Path) -> bool:
    """True for the shared main folder, False for a worktree added with git worktree add."""
    git_dir = git(repo, "rev-parse", "--absolute-git-dir").strip()
    common = git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir").strip()
    return bool(git_dir) and Path(git_dir).resolve() == Path(common).resolve()


def main_branch(repo: Path) -> str:
    """The principal branch of the repository: origin's HEAD if known, else main, else master (N.19 parte 5)."""
    head = git(repo, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD").strip()
    if head:
        return head.split("/", 1)[-1]
    for name in (MAIN_BRANCH, "master"):
        if git(repo, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}").strip():
            return name
    return MAIN_BRANCH


def check_branch(repo: Path, conf: dict, today: date) -> Decision:
    """Verdict on the branch the commit is made on (nothing is written)."""
    branch = git(repo, "branch", "--show-current").strip()
    principal = main_branch(repo)
    if not branch or branch == principal or not is_main_folder(repo):
        return Decision("consenti")
    reason = _msg("script.guardia_cartella.wrong_branch", branch=branch, principal=principal)
    blocco_dal = date.fromisoformat(conf.get("cartella_blocco_dal", "9999-12-31"))
    return Decision("blocca" if today >= blocco_dal else "avvisa", reason)


def mixed_areas(repo: Path) -> str:
    """Warning text when the staged files belong to more than one area, '' otherwise."""
    areas = set()
    for p in git(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMRD").splitlines():
        m = PROJECT.match(p)
        areas.add(m.group(1) if m else "Metodo")
    if len(areas) < 2:
        return ""
    return _msg("script.guardia_cartella.mixed_areas", areas=", ".join(sorted(areas)))


def main() -> int:
    """pre-commit entry point: exit BLOCK_CODE blocks the commit; warnings are printed and logged."""
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    repo = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").strip() or ".")
    conf = load(CONF_FILE, {})
    d = check_branch(repo, conf, judgement_day())
    mixed = mixed_areas(repo)
    for action, reason in ((d.action, d.reason), ("avvisa", mixed)):
        if action == "consenti" or not reason:
            continue
        LOG_FILE.parent.mkdir(exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as log:
            log.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}\t{action}\tG.25\t{reason}\n")
        if action == "blocca":
            print(_msg("script.guardia_cartella.blocked", reason=reason), file=sys.stderr)
            return BLOCK_CODE
        if reason is d.reason:
            print(_msg("script.guardia_cartella.warning_until", day=conf.get("cartella_blocco_dal"), reason=reason), file=sys.stderr)
        else:
            print(_msg("script.guardia_cartella.warning", reason=reason), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
