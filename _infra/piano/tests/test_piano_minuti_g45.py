"""G.45 (lista METODO): il Piano mostra i minuti di GitHub Actions fra gli avvisi.

Scritto dalla Regia; entra nel commit che tocca `gen_piano.py` (file del kernel: K.1 vuole un test nello stesso commit).
Il resto del contratto di G.45 sta in `_infra/metodo/tests/test_minuti_actions_g45.py`.
"""
import json
import sys
from pathlib import Path

PIANO = Path(__file__).resolve().parents[1]
METODO = PIANO.parent / "metodo"
sys.path.insert(0, str(METODO))
sys.path.insert(0, str(PIANO))

FINTO = {"riga": "MINUTI-ACTIONS-G45", "oltre": True, "percento": 85}

LISTA = """# ACCETTAZIONE PROVA R01 — 20/10/2026

## Fase A — Prima fase

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| A.1 | Primo punto | fatto | processo | da fare | 11/10 | criterio | |
"""


def test_il_piano_ha_il_consumo_negli_avvisi(tmp_path, monkeypatch):
    """Il Piano mette la riga di `minuti_actions.stato` fra gli avvisi."""
    import minuti_actions as m
    import gen_piano
    monkeypatch.setattr(m, "stato", lambda *a, **k: FINTO)
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-20_10_2026.md"
    lista.write_text(LISTA, encoding="utf-8")
    assert gen_piano.main(["--lista", str(lista)]) == 0
    data = json.loads((tmp_path / "piano" / "PIANO-PROVA.json").read_text(encoding="utf-8"))
    assert "MINUTI-ACTIONS-G45" in data["avvisi"]
