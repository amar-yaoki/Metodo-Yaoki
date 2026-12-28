"""R.5 (lista METODO), tappa 3b: un solo aiuto per i messaggi degli script, nella lingua scelta.

`testi.messaggio(chiave, root, **valori)` prende la voce `script.…` del dizionario unico `stile/testi.json`
nella lingua di `originali.lingua_scelta(root)` (banco: italiano; copia: impostazioni, altrimenti inglese) e riempie i `{nomi}`.
"""
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import testi  # noqa: E402

VOCE = {"script.prova.saluto": {"it": "{n} file controllati", "en": "{n} files checked"}}


@pytest.fixture
def dizionario(monkeypatch):
    monkeypatch.setattr(testi, "VOCI", {**testi.VOCI, **VOCE})


def test_il_prefisso_script_e_ammesso():
    assert "script" in testi.PREFISSI


def test_nel_banco_il_messaggio_e_italiano(dizionario, tmp_path):
    assert testi.messaggio("script.prova.saluto", tmp_path, n=3) == "3 file controllati"


def test_nella_copia_il_messaggio_e_inglese(dizionario, tmp_path):
    (tmp_path / "AGENTS.it.md").write_text("# copia\n", encoding="utf-8")
    assert testi.messaggio("script.prova.saluto", tmp_path, n=3) == "3 files checked"


def test_una_chiave_assente_e_un_errore(dizionario, tmp_path):
    with pytest.raises(KeyError):
        testi.messaggio("script.prova.assente", tmp_path)
