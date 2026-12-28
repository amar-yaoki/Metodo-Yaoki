"""G.21 (lista METODO): una riga che passa a «verificato» con un test: ma senza un run (ci: o giro:) dà un AVVISO della guardia delle prove.

Caso reale 16/10: Q.24 verificato, ma il suo test non girava in CI (radon mancante); l'ha trovato il giro pulito di O.8.
Per ora avvisa (come le altre guardie nuove del Metodo); blocca più avanti.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guardia_prove  # noqa: E402
from test_guardia_prove_p10 import repo, row, stage  # noqa: E402


def warns_for(tmp_path, prove: str, stato: str = "verificato") -> list[str]:
    r, h = repo(tmp_path, [row("C.1", "da fare", "criterio")])
    stage(r, [row("C.1", stato, prove.format(h=h))])
    blocks, warns = guardia_prove.check_staged(r, fetch=lambda run_id: None)
    assert blocks == []
    return [w for w in warns if "G.21" in w]


def test_verified_with_test_but_no_run_warns(tmp_path):
    w = warns_for(tmp_path, "criterio · test:tests/test_vero.py · commit:docs@{h} · pilota:16/10")
    assert w and "C.1" in w[0]


def test_giro_tag_is_enough(tmp_path):
    assert warns_for(tmp_path, "criterio · test:tests/test_vero.py · giro:abc1234 verde · pilota:16/10") == []


def test_only_verified_rows_are_checked(tmp_path):
    assert warns_for(tmp_path, "criterio · test:tests/test_vero.py · commit:docs@{h} · giro:prova", stato="provato") == []
