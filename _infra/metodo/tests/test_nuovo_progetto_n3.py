"""N.3 (lista METODO): il modulo nuovo-progetto, l'ultimo dei moduli della proposta.

Dice cosa fare quando si crea un progetto: cartelle, CLAUDE.md, lista ACCETTAZIONE iniziale, hook, KERNEL.md,
livello 4 `.claude/`, copie del nucleo e delle skill. Rimanda ai moduli che hanno il dettaglio, senza copiarlo,
e ogni file che cita esiste.
"""
import pytest
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import prova_moduli as pm  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

MODULE = ROOT / "_docs" / "metodo" / "nuovo-progetto" / "SKILL.md"


def text() -> str:
    return MODULE.read_text(encoding="utf-8").replace("\r\n", "\n")


def test_module_is_well_formed():
    mods = {m["modulo"]: m for m in pm.modules(ROOT)}
    assert "nuovo-progetto" in mods
    assert mods["nuovo-progetto"]["ok"], mods["nuovo-progetto"]


def test_module_covers_every_step_of_the_proposal():
    t = text()
    for needed in ("PJ-", "CLAUDE.md", "ACCETTAZIONE-", "PROGETTI.md", "pre-commit", "KERNEL.md", ".claude/",
                   "gen_agents.py", "gen_skill.py", "gen_piano.py"):
        assert needed in t, needed


def test_module_points_to_the_detail_instead_of_copying_it():
    t = text()
    for module in ("struttura", "lavoro", "kernel-fla", "documentazione", "sessione-memoria", "regia"):
        assert f"_docs/metodo/{module}/SKILL.md" in t, module
    assert "docs/progettuali/" not in t  # the folder tree stays only in the struttura module


def test_every_cited_file_exists():
    cited = set(re.findall(r"`((?:_docs|_infra)/[^`*<>\s]+\.(?:md|py))`", text()))
    assert cited
    assert [c for c in sorted(cited) if not (ROOT / c).exists()] == []


def test_readme_points_to_the_module():
    import gen_strati
    # N.56: nella copia esportata l'italiano è `README.it.md`; nel banco di lavoro resta `README.md`.
    assert originali.nome("_docs/metodo/nuovo-progetto/SKILL.md", "it", ROOT) in gen_strati.readme()["it"].read_text(encoding="utf-8")
