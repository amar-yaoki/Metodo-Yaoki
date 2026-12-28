"""R.3 (lista METODO): nella copia esportata i controlli controllano davvero o dicono perché saltano, e nessuno è rosso da subito.

(a) attribuzione, coerenza, generati, riferimenti e traduzione escono con 0 nella copia, e il comando scritto in `KERNEL.md` pure;
(b) un controllo che salta lo dice (manuale e checklist non fanno parte della copia); l'attribuzione guarda davvero la lista del progetto;
(c) `controlla_traduzione.confronta` vede un titolo non tradotto e le righe italiane (anche nei blocchi di codice);
(d) il test del `.gitignore` di N.14 non salta nella copia.
"""
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "_infra" / "metodo"
sys.path.insert(0, str(HERE))
import controlla_traduzione  # noqa: E402
import testi  # noqa: E402

ENV = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8", "METODO_LINGUA": ""}  # the copy speaks its own language


@pytest.fixture(scope="module")
def copia(tmp_path_factory) -> Path:
    dest = tmp_path_factory.mktemp("r3") / "copia"
    r = subprocess.run([sys.executable, str(HERE / "esporta_metodo.py"), "--dest", str(dest)], capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return dest


def lancia(copia: Path, *comando: str) -> subprocess.CompletedProcess:
    return subprocess.run(["sh", "_infra/metodo/lancia.sh", *comando], cwd=copia, capture_output=True, text=True,
                          encoding="utf-8", env=ENV, timeout=300)


@pytest.mark.parametrize("script", ["controlla_attribuzione", "controlla_coerenza", "controlla_generati",
                                    "controlla_riferimenti", "controlla_traduzione"])
def test_il_controllo_nella_copia_non_e_rosso(copia, script):
    r = lancia(copia, f"_infra/metodo/{script}.py")
    assert r.returncode == 0, r.stdout + r.stderr


def test_il_comando_scritto_in_kernel_md_funziona_nella_copia(copia):
    testo = (copia / "KERNEL.md").read_text(encoding="utf-8")
    comando = re.search(r"(?:Controllo|Check): `sh (_infra/metodo/lancia\.sh [^`]+)`", testo).group(1).split()
    r = lancia(copia, *comando[1:])
    assert r.returncode == 0, r.stdout + r.stderr
    assert "Kernel" in r.stdout, r.stdout


def test_i_controlli_che_saltano_dicono_perche(copia):
    coerenza = lancia(copia, "_infra/metodo/controlla_coerenza.py").stdout
    checklist = testi.messaggio("script.controlla_coerenza.checklist_skipped", copia)
    manuale = testi.messaggio("script.controlla_generati.manual_skipped", copia)
    assert testi.messaggio("script.controlla_coerenza.skipped_line", copia, motivo=checklist) in coerenza, coerenza
    assert testi.messaggio("script.controlla_coerenza.skipped_line", copia, motivo=manuale) in coerenza, coerenza
    generati = lancia(copia, "_infra/metodo/controlla_generati.py").stdout
    assert testi.messaggio("script.controlla_generati.skipped_manual", copia, motivo=manuale) in generati, generati


def test_l_attribuzione_guarda_la_lista_del_progetto(copia):
    (copia / "_interchange").mkdir(exist_ok=True)
    (copia / "_interchange" / "CONSEGNA-METODO-Z.9-modello-x.md").write_text("## Fatto\n", encoding="utf-8")
    try:
        r = lancia(copia, "_infra/metodo/controlla_attribuzione.py")
        assert r.returncode == 1 and "Z.9" in r.stdout, r.stdout + r.stderr
    finally:
        (copia / "_interchange" / "CONSEGNA-METODO-Z.9-modello-x.md").unlink()


ORIGINALE = "# Regola\n\n## Cosa non fare\nNon cambiare nulla per il cliente.\n\n```\nx = 1  # il valore per il cliente non cambia\n```\n"


def test_traduzione_parziale_non_passa():
    parziale = "# Rule\n\n## Cosa non fare\nDo not change anything for the customer.\n\n```\nx = 1  # il valore per il cliente non cambia\n```\n"
    trovati = " | ".join(controlla_traduzione.confronta(ORIGINALE, parziale))
    assert "titolo non tradotto" in trovati and "riga italiana" in trovati, trovati


def test_traduzione_completa_passa():
    completa = "# Rule\n\n## What not to do\nDo not change anything for the customer.\n\n```\nx = 1  # the value for the customer does not change\n```\n"
    assert controlla_traduzione.confronta(ORIGINALE, completa) == []


def test_il_codice_cambiato_non_passa():
    cambiato = "# Rule\n\n## What not to do\nDo not change anything for the customer.\n\n```\nx = 2  # the value does not change\n```\n"
    assert controlla_traduzione.confronta(ORIGINALE, cambiato)


def test_il_test_del_gitignore_non_salta_nella_copia(copia):
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-rs", "-p", "no:cacheprovider",
                        "_infra/metodo/tests/test_impostazioni_n14.py", "-k", "gitignore"],
                       cwd=copia, capture_output=True, text=True, encoding="utf-8", env=ENV, timeout=300)
    assert r.returncode == 0 and "1 passed" in r.stdout and "skipped" not in r.stdout, r.stdout + r.stderr
