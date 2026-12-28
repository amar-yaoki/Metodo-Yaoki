"""N.40 (lista METODO): gli script del Metodo che si lanciano stampano in UTF-8."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RIGA = 'sys.stdout.reconfigure(encoding="utf-8"'


def script_senza_riga() -> list[str]:
    manca = []
    for cartella in ("_infra/metodo", "_infra/piano"):
        for p in sorted((ROOT / cartella).glob("*.py")):
            testo = p.read_text(encoding="utf-8")
            if 'if __name__ == "__main__":' in testo and RIGA not in testo:
                manca.append(f"{cartella}/{p.name}")
    return manca


def test_ogni_script_lanciabile_ha_la_riga_utf8():
    assert script_senza_riga() == []


def test_script_corretto_stampa_freccia_con_cp1252():
    sorgente = "import sys; sys.stdout.reconfigure(encoding='utf-8'); print('a ↔ b')"
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    r = subprocess.run([sys.executable, "-c", sorgente], capture_output=True, env=env)
    assert r.returncode == 0 and "↔".encode("utf-8") in r.stdout
