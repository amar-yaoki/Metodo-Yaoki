"""N.51: la firma del pilota per progetto, i due casi che il test della Regia non copre.

Il contratto è in `test_firma_progetto_n51.py` (non si tocca). Qui:
  · con `--lista` il Piano del Metodo resta sulla firma del Metodo (`FIRMA`);
  · un progetto con `pilota` vuoto vale `FIRMA` (quella del Metodo).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano  # noqa: E402

LIST = """# ACCETTAZIONE PROVA R01 — 27/11/2026

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| T.1 | un punto | processo | da fare | 27/11 | criterio | |
"""


def test_la_lista_del_metodo_resta_sulla_firma_del_metodo(tmp_path):
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-27_11_2026.md"
    lista.write_text(LIST, encoding="utf-8")
    assert gen_piano.main(["--lista", str(lista)]) == 0
    data = json.loads((tmp_path / "piano" / "PIANO-PROVA.json").read_text(encoding="utf-8"))
    assert data["meta"]["firma"] == gen_piano.FIRMA


def test_un_progetto_con_pilota_vuoto_vale_la_firma_del_metodo(tmp_path):
    code = tmp_path / "PJ-vuoto" / "app"
    (code / ".metodo").mkdir(parents=True)
    (code / ".metodo" / "impostazioni.json").write_text(json.dumps({"pilota": ""}), encoding="utf-8")
    assert gen_piano.firma_del_progetto(code) == gen_piano.FIRMA
