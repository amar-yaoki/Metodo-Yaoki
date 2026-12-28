"""X.1 (lista METODO): ogni regola scritta in più file sta in un posto solo (nucleo o un modulo).

Il controllo trova una copia fuori casa e una regola ripetuta nella sua casa; il repository vero è pulito.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_doppioni as cd  # noqa: E402

CONFIG = json.loads(cd.RULES.read_text(encoding="utf-8"))


def fake(tmp_path: Path, files: dict[str, str]) -> list[dict]:
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text, encoding="utf-8")
    config = {"file": ["AGENTS.md", "_docs/metodo/*/SKILL.md"],
              "regole": [{"regola": "no-verify", "casa": "AGENTS.md", "frase": "--no-verify"}]}
    return cd.scan(tmp_path, config)


def test_copy_outside_home_is_found(tmp_path):
    r = fake(tmp_path, {"AGENTS.md": "niente --no-verify\n", "_docs/metodo/x/SKILL.md": "mai --no-verify\n"})
    assert r[0]["problemi"] == ["copia in _docs/metodo/x/SKILL.md:1"]


def test_repeat_in_home_is_found(tmp_path):
    r = fake(tmp_path, {"AGENTS.md": "niente --no-verify\nancora --no-verify\n"})
    assert r[0]["problemi"] == ["2 volte nella sua casa AGENTS.md (righe 1,2)"]


def test_single_home_is_clean(tmp_path):
    r = fake(tmp_path, {"AGENTS.md": "niente --no-verify\n", "_docs/metodo/x/SKILL.md": "rimando: AGENTS.md §5\n"})
    assert r[0]["problemi"] == []


def test_real_repository_has_each_rule_in_one_place():
    bad = {r["regola"]: r["problemi"] for r in cd.scan(cd.ROOT, CONFIG) if r["problemi"]}
    assert bad == {}


def test_states_match_the_nucleus():
    lavoro = (cd.ROOT / "_docs" / "metodo" / "lavoro" / "SKILL.md").read_text(encoding="utf-8")
    assert "rivendicato" not in lavoro
