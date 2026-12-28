"""R.3 (METODO list): in the public copy, which speaks English, the tests still compare the Italian messages."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "metodo"))
import prova_comune  # noqa: E402

prova_comune.lingua_dei_test()


@pytest.fixture()
def lingua_della_radice(monkeypatch):
    """For a test about the language of a root (generated copies, scripts launched in another folder): no language imposed."""
    monkeypatch.delenv(prova_comune.originali.AMBIENTE, raising=False)
