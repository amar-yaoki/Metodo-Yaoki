"""G.12 (lista METODO): in CI le guardie G.1 e G.7 giudicano un commit con la data del commit, non con quella
di oggi: un commit che in locale ha avvisato non diventa blocco quando la CI rigira.

Trovato in G.9 (15/10): ci_metodo.py rigioca gli hook e le guardie usavano date.today(); dal 19/10
una PR rigirata sarebbe diventata rossa su commit che al momento del commit avevano solo avvisato.
Le date sono relative a oggi: «blocco_dal» è ieri, il commit vecchio è di tre giorni fa (come un
commit del 17/10 rigiocato il 20/10, con il blocco dal 19/10).
"""
import json
import os
import shutil
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CI = ROOT / "_infra" / "metodo" / "ci_metodo.py"
sys.path.insert(0, str(CI.parent))
import testi  # noqa: E402

# R.5: the words of ci_metodo.py in the language of the root (Italian in the workbench, English in the public copy)
OK, BLOCKED = (f"— {testi.messaggio(k)}" for k in ("script.ci_metodo.ok", "script.ci_metodo.blocked"))
ONE_OF_TWO = testi.messaggio("script.ci_metodo.result", n=1, total=2)

TODAY = date.today()
BLOCCO_DAL = TODAY - timedelta(days=1)
OLD = TODAY - timedelta(days=3)

LIST = """# ACCETTAZIONE PROVA R01

## Fase C

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| C.1 | criterio | processo | da fare | 12/10 | criterio | |
"""
LIST_PATH = "docs/ACCETTAZIONE-PROVA-R01-12_10_2026.md"


def git(repo: Path, *a: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8",
                          env={**os.environ, **(env or {})})


def dated(day: date) -> dict:
    """Environment that gives a commit this author and committer date."""
    stamp = f"{day.isoformat()}T12:00:00+02:00"
    return {"GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}


def hook_repo(tmp_path: Path) -> Path:
    """A repo with the real hooks and guards, blocking since yesterday, one list and a project CLAUDE.md."""
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "prova")
    git(tmp_path, "config", "user.email", "prova@prova")
    shutil.copytree(ROOT / ".githooks", tmp_path / ".githooks")
    shutil.copytree(ROOT / "_infra" / "metodo", tmp_path / "_infra" / "metodo",
                    ignore=shutil.ignore_patterns("tests", "log", "__pycache__"))
    shutil.copytree(ROOT / "_infra" / "piano", tmp_path / "_infra" / "piano",
                    ignore=shutil.ignore_patterns("tests", "cache", "__pycache__"))
    (tmp_path / "_infra" / "metodo" / "guardia.json").write_text(
        json.dumps({"blocco_dal": BLOCCO_DAL.isoformat()}), encoding="utf-8")
    (tmp_path / LIST_PATH).parent.mkdir()
    (tmp_path / LIST_PATH).write_text(LIST, encoding="utf-8")
    (tmp_path / "PJ-x").mkdir()
    (tmp_path / "PJ-x" / "CLAUDE.md").write_text("# X\n", encoding="utf-8")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "base\n\nRegia: prova", env=dated(OLD - timedelta(days=1)))
    return tmp_path


def undeclared_list_commit(r: Path, day: date, state: str) -> None:
    """A list change without 'Punto:'/'Regia:' (G.1), committed without hooks on that day."""
    (r / LIST_PATH).write_text(LIST.replace("da fare", state), encoding="utf-8")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", f"docs: lista {state}", env=dated(day))


def stale_state_commit(r: Path, day: date, word: str) -> None:
    """A stale state added to a project CLAUDE.md (G.7), committed without hooks on that day."""
    with (r / "PJ-x" / "CLAUDE.md").open("a", encoding="utf-8") as f:
        f.write(f"Fase {word}: COMPLETATA\n")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", f"docs: stato {word}", env=dated(day))


def replay(r: Path, base: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(CI), f"{base}..HEAD"], cwd=r, capture_output=True, text=True,
                          encoding="utf-8")


def block(stdout: str, title: str) -> str:
    """The replay output of the commit with this title (its line and the indented hook text)."""
    lines = stdout.splitlines()
    start = next(i for i, l in enumerate(lines) if title in l and not l.startswith(" "))
    end = next((i for i in range(start + 1, len(lines)) if not lines[i].startswith(" ")), len(lines))
    return "\n".join(lines[start:end])


def test_ci_judges_g1_with_the_commit_date(tmp_path):
    r = hook_repo(tmp_path)
    base = git(r, "rev-parse", "HEAD").stdout.strip()
    undeclared_list_commit(r, OLD, "in lavorazione")      # before blocco_dal: warned when committed
    undeclared_list_commit(r, TODAY, "provato")           # since blocco_dal: blocked
    res = replay(r, base)
    old, new = block(res.stdout, "docs: lista in lavorazione"), block(res.stdout, "docs: lista provato")
    assert OK in old and "AVVISO" in old and "G.1" in old, res.stdout
    assert BLOCKED in new and "BLOCCATO" in new and "G.1" in new, res.stdout
    assert ONE_OF_TWO in res.stdout and res.returncode == 1, res.stdout


def test_ci_judges_g7_with_the_commit_date(tmp_path):
    r = hook_repo(tmp_path)
    base = git(r, "rev-parse", "HEAD").stdout.strip()
    stale_state_commit(r, OLD, "vecchia")
    stale_state_commit(r, TODAY, "nuova")
    res = replay(r, base)
    old, new = block(res.stdout, "docs: stato vecchia"), block(res.stdout, "docs: stato nuova")
    assert OK in old and "AVVISO" in old and "G.7" in old, res.stdout
    assert BLOCKED in new and "BLOCCATO" in new and "G.7" in new, res.stdout
    assert ONE_OF_TWO in res.stdout and res.returncode == 1, res.stdout


def test_local_commit_still_judged_with_today(tmp_path):
    """Locally (no CI) nothing changes: a commit that says it is old is judged on today, and blocked."""
    r = hook_repo(tmp_path)
    git(r, "config", "core.hooksPath", ".githooks")
    (r / LIST_PATH).write_text(LIST.replace("da fare", "in lavorazione"), encoding="utf-8")
    git(r, "add", "-A")
    res = git(r, "commit", "-q", "-m", "docs: lista", env=dated(OLD))
    assert res.returncode != 0 and "BLOCCATO" in res.stderr and "G.1" in res.stderr, res.stderr
    with (r / "PJ-x" / "CLAUDE.md").open("a", encoding="utf-8") as f:
        f.write("Fase: COMPLETATA\n")
    git(r, "checkout", "-q", "--", LIST_PATH)
    git(r, "add", "-A")
    res = git(r, "commit", "-q", "-m", "docs: stato", env=dated(OLD))
    assert res.returncode != 0 and "BLOCCATO" in res.stderr and "G.7" in res.stderr, res.stderr
