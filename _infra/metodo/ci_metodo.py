"""CI del Metodo Yaoki (R04, punto G.9): gli stessi controlli degli hook, su ogni commit di un push o di una PR.

Per ogni commit dell'intervallo, in una cartella temporanea (git worktree), ricrea lo stato del momento
del commit (HEAD = commit precedente, file preparati = il commit) e lancia gli hook di quel commit:
    .githooks/pre-commit                 segreti, prove false (P.10), stati che invecchiano (G.7)
    .githooks/commit-msg <messaggio>     dichiarazione nelle liste (G.1), Kernel (K.1)
G.12: le guardie con una data (G.1, G.7) giudicano il commit con la sua data (METODO_DATA_COMMIT), non con
quella di oggi: un commit che in locale ha avvisato non diventa blocco quando la CI rigira.
Stesse regole, stessi messaggi, stessi codici: un hook che blocca blocca anche qui; un controllo
guasto («ATTENZIONE: …», «WARNING: …») resta un avviso. Si saltano, con un messaggio, i commit di merge (in locale
non passano dal pre-commit) e il primo commit del repository (non ha un commit precedente).
I controlli che chiedono file fuori dal repo (codice dei progetti, CI di altri repo) danno un avviso.

Uso:
    sh _infra/metodo/lancia.sh _infra/metodo/ci_metodo.py <base>..<head>     (python3 su Linux; codice 1 = almeno un commit bloccato)
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import testi  # noqa: E402

_msg = testi.messaggio  # R.5: the lines of the single dictionary
# the outcome stays the same word inside the script; what is printed follows the language
OUTCOMES = {"ok": "script.ci_metodo.ok", "bloccato": "script.ci_metodo.blocked", "guasto": "script.ci_metodo.broken",
            "saltato": "script.ci_metodo.skipped"}
# R.5: how a hook of any commit says that a check is broken: in Italian (also the hooks before R.5), in English, without the dictionary
BROKEN = ("ATTENZIONE:", "WARNING:", "hooks.broken")


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace")


def bash() -> str:
    """bash for the hooks (on Windows the one shipped with Git, as when git runs them)."""
    found = shutil.which("bash")
    if sys.platform == "win32":
        git_exe = shutil.which("git")
        for cand in ([Path(git_exe).resolve().parents[1] / "bin" / "bash.exe"] if git_exe else []):
            if cand.is_file():
                return str(cand)
    return found or "bash"


def replay(repo: Path, sha: str) -> dict:
    """Run both hooks as they ran (or should have run) when sha was committed."""
    info = git(repo, "log", "-1", "--format=%h%x1f%P%x1f%cs%x1f%s", sha).stdout.strip().split("\x1f")
    short, parents, day, title = info[0], info[1].split(), info[2], info[3]
    out = {"commit": short, "titolo": title, "esito": "ok", "testo": ""}
    if len(parents) != 1:
        out["esito"] = "saltato"
        out["testo"] = _msg("script.ci_metodo.merge") if parents else _msg("script.ci_metodo.first_commit")
        return out
    tmp = Path(tempfile.mkdtemp(prefix="ci-metodo-"))
    work = tmp / "wt"
    try:
        r = git(repo, "worktree", "add", "-q", "--detach", str(work), sha)
        if r.returncode != 0:
            return {**out, "esito": "guasto", "testo": r.stderr.strip()}
        git(work, "reset", "-q", "--soft", parents[0])
        msg = tmp / "COMMIT_EDITMSG"
        msg.write_text(git(repo, "log", "-1", "--format=%B", sha).stdout, encoding="utf-8")
        texts, blocked = [], False
        for hook, args in (("pre-commit", []), ("commit-msg", [str(msg)])):
            if not (work / ".githooks" / hook).is_file():
                texts.append(_msg("script.ci_metodo.no_hook", hook=hook))
                continue
            h = subprocess.run([bash(), f".githooks/{hook}", *args], cwd=work, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", env={**os.environ, "METODO_DATA_COMMIT": day})
            text = (h.stdout + h.stderr).strip()
            texts.append(_msg("script.ci_metodo.hook_code", hook=hook, code=h.returncode) + (f"\n{text}" if text else ""))
            blocked |= h.returncode != 0
        out["testo"] = "\n".join(texts)
        if blocked:
            out["esito"] = "bloccato"
        elif any(mark in out["testo"] for mark in BROKEN):
            out["esito"] = "guasto"
        return out
    finally:
        git(repo, "worktree", "remove", "--force", str(work))
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv: list[str]) -> int:
    """Replay the hooks on every commit of the range; exit 1 when at least one commit is blocked."""
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if len(argv) != 1:
        print(_msg("script.ci_metodo.usage"))
        return 2
    repo = Path(git(Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip() or ".")
    r = git(repo, "rev-list", "--reverse", argv[0])
    if r.returncode != 0:
        print(_msg("script.ci_metodo.bad_range", commits=argv[0], error=r.stderr.strip()))
        return 2
    shas = r.stdout.split()
    results = [replay(repo, sha) for sha in shas]
    for c in results:
        mark = {"ok": "✓", "bloccato": "✗", "guasto": "!", "saltato": "-"}[c["esito"]]
        print(f"{mark} {c['commit']} {c['titolo']} — {_msg(OUTCOMES[c['esito']])}")
        for line in c["testo"].splitlines():
            print(f"     {line}")
        if c["esito"] == "guasto":
            print(_msg("script.ci_metodo.warning", commit=c["commit"]))
        elif c["esito"] == "bloccato":
            print(_msg("script.ci_metodo.error", commit=c["commit"], title=c["titolo"]))
    blocked = sum(c["esito"] == "bloccato" for c in results)
    print(_msg("script.ci_metodo.result", n=blocked, total=len(results)))
    return 1 if blocked else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
