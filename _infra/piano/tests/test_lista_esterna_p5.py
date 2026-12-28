"""P.5 (lista METODO): gen_piano.py genera il Piano anche da una lista fuori da PJ-*/docs/internal."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

LIST = """# ACCETTAZIONE PROVA R01 — 11/10/2026

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| T.1 | un punto | processo | da fare | 11/10 | criterio | |
"""


def test_list_outside_projects_generates_its_own_piano(tmp_path):
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-11_10_2026.md"
    lista.write_text(LIST, encoding="utf-8")
    assert g.main(["--lista", str(lista)]) == 0
    out = tmp_path / "piano"
    page = (out / "PIANO-PROVA.html").read_text(encoding="utf-8")
    data = json.loads((out / "PIANO-PROVA.json").read_text(encoding="utf-8"))
    assert data["meta"]["sigla"] == "PROVA"
    assert data["sections"][0]["items"][0]["id"] == "T.1"
    assert "/*__DATA__*/null" not in page and "PIANO-PROVA.data.js" in page  # M.8: the page loads the data script


def test_project_mode_is_unchanged():
    assert g.main([]) == 1  # usage, as before
