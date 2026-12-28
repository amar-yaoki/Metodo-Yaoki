"""G.34 nei progetti (decisione del pilota 28/12, «Blocca, con preavviso»): dal giorno scritto in `guardia.json` un «provato»
con un test ma senza la prova completa ferma il commit anche in un progetto; prima è un avviso che dice da quando blocca.
Il messaggio dà un comando che nel progetto funziona.
"""
import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

METODO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(METODO))
import myaoki  # noqa: E402

TABELLA = "# L\n\n## Fase A\n\n| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|---|\n"
GIORNO = date.fromisoformat(json.loads((METODO / "guardia.json").read_text(encoding="utf-8")).get("suite_blocco_dal_progetti", "2027-01-11"))


@pytest.fixture
def repo(tmp_path):
    """A project aligned with the Metodo, with a real test and a row «provato» without the full proof, staged."""
    r = tmp_path / "negozio"
    git(tmp_path, "init", "-q", "-b", "main", str(r))
    for rel, testo in (("tests/test_uno.py", "def test_uno():\n    assert True\n"), ("docs/internal/ACCETTAZIONE-NEGOZIO-R01.md", TABELLA)):
        (r / rel).parent.mkdir(parents=True, exist_ok=True)
        (r / rel).write_text(testo, encoding="utf-8", newline="\n")
    (r / ".metodo").mkdir()
    (r / ".metodo" / "impostazioni.json").write_text('{"lingua": "it"}', encoding="utf-8")
    assert myaoki.main([str(r), "--allinea", "--conferma"]) == 0
    git(r, "add", "-A")
    git(r, "commit", "-qm", "primo")
    riga(r, "test:tests/test_uno.py")
    return r


def git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True, text=True, encoding="utf-8",
                          stdin=subprocess.DEVNULL).stdout.strip()


def riga(r: Path, prove: str) -> None:
    f = r / "docs" / "internal" / "ACCETTAZIONE-NEGOZIO-R01.md"
    f.write_text(TABELLA + f"| G.1 | Uno | c | codice | provato | 28/12 | {prove} | |\n", encoding="utf-8", newline="\n")
    git(r, "add", "-A")


def guardia(r: Path, giorno: date) -> tuple[list[str], list[str]]:
    """(blocks, warnings) of the copy of the guard in `.metodo/`, on that day, away from the Metodo."""
    codice = ("import sys, json; from datetime import date; from pathlib import Path; sys.path.insert(0, '.metodo'); import guardia_prove; "
              f"print(json.dumps(guardia_prove.check_staged(Path('.').resolve(), today=date.fromisoformat('{giorno}'))))")
    p = subprocess.run([sys.executable, "-I", "-c", codice], cwd=r, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert p.returncode == 0, p.stderr
    return tuple(json.loads(p.stdout.strip().splitlines()[-1]))


def test_prima_avvisa_e_dice_da_quando_blocca(repo):
    blocchi, avvisi = guardia(repo, GIORNO - timedelta(days=1))
    assert blocchi == [] and len(avvisi) == 1
    assert GIORNO.strftime("%d/%m/%Y") in avvisi[0] and "--radice" in avvisi[0]


def test_dal_giorno_scritto_blocca(repo):
    blocchi, _ = guardia(repo, GIORNO)
    assert len(blocchi) == 1 and "G.34" in blocchi[0], blocchi


def test_con_la_prova_completa_del_progetto_passa(repo):
    """La via c'è davvero: `suite.py --radice` scrive il rapporto del progetto e la guardia lo accetta."""
    git(repo, "commit", "-qm", "lavoro")
    p = subprocess.run([sys.executable, str(METODO / "suite.py"), "--radice", str(repo), "--test", "tests", "--fila"], capture_output=True,
                       text=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120)
    assert p.returncode == 0, p.stdout + p.stderr
    rapporto = next((repo / "_docs" / "suite").glob("SUITE-*.json"))
    riga(repo, f"test:tests/test_uno.py · suite:{rapporto.relative_to(repo).as_posix()}")
    assert guardia(repo, GIORNO + timedelta(days=30)) == ([], [])


def test_nel_metodo_il_giorno_non_cambia():
    assert json.loads((METODO / "guardia.json").read_text(encoding="utf-8"))["suite_blocco_dal"] == "2026-10-28"
