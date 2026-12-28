"""G.34 (lista METODO): «provato» solo con la suite verde.

Una riga che il commit porta a `provato` con un `test:` deve avere anche un run della suite completa:
`ci:` (verde, P.2), `giro:` (giro pulito del progetto) o `suite:<rapporto>` (suite locale del Metodo,
scritta da `suite.py`). Senza run: avviso fino a `suite_blocco_dal` (guardia.json), poi blocco.
Un `suite:` che non esiste, che ha test falliti o che è girato su un commit che non contiene quelli della riga
è una prova falsa: blocca subito. Le righe non toccate dal commit non contano (come P.10).
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guardia_prove  # noqa: E402
import suite  # noqa: E402

PATH = "_docs/ACCETTAZIONE-PROVA-R01-25_10_2026.md"
HEAD = ("# ACCETTAZIONE PROVA R01\n\n## Fase C\n\n| ID | Criterio | Tipo | Stato | Data | Prove | Note |\n"
        "|---|---|---|---|---|---|---|\n")
PRIMA, DOPO = date(2026, 10, 25), date(2099, 1, 1)


def git(repo: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True).stdout.strip()


def repo(tmp_path: Path) -> tuple[Path, str]:
    """A repo with a test file, a list with C.1 «da fare», and a code commit; returns (repo, code commit)."""
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "t@t")
    git(tmp_path, "config", "user.name", "t")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_vero.py").write_text("def test_ok():\n    pass\n", encoding="utf-8")
    (tmp_path / PATH).parent.mkdir(parents=True)
    (tmp_path / PATH).write_text(HEAD + "| C.1 | c | bug | da fare | 25/10 | criterio | |\n", encoding="utf-8")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "codice")
    return tmp_path, git(tmp_path, "rev-parse", "--short", "HEAD")


def report(r: Path, commit: str, falliti: int = 0, name: str = "SUITE-prova.json") -> str:
    """A committed suite report; returns its path."""
    rel = f"_docs/suite/{name}"
    (r / rel).parent.mkdir(parents=True, exist_ok=True)
    (r / rel).write_text(json.dumps({"commit": commit, "passati": 10, "falliti": falliti, "saltati": 0}), encoding="utf-8")
    git(r, "add", rel)
    git(r, "commit", "-q", "-m", "rapporto")
    return rel


def stage(r: Path, prove: str) -> None:
    (r / PATH).write_text(HEAD + f"| C.1 | c | bug | provato | 25/10 | {prove} | |\n", encoding="utf-8")
    git(r, "add", PATH)


def test_provato_with_test_but_no_run_warns_before_the_day(tmp_path):
    r, c = repo(tmp_path)
    stage(r, f"criterio · test:tests/test_vero.py · commit:docs@{c}")
    blocks, warns = guardia_prove.check_staged(r, fetch=lambda x: None, today=PRIMA)
    assert not blocks and any("G.34" in w and "C.1" in w for w in warns)


def test_provato_with_test_but_no_run_blocks_from_the_day(tmp_path):
    r, c = repo(tmp_path)
    stage(r, f"criterio · test:tests/test_vero.py · commit:docs@{c}")
    blocks, _ = guardia_prove.check_staged(r, fetch=lambda x: None, today=DOPO)
    assert any("G.34" in b and "C.1" in b for b in blocks)


def test_green_suite_report_on_a_later_commit_passes(tmp_path):
    r, c = repo(tmp_path)
    rel = report(r, git(r, "rev-parse", "--short", "HEAD"))
    stage(r, f"criterio · test:tests/test_vero.py · commit:docs@{c} · suite:{rel}")
    blocks, warns = guardia_prove.check_staged(r, fetch=lambda x: None, today=DOPO)
    assert not blocks and not any("G.34" in w for w in warns)


def test_red_or_missing_or_older_suite_is_a_false_proof(tmp_path):
    r, c = repo(tmp_path)
    rossa = report(r, c, falliti=3, name="SUITE-rossa.json")
    for prove in (f"suite:{rossa}", "suite:_docs/suite/SUITE-manca.json"):
        stage(r, f"criterio · test:tests/test_vero.py · commit:docs@{c} · {prove}")
        blocks, _ = guardia_prove.check_staged(r, fetch=lambda x: None, today=PRIMA)
        assert any("C.1" in b and "suite:" in b for b in blocks), prove
    vecchia = report(r, git(r, "rev-list", "--max-parents=0", "HEAD")[:7], name="SUITE-vecchia.json")
    (r / "nuovo.txt").write_text("x", encoding="utf-8")
    git(r, "add", "nuovo.txt")
    git(r, "commit", "-q", "-m", "codice dopo")
    dopo = git(r, "rev-parse", "--short", "HEAD")
    stage(r, f"criterio · test:tests/test_vero.py · commit:docs@{dopo} · suite:{vecchia}")
    blocks, _ = guardia_prove.check_staged(r, fetch=lambda x: None, today=PRIMA)
    assert any("C.1" in b and "suite:" in b for b in blocks)


def test_ci_or_giro_count_as_a_run(tmp_path):
    r, c = repo(tmp_path)
    stage(r, f"criterio · test:tests/test_vero.py · commit:docs@{c} · giro:deploy/giri/{c}.json")
    blocks, warns = guardia_prove.check_staged(r, fetch=lambda x: None, today=DOPO)
    assert not any("G.34" in m for m in blocks + warns)


def test_suite_script_refuses_a_dirty_tree_and_writes_a_report(tmp_path):
    r, c = repo(tmp_path)
    (r / "tests" / "test_vero.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    assert suite.main(["--radice", str(r), "--test", "tests"]) == 1
    git(r, "commit", "-q", "-am", "pulito")
    assert suite.main(["--radice", str(r), "--test", "tests"]) == 0
    head = git(r, "rev-parse", "--short", "HEAD")
    data = json.loads((r / "_docs" / "suite" / f"SUITE-{head}.json").read_text(encoding="utf-8"))
    assert data["commit"] == head and data["falliti"] == 0 and data["passati"] == 1 and data["test_falliti"] == []
    (r / "tests" / "test_rosso.py").write_text("def test_no():\n    assert False\n", encoding="utf-8")
    git(r, "add", "-A")
    git(r, "commit", "-q", "-m", "rosso")
    assert suite.main(["--radice", str(r), "--test", "tests"]) == 3
    head = git(r, "rev-parse", "--short", "HEAD")
    data = json.loads((r / "_docs" / "suite" / f"SUITE-{head}.json").read_text(encoding="utf-8"))
    assert data["test_falliti"] == ["tests/test_rosso.py::test_no"]
