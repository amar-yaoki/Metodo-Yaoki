"""N.19 parte 2, pezzo 2: checklist del pilota (`.metodo/checklist.json`) e sua riga nel Piano."""
import json
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "_infra" / "piano"))

import controlla_checklist as cc  # noqa: E402
import gen_piano  # noqa: E402

OGGI = date(2026, 10, 19)


def repo_with(tmp_path, voci):
    """A repository folder with a checklist made of `voci`."""
    d = tmp_path / ".metodo"
    d.mkdir()
    (d / "checklist.json").write_text(json.dumps({"voci": voci}), encoding="utf-8")
    return tmp_path


def voce(regola="sicurezza:1", firma="pilota:19/10", **extra):
    """A checklist entry."""
    return {"regola": regola, "data": "2026-10-19", "firma": firma, **extra}


def test_no_file_means_no_entries(tmp_path):
    assert cc.check(tmp_path, OGGI) == []


def test_signed_entry_is_ok(tmp_path):
    res = cc.check(repo_with(tmp_path, [voce()]), OGGI)
    assert res == [{"regola": "sicurezza:1", "ok": True, "motivo": ""}]


def test_unsigned_entry_fails(tmp_path):
    res = cc.check(repo_with(tmp_path, [voce(firma="")]), OGGI)
    assert res[0]["ok"] is False and "firma" in res[0]["motivo"]


def test_badly_formed_signature_fails(tmp_path):
    res = cc.check(repo_with(tmp_path, [voce(firma="ok")]), OGGI)
    assert res[0]["ok"] is False


def test_expired_entry_fails(tmp_path):
    res = cc.check(repo_with(tmp_path, [voce(scadenza="2026-10-18")]), OGGI)
    assert res[0]["ok"] is False and "scadut" in res[0]["motivo"]


def test_entry_expiring_today_is_still_ok(tmp_path):
    assert cc.check(repo_with(tmp_path, [voce(scadenza="2026-10-19")]), OGGI)[0]["ok"] is True


def test_missing_from_registry(tmp_path):
    repo = repo_with(tmp_path, [voce("sicurezza:1")])
    entries = [{"id": "sicurezza:1", "riscontro": "pilota"}, {"id": "sicurezza:3", "riscontro": "pilota"},
               {"id": "ux:2", "riscontro": "revisione"}]
    assert cc.mancanti(repo, entries) == ["sicurezza:3"]


def test_avvisi_only_for_failed_entries(tmp_path):
    repo = repo_with(tmp_path, [voce("sicurezza:1"), voce("sicurezza:3", firma="")])
    avvisi = cc.avvisi(repo, OGGI)
    assert len(avvisi) == 1 and "sicurezza:3" in avvisi[0]


def test_main_exit_code(tmp_path, capsys):
    bad, good = tmp_path / "bad", tmp_path / "good"
    bad.mkdir()
    good.mkdir()
    assert cc.main([str(repo_with(bad, [voce("sicurezza:3", firma="")]))]) == 1
    assert "✗ sicurezza:3" in capsys.readouterr().out
    assert cc.main([str(repo_with(good, [voce()]))]) == 0


def test_piano_shows_failed_entries():
    data = {"sections": [], "scorecard": [], "checklist": [
        {"regola": "sicurezza:1", "ok": True, "motivo": ""},
        {"regola": "sicurezza:3", "ok": False, "motivo": "non firmata"}]}
    out = [w for w in gen_piano.warnings(data) if "sicurezza:" in w]
    assert len(out) == 1 and "sicurezza:3" in out[0] and "non firmata" in out[0]


def test_add_checklist_fills_data(tmp_path):
    repo = repo_with(tmp_path, [voce(firma="")])
    data = {"sections": []}
    gen_piano.add_checklist(data, repo, OGGI)
    assert data["checklist"][0]["ok"] is False
