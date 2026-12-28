"""G.15 (lista METODO): regola «non peggiorare».

`non_peggiorare.py <progetto> [--base <ramo>]` confronta le misure di A.8 ora contro il ramo base:
peggiora = codice 3 (con misura e differenza); uguale o in calo = 0; un tetto in `.metodo/soglie.json`
vale anche con base più alta; «non misurato» non blocca; ramo base o percorso inesistente = 2.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "_infra" / "metodo" / "non_peggiorare.py"
sys.path.insert(0, str(SCRIPT.parent))

EXC = "try:\n    pass\nexcept Exception:\n    pass\n"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True)


def repo(tmp_path: Path, base_n: int, now_n: int) -> Path:
    """Fake repository: branch main with base_n `except Exception`, then a second commit on branch lavoro with now_n."""
    git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "a.py").write_text(EXC * base_n, encoding="utf-8")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "base")
    git(tmp_path, "checkout", "-q", "-b", "lavoro")
    (tmp_path / "a.py").write_text(EXC * now_n, encoding="utf-8")
    git(tmp_path, "commit", "-q", "--allow-empty", "-am", "ora")
    return tmp_path


def test_peggiora_blocca(tmp_path):
    r = run(str(repo(tmp_path, 1, 2)), "--base", "main")
    assert r.returncode == 3
    out = r.stdout + r.stderr
    assert "except Exception" in out and "+1" in out and "Peggiora" in out


def test_uguale_o_in_calo_passa(tmp_path):
    assert run(str(repo(tmp_path, 2, 2)), "--base", "main").returncode == 0
    other = tmp_path / "x"
    other.mkdir()
    assert run(str(repo(other, 3, 1)), "--base", "main").returncode == 0


def test_tetto_superato_con_base_piu_alta(tmp_path):
    p = repo(tmp_path, 5, 4)
    (p / ".metodo").mkdir()
    (p / ".metodo" / "soglie.json").write_text(json.dumps({"except_exception": {"tetto": 3}}), encoding="utf-8")
    r = run(str(p), "--base", "main")
    assert r.returncode == 3 and "tetto" in (r.stdout + r.stderr)


def test_non_misurato_non_blocca():
    import non_peggiorare as n
    miss = "non misurato (strumento mancante)"
    lines, bad = n.confronta({"complessità C+": miss}, {"complessità C+": "4"}, {})
    assert bad == [] and "non misurato" in "\n".join(lines)


def test_ramo_base_inesistente(tmp_path):
    assert run(str(repo(tmp_path, 1, 1)), "--base", "nonesiste").returncode == 2


def test_percorso_inesistente(tmp_path):
    assert run(str(tmp_path / "nulla")).returncode == 2


def test_file_ignorati_da_git_non_contano(tmp_path):
    """G.15b: a folder ignored by git (e.g. .venv with installed libraries) must not count as «ora»."""
    r0 = repo(tmp_path, 1, 1)
    (r0 / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    git(r0, "add", ".gitignore")
    git(r0, "commit", "-q", "-m", "ignore")
    (r0 / ".venv").mkdir()
    (r0 / ".venv" / "lib.py").write_text(EXC * 50, encoding="utf-8")
    r = run(str(r0), "--base", "main")
    assert r.returncode == 0, r.stdout + r.stderr
