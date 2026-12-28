"""R.5 (lista METODO), tappa 3a: nella copia pubblica i JSON che l'utente legge sono in inglese.

Criterio approvato dal pilota il 21/12: `controlla_inglese.py` guarda anche i valori dei JSON.
(a) è rosso su una copia con testo italiano in `registro_regole.json` o nei titoli di `manuale/indice.json`;
(b) è rosso se un testo `en` di `stile/testi.json` è italiano (il dizionario ha le due lingue: l'`it` non conta);
(c) i file `.it.json` (seconda lingua) non contano;
(d) la copia esportata ha il registro e l'indice in inglese, l'italiano accanto in `.it.json` uguale al banco,
    gli stessi id, riscontri e file del banco, e il controllo del registro (`controlla_regole.py`) è verde.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "_infra" / "metodo"
SCRIPT = HERE / "controlla_inglese.py"
sys.path.insert(0, str(HERE))

REGISTRO = "_infra/metodo/registro_regole.json"
INDICE = "_infra/metodo/manuale/indice.json"
TESTI = "_infra/metodo/stile/testi.json"
ITALIANO = "Il controllo non è nella lista e la regola non si cambia per il progetto"
INGLESE = "The check is not in the list and the rule does not change for the project"


def copia_finta(tmp_path: Path) -> Path:
    (tmp_path / "_docs").mkdir()
    (tmp_path / "_docs" / "ACCETTAZIONE-PROGETTO-R01.md").write_text("# lista\n", encoding="utf-8")
    return tmp_path


def scrivi(root: Path, rel: str, dati) -> None:
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(dati, ensure_ascii=False), encoding="utf-8")


def run(cartella: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(cartella)], capture_output=True, text=True, encoding="utf-8")


def registro(testo: str) -> dict:
    return {"regole": [{"id": "nucleo:1.1", "titolo": "Truth", "dove": "AGENTS.md § 1. Truth", "riscontro": "macchina",
                        "come": testo, "file": ["_infra/metodo/guardia_stati.py"]}]}


def test_rosso_con_il_registro_italiano(tmp_path):
    copia = copia_finta(tmp_path)
    scrivi(copia, REGISTRO, registro(ITALIANO))
    r = run(copia)
    assert r.returncode == 1 and REGISTRO in r.stdout, r.stdout


def test_rosso_con_un_titolo_italiano_nell_indice(tmp_path):
    copia = copia_finta(tmp_path)
    scrivi(copia, INDICE, {"titolo": "Manual", "parti": [{"titolo": ITALIANO, "capitoli": []}]})
    r = run(copia)
    assert r.returncode == 1 and INDICE in r.stdout, r.stdout


def test_rosso_con_un_testo_inglese_che_e_italiano(tmp_path):
    copia = copia_finta(tmp_path)
    scrivi(copia, TESTI, {"common.x": {"it": ITALIANO, "en": ITALIANO}})
    r = run(copia)
    assert r.returncode == 1 and TESTI in r.stdout, r.stdout


def test_verde_con_json_inglesi_e_la_seconda_lingua_non_conta(tmp_path):
    copia = copia_finta(tmp_path)
    scrivi(copia, REGISTRO, registro(INGLESE))
    scrivi(copia, REGISTRO.replace(".json", ".it.json"), registro(ITALIANO))
    scrivi(copia, TESTI, {"common.x": {"it": ITALIANO, "en": INGLESE}})
    r = run(copia)
    assert r.returncode == 0, r.stdout


@pytest.fixture(scope="module")
def copia(tmp_path_factory) -> Path:
    dest = tmp_path_factory.mktemp("r5_json") / "copia"
    e = subprocess.run([sys.executable, str(HERE / "esporta_metodo.py"), "--dest", str(dest)], capture_output=True, text=True,
                       encoding="utf-8")
    assert e.returncode == 0, e.stderr
    return dest


def italiano(rel: str) -> str:
    """The Italian JSON of this root: in the public copy it is the one next to the English."""
    accanto = rel.replace(".json", ".it.json")
    return accanto if (ROOT / accanto).is_file() else rel


def leggi(root: Path, rel: str):
    return json.loads((root / rel).read_text(encoding="utf-8"))


@pytest.mark.parametrize("rel", [REGISTRO, INDICE])
def test_nella_copia_il_json_e_inglese_e_l_italiano_sta_accanto(copia, rel):
    import controlla_inglese  # lo stesso rilevatore del controllo: percorsi e campi che sono nomi non contano
    assert controlla_inglese.json_italiani(copia).get(rel, []) == []
    assert leggi(copia, rel.replace(".json", ".it.json")) == leggi(ROOT, italiano(rel))


def test_il_registro_inglese_ha_le_stesse_regole_del_banco(copia):
    def chiavi(dati):
        return [(e["id"], e["riscontro"], e.get("file")) for e in dati["regole"]]
    assert chiavi(leggi(copia, REGISTRO)) == chiavi(leggi(ROOT, REGISTRO))


def test_il_controllo_del_registro_e_verde_nella_copia(copia):
    r = subprocess.run([sys.executable, str(copia / "_infra" / "metodo" / "controlla_regole.py")], cwd=copia, capture_output=True,
                       text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr


def test_il_file_inglese_ha_una_traduzione_per_ogni_testo_e_niente_in_piu():
    import json_inglesi
    if not (ROOT / json_inglesi.inglese(REGISTRO)).is_file():
        pytest.skip("solo nel banco di lavoro: il file delle traduzioni, che nella copia è già il JSON inglese")
    reg_it = {e["id"]: e for e in leggi(ROOT, REGISTRO)["regole"]}
    for campo in ("come", "nota"):
        tradotti = leggi(ROOT, json_inglesi.inglese(REGISTRO)).get(campo, {})
        assert set(tradotti) == {i for i, e in reg_it.items() if e.get(campo)}, campo
    ind_en = leggi(ROOT, json_inglesi.inglese(INDICE))
    titoli_it = {v for v in json_inglesi_titoli(leggi(ROOT, INDICE))}
    assert set(ind_en.get("titoli", {})) == titoli_it - {leggi(ROOT, INDICE)["titolo"]}
    assert set(ind_en.get("testi", {})) == set(json_inglesi_campo(leggi(ROOT, INDICE), "testo"))
    assert ind_en.get("titolo") and ind_en.get("_nota")


def json_inglesi_titoli(dati) -> list[str]:
    """Tutti i `titolo` dell'indice, a qualsiasi profondità."""
    return json_inglesi_campo(dati, "titolo")


def json_inglesi_campo(dati, campo: str) -> list[str]:
    """Tutti i valori di testo di un campo dell'indice, a qualsiasi profondità."""
    if isinstance(dati, list):
        return [t for v in dati for t in json_inglesi_campo(v, campo)]
    if not isinstance(dati, dict):
        return []
    propri = [dati[campo]] if isinstance(dati.get(campo), str) else []
    return propri + [t for v in dati.values() for t in json_inglesi_campo(v, campo)]
