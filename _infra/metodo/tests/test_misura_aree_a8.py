"""A.8 (lista METODO): misura delle aree fissa.

`misura_aree.py <progetto>` conta con gli stessi comandi ogni volta: `except Exception` e `except:` nudi,
catch vuoti, colori fissi. Due lanci danno la stessa uscita; uno strumento assente è «non misurato», mai 0;
un percorso inesistente dà codice 2.
"""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "_infra" / "metodo" / "misura_aree.py"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True, encoding="utf-8")


def fake(tmp_path: Path) -> Path:
    (tmp_path / "a.py").write_text(
        "try:\n    pass\nexcept Exception:\n    pass\ntry:\n    pass\nexcept Exception as e:\n    pass\n"
        "try:\n    pass\nexcept:\n    pass\n", encoding="utf-8")
    (tmp_path / "b.vue").write_text("<style>a{color:#fff;background:#00ff00}</style>\n", encoding="utf-8")
    (tmp_path / "c.js").write_text("const c = '#abc';\ntry { x() } catch (e) {}\n", encoding="utf-8")
    skipped = tmp_path / "node_modules"
    skipped.mkdir()
    (skipped / "d.js").write_text("const c = '#123456';\n", encoding="utf-8")
    return tmp_path


def value(out: str, label: str) -> str:
    for line in out.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0].startswith(label):
            return cells[1]
    raise AssertionError(f"riga «{label}» assente:\n{out}")


def test_counts(tmp_path):
    r = run(str(fake(tmp_path)))
    assert r.returncode == 0, r.stderr
    assert value(r.stdout, "except Exception") == "2"
    assert value(r.stdout, "except nudo") == "1"
    assert value(r.stdout, "colori fissi") == "3"
    assert value(r.stdout, "catch vuoti") == "1"
    assert "Comando/metodo" in r.stdout


def test_two_runs_same_output(tmp_path):
    p = str(fake(tmp_path))
    assert run(p).stdout == run(p).stdout


def test_missing_tool_is_not_zero(tmp_path):
    p = fake(tmp_path)
    # G.56: an empty PATH is not enough, the programs are also searched where pip puts them
    code = ("import runpy, sys, sysconfig; sysconfig.get_path = lambda *a, **k: '/nonexistent'; "
            f"sys.path.insert(0, {str(SCRIPT.parent)!r}); sys.argv = ['x', {str(p)!r}]; runpy.run_path({str(SCRIPT)!r}, run_name='__main__')")
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, encoding="utf-8",
                       env={"PATH": "/nonexistent", "PYTHONPATH": "", "METODO_LINGUA": os.environ.get("METODO_LINGUA", "")})
    assert r.returncode == 0, r.stderr
    assert value(r.stdout, "import inutilizzati").startswith("non misurato")
    assert value(r.stdout, "complessità").startswith("non misurato")


def test_missing_path_is_2(tmp_path):
    assert run(str(tmp_path / "nope")).returncode == 2
