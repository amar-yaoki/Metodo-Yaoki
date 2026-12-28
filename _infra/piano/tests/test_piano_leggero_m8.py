"""M.8: la pagina del Piano non contiene i dati; li carica dallo script PIANO-<sigla>.data.js accanto (niente fetch: va anche con doppio clic, file://).

Il PIANO-<sigla>.json resta com'è (lo leggono altri script)."""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

LIST = """# ACCETTAZIONE PROVA R01 — 11/10/2026

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
""" + "".join(f"| T.{n} | un punto numero {n} con un criterio abbastanza lungo da pesare | processo | da fare | 11/10 | criterio | nota {n} |\n" for n in range(1, 60))


def _genera(tmp_path):
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-11_10_2026.md"
    lista.write_text(LIST, encoding="utf-8")
    assert g.main(["--lista", str(lista)]) == 0
    out = tmp_path / "piano"
    return (out / "PIANO-PROVA.html").read_text(encoding="utf-8"), (out / "PIANO-PROVA.json"), (out / "PIANO-PROVA.data.js")


def test_page_has_no_data_and_loads_the_data_script_next_to_it(tmp_path):
    page, js, datajs = _genera(tmp_path)
    data = json.loads(js.read_text(encoding="utf-8"))
    assert data["sections"][0]["items"][0]["id"] == "T.1"
    assert "un punto numero 30" not in page  # the data is not in the page
    assert "/*__DATA__*/" not in page and "__JSON__" not in page and "__DATAJS__" not in page
    assert "fetch(" not in page and 'type="module"' not in page  # works on file:// too
    loader = page.index('<script src="PIANO-PROVA.data.js"></script>')
    assert loader < page.index("<script>")  # before the main script, which is a plain <script>
    text = datajs.read_text(encoding="utf-8")
    assert text.startswith("window.DATA = ") and text.rstrip().endswith(";")
    assert json.loads(text[len("window.DATA = "):].rstrip().rstrip(";").replace("<\\/", "</")) == data  # same data as the json
    assert "</script" not in text  # safe to be loaded as a script
    assert len(page.encode("utf-8")) < 60_000  # template only, grows no more with the list
