"""N.19 parte 4: coerenza tra registro, controlli, nucleo, moduli e manuale (controlla_coerenza.py), con casi finti."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import controlla_coerenza  # noqa: E402

PROGETTI = 'REGOLE = [\n    {"id": "K.1", "controllo": 1},\n    {"id": "G.26", "controllo": 2},\n]\n'


def build(tmp_path: Path, registro=None, progetti=PROGETTI, myaoki="", skill=None, agents="", checklist=None) -> Path:
    """A fake Metodo root with only the files the coherence check reads."""
    registro = registro if registro is not None else [
        {"id": "x:1", "riscontro": "progetto", "regola_progetto": ["K.1", "G.26"]},
        {"id": "x:2", "riscontro": "pilota"}]
    (tmp_path / "_infra" / "metodo").mkdir(parents=True)
    (tmp_path / "_infra" / "metodo" / "registro_regole.json").write_text(json.dumps({"regole": registro}), encoding="utf-8")
    (tmp_path / "_infra" / "metodo" / "regole_progetti.py").write_text(progetti, encoding="utf-8")
    (tmp_path / "_infra" / "metodo" / "myaoki.py").write_text(myaoki, encoding="utf-8")
    for name, text in (skill if skill is not None else {"alfa": "## Regola 1 — Uno\n\n## Regola 2 — Due\n"}).items():
        (tmp_path / "_docs" / "metodo" / name).mkdir(parents=True)
        (tmp_path / "_docs" / "metodo" / name / "SKILL.md").write_text(text, encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text(agents, encoding="utf-8")
    (tmp_path / ".metodo").mkdir()
    voci = checklist if checklist is not None else [{"regola": "x:2", "data": "", "firma": ""}]
    (tmp_path / ".metodo" / "checklist.json").write_text(json.dumps({"voci": voci}), encoding="utf-8")
    return tmp_path


def problems(root: Path) -> list[str]:
    """Problems with the manual treated as fresh (its own test is below)."""
    return controlla_coerenza.problemi(root, manuale_vecchio=lambda r: False)


def test_root_coerente_e_verde(tmp_path):
    assert problems(build(tmp_path)) == []


def test_regola_progetto_non_citata(tmp_path):
    root = build(tmp_path, registro=[{"id": "x:1", "riscontro": "progetto", "regola_progetto": ["K.1"]}, {"id": "x:2", "riscontro": "pilota"}])
    assert any("G.26" in p and "registro" in p for p in problems(root))


def test_collegamento_fuori_registro(tmp_path):
    root = build(tmp_path, myaoki='PROGETTO_CHECKS = {"K.1": "x:1"}\n')
    assert any("PROGETTO_CHECKS" in p for p in problems(root))


def test_rimando_rotto_in_modulo_e_in_nucleo(tmp_path):
    root = build(tmp_path, skill={"alfa": "## Regola 1 — Uno\n\nVedi `_docs/metodo/alfa/SKILL.md` Regola 7.\n", "beta": "## Regola 1 — B\n"},
                 agents="Vedi `_docs/metodo/beta/SKILL.md` Regola 1 e `_docs/metodo/gamma/SKILL.md` Regola 1.\n")
    found = problems(root)
    assert any("alfa" in p and "Regola 7" in p for p in found)
    assert any("gamma" in p for p in found)
    assert not any("beta" in p for p in found)


def test_rimando_in_stile_vecchio_si_risolve_sul_modulo(tmp_path):
    root = build(tmp_path, agents="Vedi `_docs/ALFA.md` Regola 2, regola alfa Regola 2 e `_docs/ALFA.md` Regola 9.\n")
    found = problems(root)
    assert len([p for p in found if "Regola 9" in p]) == 1 and not any("Regola 2" in p for p in found)


def test_regola_pilota_senza_voce(tmp_path):
    assert any("x:2" in p and "checklist" in p for p in problems(build(tmp_path, checklist=[])))


def test_voce_checklist_su_regola_non_pilota(tmp_path):
    root = build(tmp_path, checklist=[{"regola": "x:2"}, {"regola": "x:1"}, {"regola": "zz:9"}])
    found = problems(root)
    assert any("x:1" in p for p in found) and any("zz:9" in p for p in found)


def test_manuale_vecchio_e_rosso(tmp_path):
    found = controlla_coerenza.problemi(build(tmp_path), manuale_vecchio=lambda r: True)
    assert any("manuale" in p.lower() for p in found)


def test_main_esce_1_con_problemi(tmp_path, capsys):
    root = build(tmp_path, checklist=[])
    assert controlla_coerenza.main([], root=root, manuale_vecchio=lambda r: False) == 1
    assert "✗" in capsys.readouterr().out


def test_collegamento_copy_checks_fuori_registro(tmp_path):
    root = build(tmp_path, myaoki='COPY_CHECKS = {"x:1": ["G.26"]}\n')
    assert any("COPY_CHECKS" in p for p in problems(root))
