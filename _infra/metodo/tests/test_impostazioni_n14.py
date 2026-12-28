"""N.14 (lista METODO): le impostazioni del Metodo di un progetto, in `.metodo/impostazioni.json`.

le voci (con modalita dal N.25), valori predefiniti dichiarati nello script, errori con il nome della voce, confini che non si allentano;
il Piano mostra le impostazioni in un riquadro chiuso (aperto e «da impostare» se il file manca).
"""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
import impostazioni as imp  # noqa: E402
import gen_piano  # noqa: E402

FULL = {"pilota": "Pilota Uno", "progetto": "Prova", "metafore": False, "personaggi": False, "giro_veloce": False, "prova_deploy": "locale", "risposte": "dettagliate",
        "modalita": "severa", "aree": {"qualita": True, "ux": False}, "manuale": "https://esempio.it/manuale.pdf",
        "lingua": "en", "tetto_spesa_eur_mese": 150, "consigli_risparmio": False, "ia_economica": False, "grande": True}


def write(repo: Path, data: dict) -> None:
    (repo / ".metodo").mkdir(exist_ok=True)
    (repo / ".metodo" / "impostazioni.json").write_text(json.dumps(data), encoding="utf-8")


def test_file_with_all_nine_entries_is_read(tmp_path):
    write(tmp_path, FULL)
    assert imp.load(tmp_path) == FULL
    assert set(imp.defaults()) == set(FULL)


def test_missing_entry_gets_the_declared_default(tmp_path):
    write(tmp_path, {"progetto": "Prova"})
    got = imp.load(tmp_path)
    assert got["progetto"] == "Prova"
    assert got["risposte"] == imp.defaults()["risposte"] == "easy"
    assert got["lingua"] == "en" and got["metafore"] is True  # N.49: English is the default language


def test_no_file_gives_defaults_and_exists_false(tmp_path):
    assert not imp.exists(tmp_path)
    assert imp.load(tmp_path) == imp.defaults()


@pytest.mark.parametrize("key,value", [("risposte", "lunghe"), ("tetto_spesa_eur_mese", -1), ("lingua", "fr"),
                                       ("metafore", "si"), ("aree", ["a"]), ("tetto_spesa_eur_mese", "tanto")])
def test_invalid_value_names_the_entry(tmp_path, key, value):
    write(tmp_path, {key: value})
    with pytest.raises(imp.ImpostazioniError) as e:
        imp.load(tmp_path)
    assert key in str(e.value)


@pytest.mark.parametrize("key", ["verificato_da_ia", "deploy_senza_prova", "segreti_nel_repo", "dati_personali_liberi"])
def test_loosening_the_boundaries_is_refused(tmp_path, key):
    write(tmp_path, {key: True})
    with pytest.raises(imp.ImpostazioniError) as e:
        imp.load(tmp_path)
    assert "non si può allentare" in str(e.value) and key in str(e.value)


def test_unknown_entry_is_refused(tmp_path):
    write(tmp_path, {"colore": "rosso"})
    with pytest.raises(imp.ImpostazioniError) as e:
        imp.load(tmp_path)
    assert "colore" in str(e.value)


def test_script_declares_what_cannot_be_loosened():
    head = Path(imp.__file__).read_text(encoding="utf-8").split('"""')[1]
    for word in ("produzione", "verificato", "segreti", "dati personali"):
        assert word in head


def test_summary_easy_is_plain_italian():
    rows = imp.summary_easy(FULL)
    text = " ".join(f"{a} {b}" for a, b in rows)
    assert "Pilota Uno" in text and "150" in text and "dettagliate" in text.lower()
    assert len(rows) == 14  # N.53: + Progetto grande · N.25: + Modalità · N.33: + Personaggi · G.38: + Giro veloce · G.40: + Prova del deploy


# --- il Piano ---
def test_piano_block_closed_when_file_exists(tmp_path):
    write(tmp_path, FULL)
    b = gen_piano.impostazioni_block(tmp_path)
    assert b["presenti"] is True and b["aperto"] is False and len(b["righe"]) == 14  # N.53: + Progetto grande
    assert "Non si possono allentare" in b["confini"]


def test_piano_block_open_and_da_impostare_without_file(tmp_path):
    b = gen_piano.impostazioni_block(tmp_path)
    assert b["presenti"] is False and b["aperto"] is True and "da impostare" in b["nota"]


def test_piano_block_reports_invalid_file(tmp_path):
    write(tmp_path, {"lingua": "fr"})
    b = gen_piano.impostazioni_block(tmp_path)
    assert b["aperto"] is True and "lingua" in b["errore"]


def test_metodo_piano_carries_the_settings(tmp_path, monkeypatch):
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-11_10_2026.md"
    lista.write_text("# ACCETTAZIONE PROVA R01 — 11/10/2026\n\n## Fase T\n\n| ID | Criterio | Tipo | Stato | Data | Prove | Note |\n"
                     "|---|---|---|---|---|---|---|\n| T.1 | un punto | processo | da fare | 11/10 | criterio | |\n", encoding="utf-8")
    monkeypatch.setattr(gen_piano, "ROOT", tmp_path)
    assert gen_piano.main(["--lista", str(lista)]) == 0
    data = json.loads((tmp_path / "piano" / "PIANO-PROVA.json").read_text(encoding="utf-8"))
    assert data["impostazioni"]["aperto"] is True  # no file in the fake root
    page = (tmp_path / "piano" / "PIANO-PROVA.html").read_text(encoding="utf-8")
    # N.32: the title comes from the single dictionary (plan.settings_label), written in the data of the page
    words = (tmp_path / "piano" / "PIANO-PROVA.data.js").read_text(encoding="utf-8")
    assert "Method settings" in words and 'tx("plan.settings_label")' in page and 'id="impostazioni"' in page


def test_template_box_is_an_accordion_outside_the_five_blocks():
    t = gen_piano.TEMPLATE.read_text(encoding="utf-8")
    assert 'tx("plan.settings_label")' in t and "DATA.impostazioni" in t and "im.confini" in t  # N.32: title from the dictionary
    assert 'data-blocco="impostazioni"' not in t  # the first screen keeps its 5 blocks (P.15)


def test_metodo_has_its_own_settings_file():
    if not (ROOT / ".metodo/impostazioni.json").exists():
        pytest.skip("solo nel banco di lavoro: .metodo/impostazioni.json")
    got = imp.load(ROOT)
    assert got["pilota"] and got["progetto"] == "Metodo Yaoki" and got["tetto_spesa_eur_mese"] == 200


def test_gitignore_tiene_il_file_delle_impostazioni():
    """R.3: il controllo del .gitignore non salta nella copia esportata, dove le impostazioni non ci sono ancora."""
    righe = [r.strip() for r in (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()]
    if (ROOT / ".metodo/impostazioni.json").exists():  # banco di lavoro: il .gitignore ignora tutto e riammette `.metodo/`
        assert righe.count("!/.metodo/") == 1
    else:  # copia esportata: il .gitignore non ignora `.metodo/` (le impostazioni di chi la usa si committano) e tiene fuori `.env`
        assert ".env" in righe and not [r for r in righe if r.lstrip("/").rstrip("/*") == ".metodo"]
