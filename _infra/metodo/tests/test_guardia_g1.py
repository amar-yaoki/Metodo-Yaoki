"""G.1 (lista METODO), piano B: il commit di una lista ACCETTAZIONE dichiara chi lo fa.

'Punto: X' (sessione di lavoro) può cambiare solo la riga X; 'Regia: <progetto>' non ha limiti;
senza dichiarazione il commit è fermato. Prima di blocco_dal la guardia avvisa soltanto.
"""
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guardia  # noqa: E402

LIST = """# ACCETTAZIONE TEST R01

## Rotta

- 1. C.13 → C.10

## Fase C

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| C.10 | import CSV | feature | da fare | 11/10 | criterio | |
| C.13 | cestino non cancella le mail | bug | in lavorazione | 12/10 | criterio | |
"""
BLOCK = {"blocco_dal": "2026-10-01"}
WARN = {"blocco_dal": "2026-12-31"}
TODAY = date(2026, 10, 20)
PATH = "PJ-test/docs/internal/ACCETTAZIONE-TEST-R01-11_10_2026.md"


def repo(tmp_path: Path) -> Path:
    """A git repo with the list committed."""
    run = lambda *a: subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)
    tmp_path.mkdir(parents=True, exist_ok=True)
    run("init", "-q")
    f = tmp_path / PATH
    f.parent.mkdir(parents=True)
    f.write_text(LIST, encoding="utf-8")
    run("add", ".")
    run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--no-gpg-sign", "-m", "base")
    return tmp_path


def stage(r: Path, old: str, new: str) -> None:
    f = r / PATH
    f.write_text(f.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
    subprocess.run(["git", "-C", str(r), "add", PATH], check=True)


def check(r, msg, conf=BLOCK):
    return guardia.check_commit(r, msg, conf, TODAY)


def test_work_session_may_change_only_its_row(tmp_path):
    r = repo(tmp_path)
    stage(r, "| in lavorazione | 12/10 |", "| provato | 20/10 |")
    assert check(r, "fix: cestino\n\nPunto: C.13\n").action == "consenti"
    stage(r, "| C.10 | import CSV | feature | da fare |", "| C.10 | import CSV | feature | verificato |")
    d = check(r, "fix: cestino\n\nPunto: C.13\n")
    assert d.action == "blocca" and "C.10" in d.reason


def test_work_session_cannot_touch_rotta_or_add_rows(tmp_path):
    r = repo(tmp_path)
    stage(r, "- 1. C.13 → C.10", "- 1. C.10 → C.13")
    assert check(r, "x\n\nPunto: C.13").action == "blocca"
    r2 = repo(tmp_path / "b")
    stage(r2, "| C.13 | cestino", "| C.14 | nuovo | bug | da approvare | 20/10 | — | |\n| C.13 | cestino")
    assert check(r2, "x\n\nPunto: C.13").action == "blocca"


def test_regia_is_not_limited(tmp_path):
    r = repo(tmp_path)
    stage(r, "- 1. C.13 → C.10", "- 1. C.10 → C.13")
    assert check(r, "docs: rotta\n\nRegia: Prodotto\n").action == "consenti"


def test_commit_without_declaration_is_stopped(tmp_path):
    r = repo(tmp_path)
    stage(r, "| in lavorazione | 12/10 |", "| provato | 20/10 |")
    d = check(r, "docs: aggiorno la lista")
    assert d.action == "blocca" and "Punto:" in d.reason and "Regia:" in d.reason


def test_warning_mode_before_the_date(tmp_path):
    r = repo(tmp_path)
    stage(r, "| C.10 | import CSV | feature | da fare |", "| C.10 | import CSV | feature | verificato |")
    assert check(r, "x\n\nPunto: C.13", conf=WARN).action == "avvisa"


def test_commits_without_lists_are_not_checked(tmp_path):
    r = repo(tmp_path)
    (r / "altro.md").write_text("ciao", encoding="utf-8")
    subprocess.run(["git", "-C", str(r), "add", "altro.md"], check=True)
    assert check(r, "docs: altro").action == "consenti"
