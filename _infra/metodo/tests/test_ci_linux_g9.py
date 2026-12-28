"""G.9 (lista METODO): ogni push e PR sul repository del Metodo passa in una CI di GitHub gli stessi controlli
degli hook; gli script del Metodo girano anche su Linux.

Trovato su Linux il 15/10: gli hook erano salvati senza il permesso di esecuzione (git li ignorava)
e chiamavano `py`, che fuori da Windows non esiste (guardia «guasta», commit consentito).
In CI la cartella del codice dei progetti (PJ-x/app) non c'è: un commit vero non è una PROVA FALSA.
"""
import pytest
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import guardia_prove  # noqa: E402
import testi  # noqa: E402

LIST = """# ACCETTAZIONE PROVA R01

## Fase C

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| C.1 | criterio | processo | da fare | 12/10 | criterio | |
"""
LIST_PATH = "docs/ACCETTAZIONE-PROVA-R01-12_10_2026.md"


def git(repo: Path, *a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, encoding="utf-8")


def hook_repo(tmp_path: Path) -> Path:
    """A repo with the real hooks and guards, blocking already active, and one list committed."""
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "prova")
    git(tmp_path, "config", "user.email", "prova@prova")
    shutil.copytree(ROOT / ".githooks", tmp_path / ".githooks")
    # Il bit eseguibile non si può dare per scontato nella copia (CI su Linux dal 09/12: git ignorava gli hook): lo rimettiamo.
    # Il test continua a provare che gli hook bloccano davvero; l'indice di git resta controllato da un altro test.
    for hook in ("pre-commit", "commit-msg"):
        (tmp_path / ".githooks" / hook).chmod(0o755)
    shutil.copytree(ROOT / "_infra" / "metodo", tmp_path / "_infra" / "metodo",
                    ignore=shutil.ignore_patterns("tests", "log", "__pycache__"))
    shutil.copytree(ROOT / "_infra" / "piano", tmp_path / "_infra" / "piano",
                    ignore=shutil.ignore_patterns("tests", "cache", "__pycache__"))
    (tmp_path / "_infra" / "metodo" / "guardia.json").write_text(json.dumps({"blocco_dal": "2000-01-01"}), encoding="utf-8")
    (tmp_path / LIST_PATH).parent.mkdir()
    (tmp_path / LIST_PATH).write_text(LIST, encoding="utf-8")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "base\n\nRegia: prova")
    git(tmp_path, "config", "core.hooksPath", ".githooks")
    return tmp_path


def test_hooks_are_executable_in_git():
    if not git(ROOT, "ls-files", ".githooks").stdout.strip():
        pytest.skip("solo nel banco di lavoro: .githooks (indice di git)")
    out = git(ROOT, "ls-files", "-s", ".githooks/pre-commit", ".githooks/commit-msg").stdout.splitlines()
    assert len(out) == 2
    for line in out:
        assert line.startswith("100755 "), line


def test_hooks_do_not_depend_on_the_windows_launcher():
    for hook in ("pre-commit", "commit-msg"):
        text = (ROOT / ".githooks" / hook).read_text(encoding="utf-8")
        assert "\npy " not in text and "  py " not in text, hook


def test_commit_msg_hook_really_blocks(tmp_path):
    r = hook_repo(tmp_path)
    f = r / LIST_PATH
    f.write_text(LIST.replace("da fare", "in lavorazione"), encoding="utf-8")
    git(r, "add", "-A")
    res = git(r, "commit", "-q", "-m", "docs: aggiorno la lista")
    assert res.returncode != 0, res.stderr
    assert "G.1" in res.stderr and "guasto" not in res.stderr.lower()


def test_pre_commit_hook_really_blocks_a_false_proof(tmp_path):
    r = hook_repo(tmp_path)
    f = r / LIST_PATH
    f.write_text(LIST.replace("| criterio |", "| criterio · commit:docs@0000000 |"), encoding="utf-8")
    git(r, "add", "-A")
    res = git(r, "commit", "-q", "-m", "docs: prova\n\nRegia: prova")
    assert res.returncode != 0, res.stderr
    assert "PROVA FALSA" in res.stderr


def test_project_list_without_code_folder_is_not_a_false_proof(tmp_path):
    """In CI PJ-x/app is not there: a code commit can't be checked, so it is a warning, not a block."""
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "t")
    git(tmp_path, "config", "user.email", "t@t")
    path = "PJ-prova/docs/ACCETTAZIONE-PROVA-R01-12_10_2026.md"
    (tmp_path / path).parent.mkdir(parents=True)
    (tmp_path / path).write_text(LIST, encoding="utf-8")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "init")
    (tmp_path / path).write_text(LIST.replace("| criterio |", "| criterio · commit:abc1234 · commit:docs@0000000 |"),
                                 encoding="utf-8")
    git(tmp_path, "add", "-A")
    blocks, warns = guardia_prove.check_staged(tmp_path, fetch=lambda run_id: None)
    assert any("commit:abc1234" in w and "PJ-prova/app" in w for w in warns), warns
    assert not any("commit:abc1234" in b for b in blocks), blocks
    assert any("commit:docs@0000000" in b for b in blocks), blocks  # the docs repo is here: still checked


def test_ci_replays_the_hooks_on_each_commit(tmp_path):
    r = hook_repo(tmp_path)
    git(r, "config", "--unset", "core.hooksPath")  # commits made without hooks, as on a PC that skipped them
    base = git(r, "rev-parse", "HEAD").stdout.strip()
    f = r / LIST_PATH
    f.write_text(LIST.replace("da fare", "in lavorazione"), encoding="utf-8")
    git(r, "commit", "-qam", "docs: senza dichiarazione")
    (r / "nota.md").write_text("ciao\n", encoding="utf-8")
    git(r, "add", "-A")
    git(r, "commit", "-qm", "docs: nota")
    res = subprocess.run([sys.executable, str(ROOT / "_infra" / "metodo" / "ci_metodo.py"), f"{base}..HEAD"],
                         cwd=r, capture_output=True, text=True, encoding="utf-8")
    assert res.returncode == 1, res.stdout + res.stderr
    assert "docs: senza dichiarazione" in res.stdout and "G.1" in res.stdout
    assert testi.messaggio("script.ci_metodo.result", n=1, total=2) in res.stdout


def test_workflow_runs_on_linux_and_windows_with_read_only_rights():
    # U.4: Windows è in un secondo workflow (parte solo per script, hook e CI): si leggono tutti e due
    wf = "".join((ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
                 for name in ("metodo.yml", "metodo-windows.yml"))
    for needed in ("push:", "pull_request:", "ubuntu-latest", "windows-latest", "contents: read", "ci_metodo.py"):
        assert needed in wf, needed
    assert "secrets." not in wf
