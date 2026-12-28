"""M.19 (lista METODO): il Piano dice quanti ritocchi aspettano nel cestino.

Approvato dal pilota 28/10 («confermato al 100%»). Un ritocco ha il segno `cestino` nella colonna Prove; finché la
riga è aperta conta, quando è verificata o passata al progetto no. Il numero e le sigle stanno in `data["cestino"]`
e il Piano li mostra in una casella in alto, con la parola dal dizionario unico (N.32).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano  # noqa: E402

HEAD = ("# ACCETTAZIONE PROVA R01 — 28/10/2026\n\n## Fase T\n\n| ID | Criterio | Tipo | Stato | Data | Prove | Note |\n"
        "|---|---|---|---|---|---|---|\n")
ROWS = ("| T.1 | bordo del pulsante | ux | da fare | 28/10 | criterio · cestino | |\n"
        "| T.2 | colore del titolo | ux | provato | 28/10 | criterio · cestino · test:t.py · giro:prova | |\n"
        "| T.3 | ritocco già chiuso | ux | verificato | 28/10 | criterio · cestino · pilota:28/10 | |\n"
        "| T.4 | punto normale | processo | da fare | 28/10 | criterio | |\n")


def test_open_basket_rows_are_counted(tmp_path, monkeypatch):
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-28_10_2026.md"
    lista.write_text(HEAD + ROWS, encoding="utf-8")
    monkeypatch.setattr(gen_piano, "ROOT", tmp_path)
    assert gen_piano.main(["--lista", str(lista)]) == 0
    data = json.loads((tmp_path / "piano" / "PIANO-PROVA.json").read_text(encoding="utf-8"))
    assert data["cestino"] == ["T.1", "T.2"]


def test_template_shows_the_basket_from_the_dictionary():
    t = gen_piano.TEMPLATE.read_text(encoding="utf-8")
    assert 'tx("plan.kpi_basket")' in t and "DATA.cestino" in t
