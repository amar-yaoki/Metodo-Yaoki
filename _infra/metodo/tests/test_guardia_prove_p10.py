"""P.10 (lista METODO): il pre-commit blocca una lista ACCETTAZIONE con una PROVA FALSA.

Si controllano solo le righe cambiate dal commit, con gli stessi controlli del Piano
(commit: P.1, ci: P.2, test:/controllo: P.3/P.7). Una prova falsa vecchia in una riga non toccata
non blocca; una prova non verificabile (es. CI non leggibile) dà solo un avviso.
"""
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


def repo(tmp_path: Path, rows: list[str]) -> tuple[Path, str]:
    """A git repo with a real test file and the list committed; returns (repo, short hash of that commit)."""
    run(tmp_path, "init", "-q")
    run(tmp_path, "config", "user.email", "t@t")
    run(tmp_path, "config", "user.name", "t")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_vero.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
    f = tmp_path / PATH
    f.parent.mkdir(parents=True)
    f.write_text(HEAD + "\n".join(rows) + "\n", encoding="utf-8")
    run(tmp_path, "add", "-A")
    run(tmp_path, "commit", "-q", "-m", "init")
    return tmp_path, run(tmp_path, "rev-parse", "--short", "HEAD").strip()


def stage(repo: Path, rows: list[str]) -> None:
    """Rewrite the list with these rows and stage it."""
    (repo / PATH).write_text(HEAD + "\n".join(rows) + "\n", encoding="utf-8")
    run(repo, "add", PATH)


def row(pid: str, stato: str, prove: str) -> str:
    """One list row."""
    return f"| {pid} | criterio | processo | {stato} | 12/10 | {prove} | |"


def test_invented_commit_in_changed_row_blocks(tmp_path):
    r, _ = repo(tmp_path, [row("C.1", "da fare", "criterio")])
    stage(r, [row("C.1", "provato", "criterio · commit:docs@0000000")])
    blocks, _ = guardia_prove.check_staged(r, fetch=lambda run_id: None)
    assert blocks and "C.1" in blocks[0] and "commit:docs@0000000" in blocks[0]


def test_missing_test_file_in_changed_row_blocks(tmp_path):
    r, _ = repo(tmp_path, [row("C.1", "da fare", "criterio")])
    stage(r, [row("C.1", "provato", "criterio · test:tests/test_inesistente.py · giro:prova")])
    blocks, _ = guardia_prove.check_staged(r, fetch=lambda run_id: None)
    assert blocks and "test:tests/test_inesistente.py" in blocks[0]


def test_true_proofs_pass(tmp_path):
    r, h = repo(tmp_path, [row("C.1", "da fare", "criterio")])
    stage(r, [row("C.1", "provato", f"criterio · test:tests/test_vero.py · commit:docs@{h} · giro:prova")])
    blocks, _ = guardia_prove.check_staged(r, fetch=lambda run_id: None)
    assert blocks == []


def test_old_false_proof_in_untouched_row_does_not_block(tmp_path):
    old = row("C.9", "provato", "criterio · commit:docs@0000000")
    r, _ = repo(tmp_path, [old, row("C.1", "da fare", "criterio")])
    stage(r, [old, row("C.1", "in lavorazione", "criterio")])
    blocks, _ = guardia_prove.check_staged(r, fetch=lambda run_id: None)
    assert blocks == []


def test_red_ci_blocks_unreadable_ci_only_warns(tmp_path):
    r, h = repo(tmp_path, [row("C.1", "da fare", "criterio")])
    stage(r, [row("C.1", "provato", f"criterio · commit:{h} · ci:123")])
    blocks, _ = guardia_prove.check_staged(r, fetch=lambda run_id: {"conclusion": "failure", "headSha": h + "0" * 33})
    assert blocks and "ci:123" in blocks[0]
    blocks, warns = guardia_prove.check_staged(r, fetch=lambda run_id: None)
    assert blocks == [] and any("ci:123" in w for w in warns)


def test_commit_without_lists_is_ignored(tmp_path):
    r, _ = repo(tmp_path, [row("C.1", "da fare", "criterio")])
    (r / "altro.md").write_text("ciao\n", encoding="utf-8")
    run(r, "add", "altro.md")
    assert guardia_prove.check_staged(r, fetch=lambda run_id: None) == ([], [])
