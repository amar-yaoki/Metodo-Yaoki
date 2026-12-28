"""N.53 (lista METODO): impostazioni con la voce «grande». Un progetto con `"grande": true` in `.metodo/impostazioni.json`
ha impostazioni valide: la voce è riconosciuta (sì/no, predefinito no), e un progetto con `grande` e `lingua: it` resta
in italiano. La regola del Manuale tecnico (documentazione:2) la legge dalle stesse impostazioni."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import impostazioni  # noqa: E402
import myaoki  # noqa: E402


def progetto(tmp_path: Path, valori: dict) -> Path:
    (tmp_path / ".metodo").mkdir(parents=True)
    (tmp_path / ".metodo" / "impostazioni.json").write_text(json.dumps(valori), encoding="utf-8")
    return tmp_path


def test_la_voce_grande_e_valida(tmp_path):
    valori = impostazioni.load(progetto(tmp_path, {"grande": True, "lingua": "it"}))
    assert valori["grande"] is True and valori["lingua"] == "it"


def test_il_predefinito_e_no():
    assert impostazioni.defaults()["grande"] is False


def test_grande_deve_essere_si_o_no(tmp_path):
    try:
        impostazioni.load(progetto(tmp_path, {"grande": "molto"}))
    except impostazioni.ImpostazioniError as exc:
        assert "grande" in str(exc)
    else:
        raise AssertionError("«grande» non sì/no doveva essere un errore")


def test_un_progetto_grande_italiano_resta_italiano(tmp_path):
    assert myaoki.lingua_di(progetto(tmp_path, {"grande": True, "lingua": "it"})) == "it"


def test_il_riepilogo_mostra_la_voce(tmp_path):
    righe = dict(impostazioni.summary_easy(impostazioni.load(progetto(tmp_path, {"grande": True, "lingua": "it"})), "it"))
    assert any("Manuale tecnico" in etichetta or "grande" in etichetta.lower() for etichetta in righe), righe
