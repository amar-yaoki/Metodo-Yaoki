"""N.49 (lista METODO): inglese di base. Un progetto senza la voce `lingua`, o con impostazioni mancanti, mostra
pannello, Piani e comandi del Metodo in inglese; l'italiano solo con `lingua: it` (il pilota 23/11).

Qui si controlla la scelta della lingua in ogni punto che la fa (valori predefiniti, pannello, Piani, riepilogo
delle impostazioni stampato dai comandi). La traduzione dei testi dei comandi che oggi non sono nel dizionario è N.34."""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "piano"))
import gen_piano  # noqa: E402
import impostazioni  # noqa: E402
import pannello  # noqa: E402


def repo_con(tmp_path: Path, valori: dict | None, testo: str | None = None) -> Path:
    """Un repository finto: senza file (`valori` None e `testo` None), con le voci date o con un testo grezzo."""
    repo = tmp_path / "prog"
    repo.mkdir(parents=True)
    if valori is not None or testo is not None:
        (repo / ".metodo").mkdir()
        (repo / ".metodo" / "impostazioni.json").write_text(
            testo if testo is not None else json.dumps(valori), encoding="utf-8")
    return repo


def test_il_valore_predefinito_e_inglese():
    assert impostazioni.defaults()["lingua"] == "en"


def test_senza_file_o_senza_voce_le_impostazioni_dicono_inglese(tmp_path):
    assert impostazioni.load(repo_con(tmp_path / "a", None))["lingua"] == "en"
    assert impostazioni.load(repo_con(tmp_path / "b", {"pilota": "Anna"}))["lingua"] == "en"
    assert impostazioni.load(repo_con(tmp_path / "c", {"lingua": "it"}))["lingua"] == "it"


def test_il_pannello_parla_inglese_salvo_lingua_it():
    assert pannello.lingua_di({}) == "en"
    assert pannello.lingua_di({"lingua": "xx"}) == "en"
    assert pannello.lingua_di({"lingua": "en"}) == "en"
    assert pannello.lingua_di({"lingua": "it"}) == "it"


def test_i_piani_parlano_inglese_salvo_lingua_it(tmp_path):
    assert gen_piano.lingua_di(repo_con(tmp_path / "a", None)) == "en"
    assert gen_piano.lingua_di(repo_con(tmp_path / "b", None, testo="{ non è json")) == "en"
    assert gen_piano.lingua_di(repo_con(tmp_path / "c", {"pilota": "Anna"})) == "en"
    assert gen_piano.lingua_di(repo_con(tmp_path / "d", {"lingua": "it"})) == "it"


def test_il_riepilogo_dei_comandi_segue_la_lingua(tmp_path):
    """`impostazioni.py <repo>` stampa le righe nella lingua del progetto: inglese senza voce, italiano con `it`."""
    script = HERE / "impostazioni.py"
    for valori, attesa, vietata in ((None, "Language:", "Lingua:"), ({"lingua": "it"}, "Lingua:", "Language:")):
        repo = repo_con(tmp_path / attesa.strip(":"), valori)
        out = subprocess.run([sys.executable, str(script), str(repo)], capture_output=True, text=True,
                             encoding="utf-8").stdout
        assert attesa in out and vietata not in out, out
