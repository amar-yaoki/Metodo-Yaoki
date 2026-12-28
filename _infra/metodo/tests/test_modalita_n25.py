"""N.25 (lista METODO): la voce `modalita` delle impostazioni, `standard` o `severa`.

`--imposta modalita=severa` scrive il file; un valore diverso da `standard` o `severa` è rifiutato con un messaggio;
senza la voce vale `standard`; il riepilogo delle impostazioni la mostra. La regola d'uso (come rispondono le IA) sta nel
nucleo, non qui.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import impostazioni as imp  # noqa: E402
import myaoki  # noqa: E402


def write(repo: Path, data: dict) -> None:
    (repo / ".metodo").mkdir(exist_ok=True)
    (repo / ".metodo" / "impostazioni.json").write_text(json.dumps(data), encoding="utf-8")


def read(repo: Path) -> dict:
    return json.loads((repo / ".metodo" / "impostazioni.json").read_text(encoding="utf-8"))


def make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "prog"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo


def test_imposta_modalita_severa_writes_it_in_the_settings_file(tmp_path, capsys):
    repo = make_repo(tmp_path)
    assert myaoki.main([str(repo), "--imposta", "modalita=severa"]) == 0
    assert read(repo)["modalita"] == "severa"
    assert ".metodo/impostazioni.json" in capsys.readouterr().out


def test_imposta_modalita_standard_writes_it(tmp_path):
    repo = make_repo(tmp_path)
    write(repo, {"progetto": "Prova"})
    assert myaoki.main([str(repo), "--imposta", "modalita=standard"]) == 0
    assert read(repo)["modalita"] == "standard" and read(repo)["progetto"] == "Prova"


@pytest.mark.parametrize("value", ["dura", "severa!", "", "Standard"])
def test_a_value_other_than_standard_or_severa_is_refused(tmp_path, capsys, value):
    repo = make_repo(tmp_path)
    assert myaoki.main([str(repo), "--imposta", f"modalita={value}"]) == 1
    out = capsys.readouterr().out
    assert "modalita" in out and ("standard" in out and "severa" in out)
    assert not (repo / ".metodo" / "impostazioni.json").exists()


def test_without_the_entry_standard_applies(tmp_path):
    write(tmp_path, {"progetto": "Prova"})
    got = imp.load(tmp_path)
    assert got["modalita"] == "standard" and imp.defaults()["modalita"] == "standard"
    assert imp.validate({"progetto": "Prova"})["modalita"] == "standard"


def test_summary_easy_shows_the_modalita(tmp_path):
    write(tmp_path, {"modalita": "severa"})
    rows = dict(imp.summary_easy(imp.load(tmp_path)))
    assert rows["Modalità"] == "severa"
    write(tmp_path, {"modalita": "standard"})
    assert dict(imp.summary_easy(imp.load(tmp_path)))["Modalità"] == "standard"


def test_parse_assignment_keeps_the_value_as_text():
    assert imp.parse_assignment("modalita=severa") == ("modalita", "severa")
    assert imp.parse_assignment(" modalita = standard ") == ("modalita", "standard")
