"""N.19 parte 2, pezzo 1: il riscontro «definizione» (regole che escono: sono definizioni o rimandi)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import controlla_regole as cr  # noqa: E402
from test_registro_regole_n19 import TUTTE, fake_root, voce  # noqa: E402

A = ["nucleo:3.1", "nucleo:3.4", "nucleo:5.3", "nuovo-progetto:7", "documentazione:1", "regia:10", "collaborazione-ia:9"]


def test_definizione_is_a_valid_riscontro():
    assert "definizione" in cr.RISCONTRI


def test_definizione_needs_nota(tmp_path):
    voci = [voce(r) for r in TUTTE if r != "prova:1"] + [voce("prova:1", "definizione")]
    res = cr.check(fake_root(tmp_path, voci))
    assert res["senza_spiegazione"] == ["prova:1"] and cr.exit_code(res) == 1


def test_definizione_with_nota_is_ok_and_not_solo_testo(tmp_path):
    voci = [voce(r) for r in TUTTE if r != "prova:1"] + [voce("prova:1", "definizione", nota="è una definizione")]
    res = cr.check(fake_root(tmp_path, voci))
    assert res["senza_spiegazione"] == [] and cr.exit_code(res) == 0
    assert res["conteggi"]["definizione"] == 1 and res["conteggi"].get("solo-testo", 0) == len(TUTTE) - 1


def test_real_registry_group_a_are_definitions():
    by_id = {e["id"]: e for e in cr.load_registry()}
    for rid in A:
        assert by_id[rid]["riscontro"] == "definizione", rid
        assert by_id[rid].get("nota", "").strip(), rid
