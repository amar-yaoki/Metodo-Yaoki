"""N.4 (lista METODO): le skill del Metodo compaiono nei repository dei progetti, generate, «non modificare».

Ogni modulo `_docs/metodo/<modulo>/SKILL.md` diventa `.claude/skills/<modulo>/SKILL.md` in ogni repository
di progetto (gli stessi di N.2). L'intestazione GENERATO sta dopo il blocco name/description, che resta in testa.
Stato di ogni copia: fresca, vecchia (modulo cambiato o copia ritoccata a mano) o mancante; il controllo esce 1.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_skill  # noqa: E402

MODULI = {
    "alfa": "---\nname: alfa\ndescription: Modulo di prova alfa.\n---\n\n# Alfa\n- Regola uno.\n",
    "beta": "---\nname: beta\ndescription: Modulo di prova beta.\n---\n\n# Beta\nVedi `_docs/metodo/alfa/SKILL.md`.\n",
}


def tree(tmp_path: Path) -> Path:
    for name, text in MODULI.items():
        (tmp_path / "_docs" / "metodo" / name).mkdir(parents=True)
        (tmp_path / "_docs" / "metodo" / name / "SKILL.md").write_text(text, encoding="utf-8")
    (tmp_path / "_docs" / "metodo" / "beta" / "ALLEGATO.md").write_text("non si copia\n", encoding="utf-8")
    (tmp_path / "_docs" / "metodo" / "senza-skill").mkdir()
    for repo in ("PJ-prova/app", "PJ-altro"):
        (tmp_path / repo / ".git").mkdir(parents=True)
    return tmp_path


def front(text: str) -> dict:
    """The name/description block as Claude Code reads it: first line '---', keys until the next '---'."""
    lines = text.splitlines()
    assert lines[0] == "---"
    end = lines.index("---", 1)
    return dict(ln.split(": ", 1) for ln in lines[1:end])


def test_modules_are_every_folder_with_skill_md(tmp_path):
    root = tree(tmp_path)
    assert gen_skill.modules(root) == ["alfa", "beta"]


def test_missing_then_fresh_with_name_and_description_first(tmp_path, capsys):
    root = tree(tmp_path)
    assert {s["stato"] for s in gen_skill.status(root)} == {"mancante"}
    assert gen_skill.main([], root) == 1
    gen_skill.write(root)
    assert {s["stato"] for s in gen_skill.status(root)} == {"fresca"}
    assert gen_skill.main([], root) == 0
    copy = (root / "PJ-prova" / "app" / ".claude" / "skills" / "beta" / "SKILL.md").read_text(encoding="utf-8")
    assert front(copy) == {"name": "beta", "description": "Modulo di prova beta."}
    assert "GENERATO" in copy and "NON MODIFICARE" in copy
    assert "`_docs/metodo/alfa/SKILL.md`" in copy and copy.endswith("Vedi `_docs/metodo/alfa/SKILL.md`.\n")
    assert sorted(p.name for p in (root / "PJ-altro" / ".claude" / "skills").iterdir()) == ["alfa", "beta"]
    assert sorted(p.name for p in (root / "PJ-altro" / ".claude" / "skills" / "beta").iterdir()) == ["SKILL.md"]


def test_changed_module_or_hand_edit_is_old(tmp_path):
    root = tree(tmp_path)
    gen_skill.write(root)
    module = root / "_docs" / "metodo" / "alfa" / "SKILL.md"
    module.write_text(MODULI["alfa"] + "- Regola due.\n", encoding="utf-8")
    states = {(s["repo"], s["modulo"]): s["stato"] for s in gen_skill.status(root)}
    assert states[("PJ-prova/app", "alfa")] == "vecchia" and states[("PJ-prova/app", "beta")] == "fresca"
    assert gen_skill.main([], root) == 1
    gen_skill.write(root)
    edited = root / "PJ-altro" / ".claude" / "skills" / "beta" / "SKILL.md"
    edited.write_text(edited.read_text(encoding="utf-8") + "ritocco a mano\n", encoding="utf-8")
    assert {(s["repo"], s["modulo"]): s["stato"] for s in gen_skill.status(root)}[("PJ-altro", "beta")] == "vecchia"


def test_write_touches_only_claude_skills(tmp_path):
    root = tree(tmp_path)
    gen_skill.write(root)
    assert sorted(p.name for p in (root / "PJ-prova" / "app").iterdir()) == [".claude", ".git"]
    assert sorted(p.name for p in (root / "PJ-prova" / "app" / ".claude").iterdir()) == ["skills"]


def test_root_gets_the_copies_too(tmp_path):
    """Giro 2: una sessione aperta nella radice (la radice del Metodo, anche nel cloud) vede le skill in <radice>/.claude/skills/."""
    root = tree(tmp_path)
    rows = {(s["repo"], s["modulo"]): s["stato"] for s in gen_skill.status(root)}
    assert rows[(".", "alfa")] == "mancante" and rows[(".", "beta")] == "mancante"
    assert gen_skill.main([], root) == 1
    gen_skill.main(["--scrivi"], root)
    assert gen_skill.main([], root) == 0
    copy = (root / ".claude" / "skills" / "alfa" / "SKILL.md").read_text(encoding="utf-8")
    assert front(copy) == {"name": "alfa", "description": "Modulo di prova alfa."}
    assert "GENERATO" in copy and "NON MODIFICARE" in copy
    assert sorted(p.name for p in (root / ".claude" / "skills").iterdir()) == ["alfa", "beta"]


def test_every_real_module_and_copy_has_a_valid_yaml_head():
    """Giro 3 (il pilota 16/10): un «: » non tra virgolette nella description rompe il YAML e Claude mostra la skill senza descrizione."""
    import yaml
    files = [gen_skill.ROOT / gen_skill.METODO / m / "SKILL.md" for m in gen_skill.modules()]
    for repo in [gen_skill.ROOT, *gen_skill.repositories()]:
        files += sorted((repo / gen_skill.SKILLS).glob("*/SKILL.md"))
    bad = []
    for f in files:
        lines = f.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
        try:
            head = yaml.safe_load("\n".join(lines[1:lines.index("---", 1)])) if lines[0] == "---" else None
        except (ValueError, yaml.YAMLError) as e:
            head = str(e).splitlines()[0]
        ok = isinstance(head, dict) and all(isinstance(head.get(k), str) and head[k].strip() for k in ("name", "description"))
        if not ok:
            bad.append(f"{f.relative_to(gen_skill.ROOT).as_posix()}: {head!r}")
    assert not bad, "\n".join(bad)
