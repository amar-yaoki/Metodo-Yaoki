"""IA.9 (lista METODO): controlla_brief.py riconosce gli ID con lettera finale (UX.1a, G.3b) come gli altri."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))


def test_id_con_lettera_finale():
    import controlla_brief as cb
    trovati = cb.POINT_ID.findall("UX.1a UX.2a G.3b UX.1")
    assert trovati == ["UX.1a", "UX.2a", "G.3b", "UX.1"]


def test_id_normali_invariati():
    import controlla_brief as cb
    assert cb.POINT_ID.findall("N.36 e IA.9, non x.1") == ["N.36", "IA.9"]
