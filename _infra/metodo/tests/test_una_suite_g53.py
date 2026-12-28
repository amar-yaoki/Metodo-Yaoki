"""G.53: una sola suite intera alla volta per PC (una_suite.py), per tutti i progetti."""
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

METODO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(METODO))
import suite  # noqa: E402
import una_suite  # noqa: E402

SCRIPT = str(METODO / "una_suite.py")


@pytest.fixture
def lucchetto(tmp_path, monkeypatch) -> Path:
    """Un lucchetto finto: i test non toccano mai quello vero del PC."""
    f = tmp_path / "suite.lock"
    monkeypatch.setenv("METODO_SUITE_LOCK", str(f))
    monkeypatch.delenv("METODO_SUITE_TURNO", raising=False)
    return f


def occupa(f: Path) -> subprocess.Popen:
    """Un altro processo che tiene il turno finché non lo si ferma."""
    p = subprocess.Popen([sys.executable, SCRIPT, "--nome", "Suite di prova", "--", sys.executable, "-c", "import time; time.sleep(60)"],
                         env={**os.environ, "METODO_SUITE_LOCK": str(f)}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    fine = time.monotonic() + 20
    while time.monotonic() < fine:
        if una_suite.chi(f):
            return p
        time.sleep(0.05)
    p.kill()
    raise AssertionError("il turno non è mai stato preso")


def test_il_secondo_non_parte_e_dice_chi_lo_tiene(lucchetto):
    p = occupa(lucchetto)
    try:
        with pytest.raises(una_suite.Occupato, match="Suite di prova"):
            with una_suite.turno("seconda", attesa=0):
                raise AssertionError("due suite insieme")
        r = subprocess.run([sys.executable, SCRIPT, "--attesa", "0", "--", sys.executable, "-c", "print('partita')"], capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == una_suite.OCCUPATO and "partita" not in r.stdout and "Suite di prova" in r.stderr
    finally:
        p.kill()
        p.wait()


def test_un_processo_ucciso_libera_il_turno(lucchetto):
    p = occupa(lucchetto)
    p.kill()
    p.wait()
    with una_suite.turno("dopo", attesa=5):
        assert "dopo" in una_suite.chi(lucchetto)
    assert una_suite.chi(lucchetto) is None


def test_chi_aspetta_parte_quando_tocca_a_lui(lucchetto):
    p = occupa(lucchetto)
    import threading
    t = threading.Timer(0.5, p.kill)
    t.start()
    inizio = time.monotonic()
    with una_suite.turno("in coda", attesa=20, passo=0.1):
        assert time.monotonic() - inizio >= 0.4
    p.wait()


def test_il_codice_del_comando_torna_uguale(lucchetto):
    r = subprocess.run([sys.executable, SCRIPT, "--", sys.executable, "-c", "raise SystemExit(7)"])
    assert r.returncode == 7


def test_chi_e_dentro_il_turno_non_si_blocca_da_solo(lucchetto):
    dentro = [sys.executable, SCRIPT, "--attesa", "0", "--", sys.executable, "-c", "print('ok')"]
    r = subprocess.run([sys.executable, SCRIPT, "--", *dentro], capture_output=True, text=True)
    assert r.returncode == 0 and "ok" in r.stdout


def test_la_suite_intera_del_metodo_aspetta_il_turno(lucchetto, monkeypatch, capsys):
    monkeypatch.setattr(suite, "dirty", lambda *a: [])
    monkeypatch.setattr(suite, "giro", lambda *a: pytest.fail("la suite è partita senza il turno"))
    p = occupa(lucchetto)
    try:
        assert suite.main(["--attesa", "0"]) == una_suite.OCCUPATO
        assert "Suite di prova" in capsys.readouterr().err
    finally:
        p.kill()
        p.wait()


def test_una_cartella_sola_non_chiede_il_turno(lucchetto, monkeypatch):
    monkeypatch.setattr(suite, "dirty", lambda *a: [])
    monkeypatch.setattr(suite, "giro", lambda *a: 0)
    p = occupa(lucchetto)
    try:
        assert suite.main(["--attesa", "0", "--test", "_infra/piano/tests"]) == 0
    finally:
        p.kill()
        p.wait()
