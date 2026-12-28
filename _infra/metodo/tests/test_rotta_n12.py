"""N.12 (lista METODO): la Regola 8 del modulo regia chiede l'area con il voto più basso in ogni fase della Rotta."""
import re
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

SKILL = originali.percorso(Path(__file__).resolve().parents[3], "_docs/metodo/regia/SKILL.md", "it")


def rule8() -> str:
    """Text of Regola 8 up to the next rule."""
    text = SKILL.read_text(encoding="utf-8")
    return re.search(r"## Regola 8.*?(?=\n## Regola 9)", text, re.S).group(0)


def test_rule8_asks_lowest_area_in_every_phase():
    r = rule8().lower()
    assert "area con il voto più basso" in r
    assert "ogni fase" in r and "propone al pilota" in r
