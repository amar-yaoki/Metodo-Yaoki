"""N.2 (lista METODO): ogni repository di progetto ha un AGENTS.md generato dal nucleo, «non modificare».

I repository si trovano da soli (ogni cartella con .git dentro la radice, esclusa la radice): vale per
i progetti presenti e futuri. Stato di ogni copia: fresca, vecchia (nucleo cambiato o copia ritoccata
a mano) o mancante. La scrittura cambia solo AGENTS.md.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_agents  # noqa: E402

NUCLEO = "# METODO YAOKI — Nucleo\n- Regola uno.\n"


def tree(tmp_path: Path) -> Path:
    (tmp_path / "AGENTS.md").write_text(NUCLEO, encoding="utf-8")
    for repo in ("PJ-a/app", "PJ-b/app", "PJ-c"):
        (tmp_path / repo / ".git").mkdir(parents=True)
    (tmp_path / "PJ-d" / "app").mkdir(parents=True)  # no repository: reads the root nucleus
    (tmp_path / "PJ-a" / "wt-x").mkdir(parents=True)  # a worktree of PJ-a: .git is a file, same repository
    (tmp_path / "PJ-a" / "wt-x" / ".git").write_text("gitdir: ../app/.git/worktrees/wt-x\n", encoding="utf-8")
    return tmp_path


def test_finds_every_project_repository(tmp_path):
    root = tree(tmp_path)
    assert [p.relative_to(root).as_posix() for p in gen_agents.repositories(root)] == ["PJ-a/app", "PJ-b/app", "PJ-c"]


def test_generated_copy_has_header_and_nucleus(tmp_path):
    root = tree(tmp_path)
    text = gen_agents.render(root)
    assert text.splitlines()[0].startswith("<!-- GENERATO") and "NON MODIFICARE" in text.splitlines()[0]
    assert "la radice del Metodo" in text and text.endswith(NUCLEO)


def test_states_missing_fresh_old(tmp_path):
    root = tree(tmp_path)
    assert {s["stato"] for s in gen_agents.status(root)} == {"mancante"}
    gen_agents.write(root)
    assert {s["stato"] for s in gen_agents.status(root)} == {"fresca"}
    (root / "AGENTS.md").write_text(NUCLEO + "- Regola due.\n", encoding="utf-8")
    assert {s["stato"] for s in gen_agents.status(root)} == {"vecchia"}
    gen_agents.write(root)
    edited = root / "PJ-c" / "AGENTS.md"
    edited.write_text(edited.read_text(encoding="utf-8") + "ritocco a mano\n", encoding="utf-8")
    assert {s["repo"]: s["stato"] for s in gen_agents.status(root)}["PJ-c"] == "vecchia"


def test_write_touches_only_agents_md(tmp_path):
    root = tree(tmp_path)
    gen_agents.write(root)
    assert sorted(p.name for p in (root / "PJ-a" / "app").iterdir()) == [".git", "AGENTS.md"]
    assert not (root / "PJ-d" / "app" / "AGENTS.md").exists()
