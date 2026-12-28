"""G.23: una regola del Metodo approvata che chiede qualcosa ai progetti compare nel Piano del progetto che non la applica."""
import pytest
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parents[2] / "metodo"))
import gen_piano as g  # noqa: E402
import regole_progetti as rp  # noqa: E402

LISTA = """# ACCETTAZIONE FINTO R01 — 18/10/2026

## Fase T

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| T.1 | Un punto | un punto | processo | da fare | 18/10 | criterio | |
"""
# N.19 parte 6 (64d8f40) ha aggiunto le regole N19.*: N19.manuale e N19.limiti non valgono per un progetto
# senza manuale e senza compose, le altre sì.
IDS = ["K.1", "N.2", "N.4", "G.15", "G.26", "G.43", "N19.giro-pulito", "N19.cartelle", "N19.anteprima", "N19.smoke", "N19.axe"]


def fake_project(tmp_path: Path) -> Path:
    """A project with an empty git repository in app/ and no file of the Metodo."""
    project = tmp_path / "PJ-finto"
    (project / "docs" / "internal").mkdir(parents=True)
    (project / "docs" / "internal" / "ACCETTAZIONE-FINTO-R01-18_10_2026.md").write_text(LISTA, encoding="utf-8")
    (project / "app").mkdir()
    subprocess.run(["git", "init", "-q", str(project / "app")], check=True)
    return project


def piano_avvisi(project: Path) -> list[str]:
    assert g.main([str(project)]) == 0
    data = json.loads((project / "docs" / "progettuali" / "PIANO-FINTO.json").read_text(encoding="utf-8"))
    return [a for a in data["avvisi"] if a.startswith("Regola del Metodo non applicata")]


def ids_of(avvisi: list[str]) -> list[str]:
    return [a.split(":")[1].split("—")[0].strip() for a in avvisi]


def test_project_without_anything_gets_a_warning_per_rule(tmp_path):
    if not (Path(__file__).resolve().parents[2] / "_docs/ACCETTAZIONE-METODO-R01-11_10_2026.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/ACCETTAZIONE-METODO-R01-11_10_2026.md")
    avvisi = piano_avvisi(fake_project(tmp_path))
    assert sorted(ids_of(avvisi)) == sorted(IDS)
    assert any(a.startswith("Regola del Metodo non applicata: K.1 — ") for a in avvisi)


def test_adding_the_file_of_a_rule_removes_only_its_warning(tmp_path):
    if not (Path(__file__).resolve().parents[2] / "_docs/ACCETTAZIONE-METODO-R01-11_10_2026.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/ACCETTAZIONE-METODO-R01-11_10_2026.md")
    project = fake_project(tmp_path)
    repo = project / "app"
    (repo / "KERNEL.md").write_text(
        "# Kernel\n\n## Invarianti\n- ID stabili\n\n## File del kernel\n- `app/core/*.py`\n\n## Test\n- `tests/test_core.py`\n",
        encoding="utf-8")
    import controlla_kernel
    (repo / ".metodo").mkdir()
    (repo / ".metodo" / "controlla_kernel.py").write_text(
        controlla_kernel.HEADER + Path(controlla_kernel.__file__).read_text(encoding="utf-8"), encoding="utf-8")
    assert sorted(ids_of(piano_avvisi(project))) == sorted(i for i in IDS if i != "K.1")


def test_check_works_without_the_copy_in_the_project(tmp_path):
    if not (Path(__file__).resolve().parents[2] / "_docs/ACCETTAZIONE-METODO-R01-11_10_2026.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/ACCETTAZIONE-METODO-R01-11_10_2026.md")
    repo = fake_project(tmp_path) / "app"
    assert not (repo / ".metodo").exists()
    assert [r["id"] for r in rp.mancanti(repo)] == IDS or sorted(r["id"] for r in rp.mancanti(repo)) == sorted(IDS)


def test_rule_not_verified_in_the_metodo_list_gives_no_warning(tmp_path, monkeypatch):
    repo = fake_project(tmp_path) / "app"
    regole = [dict(r, id="ZZ.99") if r["id"] == "K.1" else r for r in rp.REGOLE]
    monkeypatch.setattr(rp, "REGOLE", regole)
    assert "ZZ.99" not in ids_of(rp.avvisi(repo))
    assert "K.1" not in ids_of(rp.avvisi(repo))


def test_metodo_piano_has_no_such_warnings(tmp_path):
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-11_10_2026.md"
    lista.write_text(LISTA, encoding="utf-8")
    assert g.main(["--lista", str(lista)]) == 0
    data = json.loads((tmp_path / "piano" / "PIANO-PROVA.json").read_text(encoding="utf-8"))
    assert not [a for a in data["avvisi"] if a.startswith("Regola del Metodo")]
