"""R.6 (lista METODO): esportazione e uso senza residui.

(a) l'esportazione non copia cartelle di cache (`.pytest_cache`, `__pycache__`, `.ruff_cache`...) né file `.pyc`;
(b) il lanciatore `lancia.sh` non fa scrivere `.pyc` accanto agli script.
"""
import importlib.util
import os
import subprocess
from pathlib import Path

METODO = Path(__file__).resolve().parents[1]
LANCIA = METODO / "lancia.sh"


def _esporta_metodo():
    spec = importlib.util.spec_from_file_location("esporta_metodo_r6", METODO / "esporta_metodo.py")
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def test_esportazione_salta_cache_e_pyc(tmp_path, monkeypatch):
    sorgente = tmp_path / "sorgente"
    cartella = sorgente / "_infra" / "metodo"
    for nascosta in (".pytest_cache", ".ruff_cache", "__pycache__", ".mypy_cache", "tests/.pytest_cache"):
        (cartella / nascosta).mkdir(parents=True)
        (cartella / nascosta / "residuo.txt").write_text("x", encoding="utf-8")
    (cartella / "ok.py").write_text("x = 1\n", encoding="utf-8")
    (cartella / "perso.cpython-314.pyc").write_bytes(b"\0")
    modulo = _esporta_metodo()
    monkeypatch.setattr(modulo, "ROOT", sorgente)
    dest = tmp_path / "copia"
    modulo.copy_dir(dest, "_infra/metodo", {})
    trovati = sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*"))
    assert trovati == ["_infra", "_infra/metodo", "_infra/metodo/ok.py", "_infra/metodo/tests"], trovati


def test_lanciatore_non_scrive_pyc(tmp_path):
    (tmp_path / "modulo.py").write_text("VALORE = 7\n", encoding="utf-8")
    script = tmp_path / "principale.py"
    script.write_text("import modulo\nprint(modulo.VALORE)\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONDONTWRITEBYTECODE"}
    r = subprocess.run(["sh", str(LANCIA), str(script)], capture_output=True, text=True, timeout=60, env=env)
    assert r.returncode == 0 and r.stdout.strip() == "7", r.stdout + r.stderr
    assert not (tmp_path / "__pycache__").exists(), sorted(p.name for p in tmp_path.rglob("*"))
