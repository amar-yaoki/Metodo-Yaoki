"""G.26/G.28 (lista METODO): la copia di tipo_giro.py funziona anche fuori da un repository.

Il deploy di un progetto (19/10) estrae `.metodo/tipo_giro.py` del commit in un file di /tmp
(`mktemp`) e lo lancia: lì `Path(__file__).parent` è la radice e non ha genitori,
quindi il calcolo della radice del Metodo non deve far cadere lo script.
"""
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "tipo_giro.py"


def load_as(fake_file: str) -> dict:
    """Run the module body as if the file lived at fake_file (main() is not called)."""
    ns = {"__file__": fake_file, "__name__": "tipo_giro_probe"}
    exec(compile(SOURCE.read_text(encoding="utf-8"), fake_file, "exec"), ns)
    return ns


def test_copy_loads_from_a_temp_file_at_the_filesystem_root():
    ns = load_as("/tmp.2kubLEOJMA")
    assert callable(ns["main"])


def test_copy_still_finds_the_method_root_from_infra():
    ns = load_as(str(SOURCE))
    assert ns["ROOT"] == SOURCE.parents[2]
