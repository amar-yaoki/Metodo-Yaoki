"""M.20 (lista METODO): se le ultime 3 sessioni hanno più di 1 blocco G.30 ciascuna, l'hook chiede solo le righe.

Approvato dal pilota 01/11 («portiamoli avanti tutti»). Il blocco resta sempre: cambia solo il motivo.
Sotto la soglia (meno di 3 sessioni, una a 1 blocco, storico illeggibile) il motivo è quello di prima.
"""
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_sigle_chat as cs  # noqa: E402
from test_sigle_chat_g30 import run_hook, transcript  # noqa: E402

OLD = "Riscrivi la risposta per il pilota"
ONLY = "Riscrivi solo le righe"
TEXT = "Intro.\nAvvio M.8 adesso.\nFine."


def seed(tmp_path, monkeypatch, history):
    """history: list of (days ago, session, blocks), written oldest first."""
    monkeypatch.setattr(cs, "COUNT_DIR", tmp_path / "conta")
    for ago, session, n in history:
        for _ in range(n):
            cs.record(session, ["M.1"], date.today() - timedelta(days=ago))


def hook(tmp_path, capsys, text=TEXT):
    f = transcript(tmp_path, [("user", "x"), ("assistant", [{"type": "text", "text": text}])])
    code, out = run_hook({"transcript_path": str(f), "stop_hook_active": False}, capsys)
    assert code == 0
    return out


def test_three_sessions_over_one_ask_only_the_lines(tmp_path, capsys, monkeypatch):
    seed(tmp_path, monkeypatch, [(2, "a", 2), (1, "b", 3), (0, "c", 2)])
    out = hook(tmp_path, capsys)
    assert '"decision": "block"' in out and ONLY in out and OLD not in out
    assert "Avvio M.8 adesso." in out and "Intro." not in out


def test_only_the_last_three_sessions_count(tmp_path, capsys, monkeypatch):
    seed(tmp_path, monkeypatch, [(3, "old", 1), (2, "a", 2), (1, "b", 2), (0, "c", 2)])
    assert ONLY in hook(tmp_path, capsys)


def test_two_sessions_keep_the_old_reason(tmp_path, capsys, monkeypatch):
    seed(tmp_path, monkeypatch, [(1, "b", 3), (0, "c", 2)])
    out = hook(tmp_path, capsys)
    assert '"decision": "block"' in out and OLD in out and ONLY not in out


def test_one_session_at_one_keeps_the_old_reason(tmp_path, capsys, monkeypatch):
    seed(tmp_path, monkeypatch, [(2, "a", 2), (1, "b", 1), (0, "c", 2)])
    out = hook(tmp_path, capsys)
    assert '"decision": "block"' in out and OLD in out and ONLY not in out


def test_unreadable_history_keeps_the_old_reason(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cs, "COUNT_DIR", tmp_path / "conta")
    (tmp_path / "conta").mkdir()
    (tmp_path / "conta" / f"sigle-{date.today().isoformat()}.jsonl").write_bytes(b"\xff\xfe\x00 not utf8\n")
    out = hook(tmp_path, capsys)
    assert '"decision": "block"' in out and OLD in out and ONLY not in out


def test_long_lines_are_shortened_and_few(tmp_path, capsys, monkeypatch):
    seed(tmp_path, monkeypatch, [(2, "a", 2), (1, "b", 2), (0, "c", 2)])
    text = "\n".join(f"Riga {i} con M.{i} e {'x' * 300}" for i in range(1, 8))
    out = hook(tmp_path, capsys, text)
    assert ONLY in out and "x" * 200 not in out and "Riga 6" not in out


def test_pure_decision():
    assert cs.rewrite_only_lines([2, 3, 2]) is True
    assert cs.rewrite_only_lines([1, 3, 2]) is False
    assert cs.rewrite_only_lines([3, 2]) is False
    assert cs.rewrite_only_lines([]) is False
