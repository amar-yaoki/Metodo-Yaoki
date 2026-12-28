"""IA.3 (lista METODO): una consegna che tocca file fuori dal brief viene respinta da un controllo automatico.

`controlla_consegna.py --brief <brief> --base <rif> --ramo <ramo>` confronta i file toccati dal ramo
(`git diff --name-only <base>...<ramo>`, rinomine come vecchio + nuovo percorso) con la sezione «File ammessi» del brief
più la nota CONSEGNA stessa; con `--patch <file.patch>` li legge dalle righe `diff --git`. Un file fuori brief → codice 3
e il messaggio nomina tutti i file fuori brief. Brief senza «File ammessi» leggibili → codice 3. Senza `--brief` lo script
fa quello che faceva in IA.2. Il modulo `collaborazione-ia` dice di lanciare lo script (Regola 6 e passo 2).
"""
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "_infra" / "metodo" / "controlla_consegna.py"
MODULE = originali.percorso(ROOT, "_docs/metodo/collaborazione-ia/SKILL.md", "it")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_consegna_ia2 import GOOD, NAME  # noqa: E402  (same note as IA.2: one source)

BRANCH = "ia/deepseek-v3.2/Z.1"
NOTE_PATH = f"_interchange/{NAME}"
BRIEF = """# BRIEF METODO Z.1 — per deepseek-v3.2

## ID e criterio
- ID: Z.1

## File ammessi
Puoi creare o modificare **solo** questi file (percorsi esatti dalla radice del repository):
- `_infra/metodo/conta_righe.py`
- `_infra/metodo/tests/test_conta_righe_z1.py`

## File vietati
- nessun altro.
"""


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True, text=True).stdout


def commit(repo: Path, files: dict[str, str | None], message: str) -> None:
    """Write (or delete, value None) the given files and commit them."""
    for rel, body in files.items():
        path = repo / rel
        if body is None:
            git(repo, "rm", "-q", rel)
            continue
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        git(repo, "add", rel)
    git(repo, "commit", "-q", "-m", message)


