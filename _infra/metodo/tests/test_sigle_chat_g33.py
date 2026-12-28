"""G.33 (lista METODO): sigla con titolo senza riscrivere tutto.

Una sigla già scritta con il titolo in una risposta precedente della stessa conversazione non blocca più;
il blocco resta per la sigla che compare la prima volta senza titolo.
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import controlla_sigle_chat as cs  # noqa: E402
from test_sigle_chat_g30 import run_hook, transcript  # noqa: E402,F401


import pytest  # noqa: E402


@pytest.fixture(autouse=True)
def _isolated_count_dir(tmp_path, monkeypatch):
    """M.20: the hook reads the history of blocks; these tests must not depend on the real one of this PC."""
    monkeypatch.setattr(cs, "COUNT_DIR", tmp_path / "conta")


def test_titled_earlier_in_conversation(tmp_path):
    f = transcript(tmp_path, [
        ("user", "prima"),
        ("assistant", [{"type": "text", "text": "Parto con M.8 — Piano leggero e cito G.1 da sola."}]),
        ("user", "seconda"),
        ("assistant", [{"type": "text", "text": "Ora M.8 è finito."}]),
    ])
    assert cs.titled_before(f) == {"M.8"}


def test_hook_skips_id_titled_before(tmp_path, capsys):
    f = transcript(tmp_path, [
        ("user", "prima"),
        ("assistant", [{"type": "text", "text": "M.8 — Piano leggero è partito."}]),
        ("user", "seconda"),
        ("assistant", [{"type": "text", "text": "M.8 è finito."}]),
    ])
    assert run_hook({"transcript_path": str(f), "stop_hook_active": False}, capsys) == (0, "")


def test_hook_still_blocks_new_bare_id(tmp_path, capsys):
    f = transcript(tmp_path, [
        ("user", "prima"),
        ("assistant", [{"type": "text", "text": "M.8 — Piano leggero è partito."}]),
        ("user", "seconda"),
        ("assistant", [{"type": "text", "text": "M.8 è finito, ora O.17."}]),
    ])
    code, out = run_hook({"transcript_path": str(f), "stop_hook_active": False}, capsys)
    reason = json.loads(out)["reason"]
    assert "O.17" in reason and "M.8" not in reason


def test_title_only_in_user_message_does_not_count(tmp_path, capsys):
    f = transcript(tmp_path, [
        ("user", "fai M.8 — Piano leggero"),
        ("assistant", [{"type": "text", "text": "M.8 è partito."}]),
    ])
    code, out = run_hook({"transcript_path": str(f), "stop_hook_active": False}, capsys)
    assert json.loads(out)["decision"] == "block"
