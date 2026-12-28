"""Copie delle guardie complete: ogni script copiato in `.metodo/` di un progetto si importa da solo.

Errore trovato da una Regia di progetto il 28/10: `misura_aree.py` importa `avanzamento.py` (N.28), ma `--allinea`
non lo copiava; in un progetto `non_peggiorare.py` e `misura_aree.py` uscivano con ModuleNotFoundError (codice 1, solo
avviso nell'hook), quindi G.15 non bloccava mai. Stesso difetto di N.32 (testi.py) del 27/10: qui la prova
vale per tutta la famiglia, non per un file solo.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import myaoki  # noqa: E402


def test_every_copied_script_imports_alone(tmp_path):
    for rel, text in myaoki.guard_copies():
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    scripts = sorted(p.stem for p in (tmp_path / ".metodo").glob("*.py"))
    assert scripts
    for name in scripts:
        r = subprocess.run([sys.executable, "-I", "-c", f"import sys; sys.path.insert(0, '.metodo'); import {name}"],
                           cwd=tmp_path, capture_output=True, text=True)
        assert r.returncode == 0, f".metodo/{name}.py non si importa da solo: {r.stderr.strip().splitlines()[-1:]}"
