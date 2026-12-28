"""M.10: la lista si committa sempre; il Piano si ripubblica una volta per gruppo di cambi, non a ogni riga."""
import re
from pathlib import Path
import sys

import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]


def _text(rel):
    return originali.percorso(ROOT, rel, "it").read_text(encoding="utf-8")


def test_modules_say_the_piano_is_republished_per_group():
    for rel in ("_docs/metodo/sessione-memoria/SKILL.md", "_docs/metodo/regia/SKILL.md"):
        t = _text(rel)
        assert "M.10" in t and re.search(r"(?i)una volta per gruppo", t), rel
    chiusura = _text("_docs/metodo/sessione-memoria/SKILL.md").split("## Chiusura sessione")[1].split("\n2.")[0]
    assert "rigenera/ripubblica il Piano" not in chiusura  # the old rule (every row) is gone


def test_no_guard_requires_the_piano_at_commit():
    for hook in (".githooks/pre-commit", ".githooks/commit-msg"):
        assert "gen_piano" not in _text(hook), hook


@pytest.mark.usefixtures("lingua_della_radice")
def test_generated_copies_of_the_two_modules_are_fresh():
    import sys
    sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
    import gen_skill
    for m in ("sessione-memoria", "regia"):
        copy = (ROOT / ".claude" / "skills" / m / "SKILL.md").read_text(encoding="utf-8").replace("\r\n", "\n")
        assert copy == gen_skill.render(m, ROOT), m
