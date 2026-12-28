"""N.51 (lista METODO): firma del pilota per progetto. Il Piano di un progetto riconosce la firma della verifica con il
nome in `pilota` del `.metodo/impostazioni.json` di quel progetto, e usa quello del Metodo solo se il progetto non ne ha
uno; due progetti con piloti diversi danno ognuno l'avviso «verificato senza» per la firma dell'altro.

Contratto per chi lavora al punto (scritto dalla Regia 19, 27/11, prima del codice):
  · `gen_piano.firma_del_progetto(code_dir)`: la firma (minuscolo, prima parola, come `firma_pilota`) del `pilota` di
    `<code_dir>/.metodo/impostazioni.json`; senza file, senza `pilota` o con impostazioni non valide vale `FIRMA`
    (quella del Metodo);
  · il Piano di un progetto (`gen_piano.py <PJ-cartella>`) mette quella firma in `data["meta"]["firma"]`; con `--lista`
    resta `FIRMA`;
  · `warnings(data)`, il punteggio delle prove e `work_log` usano `data["meta"]["firma"]` quando c'è, altrimenti `FIRMA`.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import gen_piano  # noqa: E402

LISTA = "\n".join([
    "# ACCETTAZIONE PROVA R01 — 27/11/2026", "", "## Fase T — Prova", "",
    "| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |", "|---|---|---|---|---|---|---|---|",
    "| T.1 | Firma di Ann | Ann firma | processo | verificato | 27/11 | criterio · ann:27/11 | |",
    "| T.2 | Firma di Bo | Bo firma | processo | verificato | 27/11 | criterio · bo:27/11 | |", ""])


def progetto(tmp_path: Path, nome: str, valori: dict | None) -> Path:
    code = tmp_path / nome / "app"
    (code / ".metodo").mkdir(parents=True)
    if valori is not None:
        (code / ".metodo" / "impostazioni.json").write_text(json.dumps(valori), encoding="utf-8")
    return code


def senza(firma: str) -> list[str]:
    data = gen_piano.parse(LISTA, "it")
    data["meta"] = {"firma": firma}
    return [a.split(":")[0] for a in gen_piano.warnings(data) if "verificato senza" in a]


def test_la_firma_viene_dalle_impostazioni_del_progetto(tmp_path):
    assert gen_piano.firma_del_progetto(progetto(tmp_path, "PJ-a", {"pilota": "Ann Rossi"})) == "ann"
    assert gen_piano.firma_del_progetto(progetto(tmp_path, "PJ-b", {"pilota": "Bo"})) == "bo"


def test_senza_pilota_vale_quella_del_metodo(tmp_path):
    assert gen_piano.firma_del_progetto(progetto(tmp_path, "PJ-c", None)) == gen_piano.FIRMA
    assert gen_piano.firma_del_progetto(progetto(tmp_path, "PJ-d", {"lingua": "it"})) == gen_piano.FIRMA
    assert gen_piano.firma_del_progetto(progetto(tmp_path, "PJ-e", {"voce_inventata": 1})) == gen_piano.FIRMA


def test_ogni_progetto_avvisa_per_la_firma_dell_altro():
    ann, bo = senza("ann"), senza("bo")
    assert any(a.startswith("T.2") for a in ann) and not any(a.startswith("T.1") for a in ann), ann
    assert any(a.startswith("T.1") for a in bo) and not any(a.startswith("T.2") for a in bo), bo
