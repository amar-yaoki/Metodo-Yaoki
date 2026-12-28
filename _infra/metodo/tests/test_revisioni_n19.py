"""N.19 parte 2, pezzo 3: revisioni datate (`.metodo/revisioni.json`) delle regole «revisione»."""
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import controlla_revisioni as cr  # noqa: E402

OGGI = date(2026, 10, 19)
REGISTRO = [{"id": "ux:2", "riscontro": "revisione"}, {"id": "ux:3", "riscontro": "revisione"},
            {"id": "sicurezza:1", "riscontro": "pilota"}]


def root_with(tmp_path, revisioni):
    """A Metodo root with a revisioni file."""
    d = tmp_path / ".metodo"
    d.mkdir()
    (d / "revisioni.json").write_text(json.dumps({"revisioni": revisioni}), encoding="utf-8")
    return tmp_path


def rev(regola, data, esito="ok", chi="regia"):
    """A review entry."""
    return {"regola": regola, "data": data, "esito": esito, "chi": chi}


def test_no_file_every_revision_rule_is_late(tmp_path):
    out = cr.in_ritardo(tmp_path, REGISTRO, OGGI)
    assert [r["regola"] for r in out] == ["ux:2", "ux:3"] and out[0]["ultima"] is None


def test_recent_review_is_fine(tmp_path):
    root = root_with(tmp_path, [rev("ux:2", "2026-10-01"), rev("ux:3", "2026-10-19")])
    assert cr.in_ritardo(root, REGISTRO, OGGI) == []


def test_old_review_is_late(tmp_path):
    root = root_with(tmp_path, [rev("ux:2", "2026-09-18"), rev("ux:3", "2026-10-19")])
    out = cr.in_ritardo(root, REGISTRO, OGGI)
    assert [(r["regola"], r["giorni"]) for r in out] == [("ux:2", 31)]


def test_thirty_days_exactly_is_still_fine(tmp_path):
    root = root_with(tmp_path, [rev("ux:2", "2026-09-19"), rev("ux:3", "2026-09-19")])
    assert cr.in_ritardo(root, REGISTRO, OGGI) == []


def test_latest_review_counts(tmp_path):
    root = root_with(tmp_path, [rev("ux:2", "2026-08-01"), rev("ux:2", "2026-10-10"), rev("ux:3", "2026-10-10")])
    assert cr.in_ritardo(root, REGISTRO, OGGI) == []


def test_only_revisione_rules_are_listed(tmp_path):
    root = root_with(tmp_path, [])
    assert "sicurezza:1" not in [r["regola"] for r in cr.in_ritardo(root, REGISTRO, OGGI)]


def test_main_exit_code(tmp_path, capsys):
    (tmp_path / "_infra" / "metodo").mkdir(parents=True)
    (tmp_path / "_infra" / "metodo" / "registro_regole.json").write_text(json.dumps({"regole": REGISTRO}), encoding="utf-8")
    assert cr.main(["--radice", str(tmp_path), "--oggi", "2026-10-19"]) == 1
    assert "✗ ux:2" in capsys.readouterr().out
    root_with(tmp_path, [rev("ux:2", "2026-10-19"), rev("ux:3", "2026-10-19")])
    assert cr.main(["--radice", str(tmp_path), "--oggi", "2026-10-19"]) == 0
