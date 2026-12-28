"""G.25 (lista METODO): una cartella per sessione.

Nella cartella principale (non un worktree) un commit su un ramo diverso da main avvisa, poi (da
cartella_blocco_dal) blocca; su main passa; in un worktree passa su qualsiasi ramo. Un commit che
mescola aree diverse (Metodo e PJ-*, o due PJ-* diversi) dà solo un avviso, mai un blocco.
"""
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guardia_cartella  # noqa: E402

BLOCK = {"cartella_blocco_dal": "2026-10-01"}
WARN = {"cartella_blocco_dal": "2026-12-31"}
TODAY = date(2026, 10, 20)


def run(repo: Path, *a: str) -> None:
    """Run git in repo."""
    subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)


def repo(tmp_path: Path) -> Path:
    """A main folder on branch main with one commit."""
    r = tmp_path / "radice"
    r.mkdir()
    run(r, "init", "-q", "-b", "main")
    run(r, "config", "user.email", "t@t")
    run(r, "config", "user.name", "t")
    (r / "a.txt").write_text("a\n", encoding="utf-8")
    run(r, "add", "-A")
    run(r, "commit", "-q", "-m", "init")
    return r


def stage(r: Path, *files: str) -> None:
    """Create and stage files."""
    for f in files:
        p = r / f
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("x\n", encoding="utf-8")
        run(r, "add", f)


def test_other_branch_in_main_folder_warns_before_block_date(tmp_path):
    r = repo(tmp_path)
    run(r, "switch", "-q", "-c", "ia/x/D.6")
    d = guardia_cartella.check_branch(r, WARN, TODAY)
    assert d.action == "avvisa" and "ia/x/D.6" in d.reason


def test_other_branch_in_main_folder_blocks_after_block_date(tmp_path):
    r = repo(tmp_path)
    run(r, "switch", "-q", "-c", "ia/x/D.6")
    d = guardia_cartella.check_branch(r, BLOCK, TODAY)
    assert d.action == "blocca" and "worktree" in d.reason


def test_main_in_main_folder_passes(tmp_path):
    r = repo(tmp_path)
    assert guardia_cartella.check_branch(r, BLOCK, TODAY).action == "consenti"


def test_any_branch_in_worktree_passes(tmp_path):
    r = repo(tmp_path)
    w = tmp_path / "wt"
    run(r, "worktree", "add", "-q", "-b", "lavoro", str(w))
    assert guardia_cartella.check_branch(w, BLOCK, TODAY).action == "consenti"


def test_mixed_method_and_project_warns(tmp_path):
    r = repo(tmp_path)
    stage(r, "_docs/x.md", "PJ-prova/y.md")
    msg = guardia_cartella.mixed_areas(r)
    assert "Metodo" in msg and "PJ-prova" in msg and "git commit -- <file>" in msg


def test_two_projects_warn(tmp_path):
    r = repo(tmp_path)
    stage(r, "PJ-a/1.md", "PJ-b/2.md")
    assert "PJ-a" in guardia_cartella.mixed_areas(r)


def test_single_area_has_no_warning(tmp_path):
    r = repo(tmp_path)
    stage(r, "_docs/x.md", "_infra/y.py", "AGENTS.md")
    assert guardia_cartella.mixed_areas(r) == ""


def test_mixed_never_blocks(tmp_path):
    r = repo(tmp_path)
    stage(r, "_docs/x.md", "PJ-a/1.md")
    assert guardia_cartella.check_branch(r, BLOCK, TODAY).action == "consenti"


def test_master_is_the_main_branch_of_a_project_without_main(tmp_path):
    # N.19 parte 5: a project whose principal branch is master must not be blocked on master
    r = repo(tmp_path)
    run(r, "branch", "-m", "main", "master")
    assert guardia_cartella.check_branch(r, BLOCK, TODAY).action == "consenti"


def test_other_branch_still_blocks_in_a_master_project(tmp_path):
    r = repo(tmp_path)
    run(r, "branch", "-m", "main", "master")
    run(r, "switch", "-q", "-c", "ia/x/D.6")
    d = guardia_cartella.check_branch(r, BLOCK, TODAY)
    assert d.action == "blocca" and "master" in d.reason