def make_repo(tmp_path: Path) -> Path:
    """Temporary repo: `main` with a starting file, delivery branch checked out."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "prova@example.invalid")
    git(repo, "config", "user.name", "Prova")
    git(repo, "config", "core.hooksPath", "nessun-hook")
    commit(repo, {"README.md": "partenza\n", "_infra/metodo/vecchio.py": "x = 1\n"}, "partenza")
    git(repo, "switch", "-q", "-c", BRANCH)
    return repo


def deliver(repo: Path, extra: dict[str, str | None] | None = None) -> None:
    """The allowed files + the note, plus any extra change, on the delivery branch."""
    files = {
        "_infra/metodo/conta_righe.py": "print(1)\n",
        "_infra/metodo/tests/test_conta_righe_z1.py": "def test_z1():\n    assert True\n",
        NOTE_PATH: GOOD,
    }
    files.update(extra or {})
    commit(repo, files, "feat(z1): conta righe")


def write_brief(tmp_path: Path, text: str = BRIEF) -> Path:
    brief = tmp_path / "BRIEF-METODO-Z.1-deepseek-v3.2.md"
    brief.write_text(text, encoding="utf-8")
    return brief


def run(repo: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), NOTE_PATH, *extra], cwd=repo,
                          capture_output=True, text=True, encoding="utf-8")


def run_branch(repo: Path, brief: Path) -> subprocess.CompletedProcess:
    return run(repo, "--ramo", BRANCH, "--brief", str(brief), "--base", "main")


def test_only_allowed_files_and_note_pass(tmp_path):
    repo = make_repo(tmp_path)
    deliver(repo)
    result = run_branch(repo, write_brief(tmp_path))
    assert result.returncode == 0, result.stdout + result.stderr


def test_one_file_outside_brief_is_rejected_and_named(tmp_path):
    repo = make_repo(tmp_path)
    deliver(repo, {"AGENTS.md": "cambiato\n"})
    result = run_branch(repo, write_brief(tmp_path))
    assert result.returncode == 3, result.stdout + result.stderr
    assert "AGENTS.md" in result.stdout


def test_two_files_outside_brief_are_both_named(tmp_path):
    repo = make_repo(tmp_path)
    deliver(repo, {"AGENTS.md": "cambiato\n", ".githooks/pre-commit": "exit 0\n"})
    result = run_branch(repo, write_brief(tmp_path))
    assert result.returncode == 3, result.stdout + result.stderr
    assert "AGENTS.md" in result.stdout
    assert ".githooks/pre-commit" in result.stdout


def test_rename_to_path_outside_brief_is_rejected(tmp_path):
    repo = make_repo(tmp_path)
    deliver(repo)
    git(repo, "mv", "_infra/metodo/vecchio.py", "_infra/metodo/spostato.py")
    git(repo, "commit", "-q", "-m", "rinomina")
    result = run_branch(repo, write_brief(tmp_path))
    assert result.returncode == 3, result.stdout + result.stderr
    assert "_infra/metodo/vecchio.py" in result.stdout
    assert "_infra/metodo/spostato.py" in result.stdout


def test_deletion_counts_as_touched(tmp_path):
    repo = make_repo(tmp_path)
    deliver(repo, {"README.md": None})
    result = run_branch(repo, write_brief(tmp_path))
    assert result.returncode == 3, result.stdout + result.stderr
    assert "README.md" in result.stdout


def patch_of(repo: Path, tmp_path: Path) -> Path:
    patch = tmp_path / "PATCH-METODO-Z.1-deepseek-v3.2.patch"
    patch.write_text(git(repo, "format-patch", "--stdout", "main.." + BRANCH), encoding="utf-8")
    return patch


def test_patch_outside_brief_is_rejected(tmp_path):
    repo = make_repo(tmp_path)
    deliver(repo, {"CLAUDE.md": "cambiato\n"})
    patch = patch_of(repo, tmp_path)
    result = run(repo, "--patch", str(patch), "--brief", str(write_brief(tmp_path)))
    assert result.returncode == 3, result.stdout + result.stderr
    assert "CLAUDE.md" in result.stdout


def test_patch_in_order_passes(tmp_path):
    repo = make_repo(tmp_path)
    deliver(repo)
    patch = patch_of(repo, tmp_path)
    result = run(repo, "--patch", str(patch), "--brief", str(write_brief(tmp_path)))
    assert result.returncode == 0, result.stdout + result.stderr


def test_brief_without_allowed_files_is_rejected(tmp_path):
    repo = make_repo(tmp_path)
    deliver(repo)
    no_section = re.sub(r"^## File ammessi\n.*?(?=^## )", "", BRIEF, flags=re.S | re.M)
    unfilled = BRIEF.replace("- `_infra/metodo/conta_righe.py`\n- `_infra/metodo/tests/test_conta_righe_z1.py`\n",
                             "- «da riempire»\n")
    assert no_section != BRIEF and unfilled != BRIEF
    for text in (no_section, unfilled):
        result = run_branch(repo, write_brief(tmp_path, text))
        assert result.returncode == 3, result.stdout + result.stderr
        assert "File ammessi" in result.stdout


def test_without_brief_ia2_behaviour_is_unchanged(tmp_path):
    repo = make_repo(tmp_path)
    deliver(repo, {"AGENTS.md": "cambiato\n"})
    assert run(repo).returncode == 0
    assert run(repo, "--ramo", BRANCH).returncode == 0
    assert run(repo, "--ramo", "main").returncode == 3


def test_module_points_to_the_script():
    text = MODULE.read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 150
    rule6 = re.search(r"^## Regola 6.*?(?=^## )", text, re.S | re.M).group(0)
    assert "controlla_consegna.py" in rule6 and "--brief" in rule6
    assert "finché il controllo automatico" not in rule6.lower()
    step2 = re.search(r"^2\. .*$", text.split("## Come la Regia controlla una consegna")[1], re.M).group(0)
    assert "controlla_consegna.py" in step2
