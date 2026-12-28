"""P.14 (lista METODO): la guardia prove non blocca un test: vero quando la copia locale è indietro rispetto a origin."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guardia_prove  # noqa: E402

PATH = "_docs/ACCETTAZIONE-PROVA-R01-12_10_2026.md"
HEAD = """# ACCETTAZIONE PROVA R01

## Fase C

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
"""


def run(repo: Path, *a: str) -> str:
    """Run git in repo and return stdout."""
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True).stdout


def row(stato: str, prove: str) -> str:
    """One list row."""
    return f"| C.1 | criterio | processo | {stato} | 12/10 | {prove} | |"


def setup(tmp_path: Path, remote_has_test: bool) -> Path:
    """Local repo one commit behind origin/main; the test file exists only on origin when remote_has_test."""
    run(tmp_path, "init", "-q", "-b", "main")
    run(tmp_path, "config", "user.email", "t@t")
    run(tmp_path, "config", "user.name", "t")
    f = tmp_path / PATH
    f.parent.mkdir(parents=True)
    f.write_text(HEAD + row("da fare", "criterio") + "\n", encoding="utf-8")
    run(tmp_path, "add", "-A")
    run(tmp_path, "commit", "-q", "-m", "init")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_remoto.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
    run(tmp_path, "add", "-A")
    run(tmp_path, "commit", "-q", "-m", "con test")
    if remote_has_test:
        run(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    run(tmp_path, "reset", "-q", "--hard", "HEAD~1")
    run(tmp_path, "clean", "-fdq")
    if not remote_has_test:
        run(tmp_path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return tmp_path


def check(r: Path):
    """Stage the proven row and run the guard."""
    (r / PATH).write_text(HEAD + row("provato", "criterio · test:tests/test_remoto.py · giro:prova") + "\n", encoding="utf-8")
    run(r, "add", PATH)
    return guardia_prove.check_staged(r, fetch=lambda run_id: None)


def test_test_only_on_origin_passes_with_warning(tmp_path):
    blocks, warns = check(setup(tmp_path, True))
    assert blocks == []
    assert any("copia locale indietro" in w and "fai pull" in w for w in warns)


def test_test_missing_everywhere_still_blocks(tmp_path):
    blocks, _ = check(setup(tmp_path, False))
    assert blocks and "test_remoto.py" in blocks[0]
