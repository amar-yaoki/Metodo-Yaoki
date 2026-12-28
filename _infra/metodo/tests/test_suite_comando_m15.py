"""M.15 (lista METODO), parte della Regia: `suite.py` lancia la suite in più processi.

DeepSeek ha isolato il test del manuale e misurato fila e parallelo (stessi numeri, 478 s contro 163 s).
Qui il collegamento: `suite.py` usa `-n auto` quando pytest-xdist c'è, e il rapporto dice con quale comando
è girato; `--fila` rifà la suite in un processo solo, per confrontare. I nomi dei test falliti si leggono
anche dall'uscita del parallelo.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import suite  # noqa: E402
from test_suite_verde_g34 import git, repo  # noqa: E402


def _report(r: Path) -> dict:
    head = git(r, "rev-parse", "--short", "HEAD")
    return json.loads((r / "_docs" / "suite" / f"SUITE-{head}.json").read_text(encoding="utf-8"))


def test_suite_runs_in_parallel_and_says_so(tmp_path):
    r, _ = repo(tmp_path)
    (r / "tests" / "test_rosso.py").write_text("def test_no():\n    assert False\n", encoding="utf-8")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "rosso")
    assert suite.main(["--radice", str(r), "--test", "tests"]) == 3
    data = _report(r)
    assert "-n auto" in data["comando"]
    assert data["passati"] == 1 and data["falliti"] == 1 and data["test_falliti"] == ["tests/test_rosso.py::test_no"]


def test_fila_runs_in_one_process(tmp_path):
    r, _ = repo(tmp_path)
    assert suite.main(["--radice", str(r), "--test", "tests", "--fila"]) == 0
    data = _report(r)
    assert "-n" not in data["comando"].split() and data["passati"] == 1
