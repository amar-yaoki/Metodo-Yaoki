"""N.19 parte 1 (lista METODO): registro di tutte le regole e controllo «nessuna regola senza voce».

`controlla_regole.py` trova i punti del nucleo e le «Regola N» dei moduli, li confronta con
`registro_regole.json` e dice: regole senza voce, voci orfane, voci `macchina` senza file, conteggi per riscontro.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import controlla_regole as cr  # noqa: E402

NUCLEO = """# Nucleo
## 1. Verità
- Lo stato sta nella lista.
- Mai numeri in memoria: si generano.
## 2. Fatto
- Stati: da fare → provato.
## 7. Dettagli
- Questo è un puntatore, non una regola.
"""
MODULO = """---
name: prova
---
# Modulo
## Regola 1 — Primo
testo
### Regola 2 — Secondo
testo
"""


def fake_root(tmp_path, voci, files=()):
    """A fake Metodo root with one nucleo, one module and a registry made of `voci`."""
    (tmp_path / "AGENTS.md").write_text(NUCLEO, encoding="utf-8")
    d = tmp_path / "_docs" / "metodo" / "prova"
    d.mkdir(parents=True)
    (d / "SKILL.md").write_text(MODULO, encoding="utf-8")
    reg = tmp_path / "_infra" / "metodo"
    reg.mkdir(parents=True)
    (reg / "registro_regole.json").write_text(json.dumps({"regole": voci}), encoding="utf-8")
    for f in files:
        (tmp_path / f).write_text("x", encoding="utf-8")
    return tmp_path


def voce(rid, riscontro="solo-testo", **extra):
    """A registry entry with the required fields."""
    return {"id": rid, "titolo": "t", "dove": "d", "riscontro": riscontro, **extra}


TUTTE = ["nucleo:1.1", "nucleo:1.2", "nucleo:2.1", "prova:1", "prova:2"]


def test_find_rules(tmp_path):
    root = fake_root(tmp_path, [])
    assert sorted(cr.find_rules(root)) == sorted(TUTTE)


def test_all_covered_is_ok(tmp_path):
    root = fake_root(tmp_path, [voce(r) for r in TUTTE])
    res = cr.check(root)
    assert res["senza_voce"] == [] and res["orfane"] == [] and cr.exit_code(res) == 0


def test_rule_without_entry(tmp_path):
    root = fake_root(tmp_path, [voce(r) for r in TUTTE if r != "prova:2"])
    res = cr.check(root)
    assert res["senza_voce"] == ["prova:2"] and cr.exit_code(res) == 1


def test_orphan_entry(tmp_path):
    root = fake_root(tmp_path, [voce(r) for r in TUTTE] + [voce("prova:9")])
    res = cr.check(root)
    assert res["orfane"] == ["prova:9"] and cr.exit_code(res) == 1


def test_macchina_with_missing_file(tmp_path):
    voci = [voce(r) for r in TUTTE if r != "prova:1"]
    voci.append(voce("prova:1", "macchina", come="controlla", file="_infra/metodo/non_esiste.py"))
    res = cr.check(fake_root(tmp_path, voci))
    assert res["macchina_senza_file"] == ["prova:1"] and cr.exit_code(res) == 1


def test_macchina_with_existing_file(tmp_path):
    voci = [voce(r) for r in TUTTE if r != "prova:1"]
    voci.append(voce("prova:1", "macchina", come="controlla", file="_infra/metodo/x.py"))
    res = cr.check(fake_root(tmp_path, voci, files=["_infra/metodo/x.py"]))
    assert res["macchina_senza_file"] == [] and cr.exit_code(res) == 0


def test_invalid_riscontro_and_duplicates(tmp_path):
    voci = [voce(r) for r in TUTTE if r != "prova:2"] + [voce("prova:1"), voce("prova:2", "boh")]
    res = cr.check(fake_root(tmp_path, voci))
    assert res["duplicate"] == ["prova:1"] and res["riscontro_non_valido"] == ["prova:2"]
    assert cr.exit_code(res) == 1


def test_counts(tmp_path):
    voci = [voce("nucleo:1.1"), voce("nucleo:1.2", "pilota", come="checklist"), voce("nucleo:2.1", "da-decidere"),
            voce("prova:1"), voce("prova:2", "pilota", come="checklist")]
    res = cr.check(fake_root(tmp_path, voci))
    assert res["conteggi"] == {"solo-testo": 2, "pilota": 2, "da-decidere": 1}
    assert "solo-testo" in cr.render(res)


def test_real_repository_every_rule_has_an_entry():
    root = HERE.parents[1]
    res = cr.check(root)
    assert res["senza_voce"] == [], res["senza_voce"]
    assert res["orfane"] == [] and res["macchina_senza_file"] == [], res
    assert res["duplicate"] == [] and res["riscontro_non_valido"] == [], res
    assert cr.exit_code(res) == 0
