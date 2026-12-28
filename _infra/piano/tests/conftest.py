"""R.3 (METODO list): in the public copy, which speaks English, the tests still compare the Italian messages."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "metodo"))
import prova_comune  # noqa: E402

prova_comune.lingua_dei_test()
