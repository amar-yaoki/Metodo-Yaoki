"""N.55 (lista METODO): con Git, con un altro servizio o senza Git.

(a) `myaoki.py` in una cartella senza `.git` parte lo stesso e avvisa in una riga cosa manca;
(b) in una cartella con `.git` quella riga non c'è;
(c) i due README (IT/EN) hanno la sezione «Dove tenerlo» / «Where to keep it» con le tre scelte
    (GitHub, un altro servizio Git, nessun Git).
"""
import subprocess
import sys
from pathlib import Path

METODO = Path(__file__).resolve().parents[1]
ROOT = METODO.parents[1]
LANCIA = METODO / "lancia.sh"


def _myaoki(folder: Path) -> subprocess.CompletedProcess:
    return subprocess.run(["sh", str(LANCIA), str(METODO / "myaoki.py"), str(folder)],
                          capture_output=True, text=True, encoding="utf-8", timeout=120)


def test_senza_git_avvisa_in_una_riga(tmp_path):
    d = tmp_path / "progetto"
    d.mkdir()
    r = _myaoki(d)
    assert r.returncode == 0, r.stdout + r.stderr
    righe = [l for l in r.stdout.splitlines() if "No Git" in l]
    assert len(righe) == 1, r.stdout
    assert "commit" in righe[0] and "Plan" in righe[0]


def test_con_git_nessun_avviso(tmp_path):
    d = tmp_path / "progetto"
    d.mkdir()
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    r = _myaoki(d)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "No Git" not in r.stdout and "Senza Git" not in r.stdout, r.stdout


def test_readme_dove_tenerlo():
    sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
    import gen_strati  # N.56: il solo posto che dice dove sta il README di ogni lingua (banco o copia)
    for lingua, titolo, voci in (("it", "## Dove tenerlo", ("GitHub", "GitLab", "senza Git")),
                                 ("en", "## Where to keep it", ("GitHub", "GitLab", "without Git"))):
        nome = gen_strati.readme()[lingua].name
        t = (ROOT / nome).read_text(encoding="utf-8")
        assert titolo in t, nome
        sez = t.split(titolo, 1)[1].split("\n## ", 1)[0]
        for v in voci:
            assert v in sez, (nome, v)
