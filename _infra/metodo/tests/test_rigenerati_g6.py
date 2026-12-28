"""G.6 (lista METODO): rigenerati prima del commit.

Il criterio: il commit del repository documentale si blocca (codice 3) se il `.tex` del manuale
che entra nel commit non è uguale a quello che `gen_manuale` scriverebbe dai file del commit;
le copie vecchie nei progetti (AGENTS.md, skill, guardie) danno solo un avviso, perché si
allineano dentro i loro repository. Si confronta l'indice di Git, non la cartella: le modifiche
non aggiunte di un'altra sessione non bloccano e un `.tex` rigenerato ma non aggiunto sì.
I casi si provano con un repository Git finto in `tmp_path`.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import controlla_generati as cg  # noqa: E402
import gen_manuale  # noqa: E402

TEX = "_docs/manuale/METODO-YAOKI.tex"


def git(repo: Path, *args: str) -> str:
    """Run git in the fake repository and return its stdout."""
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout


def write(repo: Path, rel: str, text: str) -> None:
    """Write a file of the fake repository with LF line endings."""
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def fake_repo(tmp_path: Path) -> Path:
    """A fake Metodo with a one-chapter manual whose .tex is fresh and staged."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "core.autocrlf", "false")
    index = {"titolo": "Manuale", "autore": "Autore", "parti": [{"titolo": "Parte", "capitoli": [{"titolo": "Nucleo", "file": ["AGENTS.md"]}]}]}
    write(repo, "_infra/metodo/manuale/indice.json", json.dumps(index))
    write(repo, "AGENTS.md", "# Nucleo\n\n- prima regola\n")
    gen_manuale.write_tex(gen_manuale.load_index(repo), repo)
    git(repo, "add", "-A")
    return repo


def test_fresh_tex_passes(tmp_path):
    repo = fake_repo(tmp_path)
    assert cg.manuale_del_commit_vecchio(repo) is False


def test_source_changed_without_regenerating_blocks(tmp_path):
    repo = fake_repo(tmp_path)
    write(repo, "AGENTS.md", "# Nucleo\n\n- prima regola\n- seconda regola\n")
    git(repo, "add", "AGENTS.md")
    assert cg.manuale_del_commit_vecchio(repo) is True


def test_regenerated_but_not_staged_blocks(tmp_path):
    repo = fake_repo(tmp_path)
    write(repo, "AGENTS.md", "# Nucleo\n\n- seconda regola\n")
    gen_manuale.write_tex(gen_manuale.load_index(repo), repo)
    git(repo, "add", "AGENTS.md")
    assert cg.manuale_del_commit_vecchio(repo) is True
    git(repo, "add", TEX)
    assert cg.manuale_del_commit_vecchio(repo) is False


def test_unstaged_edit_of_another_session_does_not_block(tmp_path):
    repo = fake_repo(tmp_path)
    write(repo, "AGENTS.md", "# Nucleo\n\n- modifica non aggiunta\n")
    assert cg.manuale_del_commit_vecchio(repo) is False


def test_crlf_in_index_is_not_stale(tmp_path):
    repo = fake_repo(tmp_path)
    tex = (repo / TEX).read_text(encoding="utf-8")
    (repo / TEX).write_bytes(tex.replace("\n", "\r\n").encode("utf-8"))
    git(repo, "add", TEX)
    assert cg.manuale_del_commit_vecchio(repo) is False


def test_commit_exit_codes(tmp_path, capsys):
    repo = fake_repo(tmp_path)
    assert cg.controllo_commit(repo, copie=lambda r: ["PJ-x/app: vecchia"]) == 0
    out = capsys.readouterr().out
    assert "PJ-x/app: vecchia" in out and "avviso" in out.lower()
    write(repo, "AGENTS.md", "# Nucleo\n\n- cambiata\n")
    git(repo, "add", "AGENTS.md")
    assert cg.controllo_commit(repo, copie=lambda r: []) == 3
    assert "gen_manuale.py" in capsys.readouterr().out


def test_repository_without_manual_passes(tmp_path):
    """An old commit replayed by the CI (G.12) has no manual index and no AGENTS.md: nothing to check, no fault."""
    repo = tmp_path / "old"
    repo.mkdir()
    git(repo, "init", "-q")
    write(repo, "README.md", "vecchio\n")
    git(repo, "add", "-A")
    assert cg.manuale_del_commit_vecchio(repo) is False
    assert cg.controllo_commit(repo) == 0
    # a copy of _infra only (the G.12 replay): the manual index is there, the .tex and its sources are not
    index = {"titolo": "M", "parti": [{"titolo": "P", "capitoli": [{"titolo": "C", "file": ["AGENTS.md"]}]}]}
    write(repo, "_infra/metodo/manuale/indice.json", json.dumps(index))
    git(repo, "add", "-A")
    assert cg.controllo_commit(repo) == 0


def test_missing_source_with_tex_blocks(tmp_path):
    repo = fake_repo(tmp_path)
    git(repo, "rm", "-q", "--cached", "AGENTS.md")
    assert cg.manuale_del_commit_vecchio(repo) is True


def test_not_a_repository_is_a_fault(tmp_path):
    assert cg.controllo_commit(tmp_path, copie=lambda r: []) == 2


def test_pre_commit_calls_the_check():
    hook = (HERE.parents[1] / ".githooks" / "pre-commit").read_text(encoding="utf-8")
    assert "controlla_generati.py\" --commit" in hook
    assert "G.6" in hook
