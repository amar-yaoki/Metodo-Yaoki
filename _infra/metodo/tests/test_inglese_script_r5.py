"""R.5 (lista METODO), tappa 3b: nella copia pubblica i messaggi degli script sono in inglese.

Criterio approvato dal pilota il 21/12: `controlla_inglese.py` guarda anche i messaggi degli script.
Un messaggio è il testo che lo script mostra: `print`, `SystemExit`, `sys.exit`, le eccezioni sollevate e l'aiuto di `argparse`.
Commenti, docstring e test restano italiani fino alla v2.0; i testi che gli script cercano nei documenti non sono messaggi.
(a) è rosso su una copia con uno script che stampa un messaggio italiano;
(b) commenti, docstring e testi non stampati non contano;
(c) uno script nell'elenco di attesa della tappa 3b si stampa «in attesa» e non fa rosso.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "_infra" / "metodo"
SCRIPT = HERE / "controlla_inglese.py"

ITALIANO = "Il file non è nella lista e la regola non si cambia per il progetto"
INGLESE = "The file is not in the list and the rule does not change for the project"


def copia_finta(tmp_path: Path, codice: str, nome: str = "prova_messaggi.py") -> Path:
    (tmp_path / "_docs").mkdir()
    (tmp_path / "_docs" / "ACCETTAZIONE-PROGETTO-R01.md").write_text("# lista\n", encoding="utf-8")
    script = tmp_path / "_infra" / "metodo" / nome
    script.parent.mkdir(parents=True)
    script.write_text(codice, encoding="utf-8")
    return tmp_path


def run(cartella: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(cartella)], capture_output=True, text=True, encoding="utf-8")


def test_rosso_con_un_print_italiano(tmp_path):
    r = run(copia_finta(tmp_path, f'print("{ITALIANO}")\n'))
    assert r.returncode == 1 and "_infra/metodo/prova_messaggi.py" in r.stdout, r.stdout


def test_rosso_con_un_messaggio_italiano_in_una_f_string_o_in_un_errore(tmp_path):
    codice = f'import sys\nn = 1\nprint(f"{{n}} {ITALIANO}")\nraise SystemExit("{ITALIANO}")\n'
    r = run(copia_finta(tmp_path, codice))
    assert r.returncode == 1 and "2 messaggi" in r.stdout, r.stdout


def test_rosso_con_un_messaggio_corto_aggiunto_alle_righe_da_stampare(tmp_path):
    codice = 'out = []\nout.append("✓ ogni voce valida")\nprint("\\n".join(out))\n'
    r = run(copia_finta(tmp_path, codice))
    assert r.returncode == 1 and "1 messaggi" in r.stdout, r.stdout


def test_commenti_docstring_e_testi_non_stampati_non_contano(tmp_path):
    codice = f'"""{ITALIANO}."""\n# {ITALIANO}\nSEZIONE = "{ITALIANO}"\nprint("{INGLESE}")\n'
    assert run(copia_finta(tmp_path, codice)).returncode == 0
