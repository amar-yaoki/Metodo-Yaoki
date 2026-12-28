"""G.39 (lista METODO): i file dei token dichiarati dal progetto non contano tra i «colori fissi».

Approvato dal pilota 01/11 («Sì, urgente»), segnalato da una Regia di progetto: in un progetto i colori della palette Washi stanno
in `frontend/src/style.css`, l'unico posto dove devono stare, e il conteggio di A.8 li contava, bloccando G.15.
`.metodo/soglie.json` → `{"colori_fissi": {"escludi": ["frontend/src/style.css"]}}`: quel file non si conta;
senza la chiave il conteggio resta come prima. Le altre misure non cambiano.
"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MISURA = ROOT / "_infra" / "metodo" / "misura_aree.py"
PEGGIORA = ROOT / "_infra" / "metodo" / "non_peggiorare.py"
TOKENS = "frontend/src/style.css"


def run(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, text=True)


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                   check=True, capture_output=True)


def value(out: str, label: str) -> str:
    for line in out.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0].startswith(label):
            return cells[1]
    raise AssertionError(f"riga «{label}» assente:\n{out}")


def project(tmp_path: Path, escludi: list[str] | None) -> Path:
    """Two colours in the tokens file, one in a component; soglie.json with or without the exclusion."""
    (tmp_path / "frontend" / "src").mkdir(parents=True)
    (tmp_path / TOKENS).write_text(":root{--a:#ffffff;--b:#000}\n", encoding="utf-8")
    (tmp_path / "frontend" / "src" / "App.css").write_text("<style>a{color:#abc}</style>\n", encoding="utf-8")
    (tmp_path / ".metodo").mkdir()
    soglie = {"colori_fissi": {"tetto": 1}}
    if escludi is not None:
        soglie["colori_fissi"]["escludi"] = escludi
    (tmp_path / ".metodo" / "soglie.json").write_text(json.dumps(soglie), encoding="utf-8")
    return tmp_path


def test_tokens_file_is_not_counted(tmp_path):
    r = run(MISURA, str(project(tmp_path, [TOKENS])))
    assert r.returncode == 0, r.stderr
    assert value(r.stdout, "colori fissi") == "1"
    assert TOKENS in r.stdout  # the table says which file is left out


def test_without_the_key_the_count_is_unchanged(tmp_path):
    r = run(MISURA, str(project(tmp_path, None)))
    assert value(r.stdout, "colori fissi") == "3"


def test_non_peggiorare_uses_the_exclusion(tmp_path):
    """New colours added only to the tokens file: no block, and the cap of 1 is respected."""
    p = project(tmp_path, [TOKENS])
    git(p, "init", "-q", "-b", "main")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "base")
    git(p, "checkout", "-q", "-b", "lavoro")
    (p / TOKENS).write_text(":root{--a:#ffffff;--b:#000;--c:#123456;--d:#654321}\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "ora")
    r = run(PEGGIORA, str(p), "--base", "main")
    assert r.returncode == 0, r.stdout + r.stderr


def test_non_peggiorare_still_blocks_outside_the_tokens(tmp_path):
    p = project(tmp_path, [TOKENS])
    git(p, "init", "-q", "-b", "main")
    git(p, "add", "-A")
    git(p, "commit", "-q", "-m", "base")
    git(p, "checkout", "-q", "-b", "lavoro")
    (p / "frontend" / "src" / "App.css").write_text("<style>a{color:#abc;b:#def}</style>\n", encoding="utf-8")
    git(p, "commit", "-q", "-am", "ora")
    r = run(PEGGIORA, str(p), "--base", "main")
    assert r.returncode == 3 and "colori fissi" in (r.stdout + r.stderr)
