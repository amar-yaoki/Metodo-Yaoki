"""G.4 (lista METODO): un settings.json versionato con ≤ 40 «consenti»; il locale potato ogni mese.

controlla_permessi segnala: settings.json mancante, più di 40 «consenti», potatura mancante o
più vecchia di 31 giorni. pota_permessi svuota il locale, ne salva una copia datata e annota la data.
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_permessi as cp  # noqa: E402
import pota_permessi  # noqa: E402

TODAY = date(2026, 11, 20)


def settings(path: Path, allow: list[str], deny: list[str] | None = None) -> Path:
    """Write a settings file with the given rules."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"permissions": {"allow": allow, "deny": deny or []}}), encoding="utf-8")
    return path


def test_versioned_missing_is_a_problem(tmp_path):
    assert cp.check_versioned(tmp_path / "settings.json")


def test_versioned_over_40_allow_is_a_problem(tmp_path):
    f = settings(tmp_path / "settings.json", [f"Bash(echo {i})" for i in range(41)])
    problems = cp.check_versioned(f)
    assert problems and "41" in problems[0]


def test_versioned_40_allow_is_fine(tmp_path):
    f = settings(tmp_path / "settings.json", [f"Bash(echo {i})" for i in range(40)])
    assert cp.check_versioned(f) == []


def test_pruning_missing_is_a_problem(tmp_path):
    assert cp.check_pruning(tmp_path / "potatura.json", TODAY)


def test_pruning_older_than_31_days_is_a_problem(tmp_path):
    reg = tmp_path / "potatura.json"
    reg.write_text(json.dumps({"ultima": "2026-10-12"}), encoding="utf-8")
    problems = cp.check_pruning(reg, TODAY)
    assert problems and "39" in problems[0]


def test_pruning_recent_is_fine(tmp_path):
    reg = tmp_path / "potatura.json"
    reg.write_text(json.dumps({"ultima": "2026-11-01"}), encoding="utf-8")
    assert cp.check_pruning(reg, TODAY) == []


def test_prune_empties_local_keeps_copy_and_writes_date(tmp_path):
    local = settings(tmp_path / ".claude" / "settings.local.json", ["Bash(php -v)", "Bash(npm ls *)"], ["Read(**/.env)"])
    archive, reg = tmp_path / ".claude" / "archivio", tmp_path / "potatura.json"
    removed = pota_permessi.pota(local, archive, reg, TODAY)
    assert removed == ["Bash(php -v)", "Bash(npm ls *)"]
    assert json.loads(local.read_text(encoding="utf-8"))["permissions"] == {"allow": [], "deny": []}
    copy = archive / "settings.local-2026-11-20.json"
    assert json.loads(copy.read_text(encoding="utf-8"))["permissions"]["allow"] == ["Bash(php -v)", "Bash(npm ls *)"]
    data = json.loads(reg.read_text(encoding="utf-8"))
    assert data["ultima"] == "2026-11-20" and data["regole_tolte"] == 3
    assert cp.check_pruning(reg, TODAY) == []
