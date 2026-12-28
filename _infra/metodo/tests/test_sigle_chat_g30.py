"""G.30 (lista METODO): sigla con titolo anche in chat.

`controlla_sigle_chat.py` è un hook Stop di Claude Code: legge dalla trascrizione il testo dell'ultima risposta
e, se una sigla di punto compare la prima volta senza «— titolo», blocca la fine del turno con il motivo.
"""
import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import controlla_sigle_chat as cs  # noqa: E402


def test_bare_id_is_found():
    assert cs.bare_ids("Avvio M.8 adesso.") == ["M.8"]


def test_id_with_title_is_ok():
    assert cs.bare_ids("**M.8 — Piano leggero.** Poi M.8 si unisce.") == []
    assert cs.bare_ids("M.10 – Piano per gruppi") == []


def test_first_mention_decides():
    assert cs.bare_ids("M.8 è pronto. Dopo: M.8 — Piano leggero.") == ["M.8"]


def test_code_spans_and_paths_are_ignored():
    text = "Il file `BRIEF-METODO-G.28-deepseek.md` e ```\nG.28\n``` e _docs/x/G.28.md e test_g28 e v1.0 e 3.5"
    assert cs.bare_ids(text) == []


def test_ranges_and_lists_count_each_id():
    assert cs.bare_ids("Approvati M.7–M.12 e IA.6") == ["M.7", "M.12", "IA.6"]


def transcript(tmp_path, turns):
    """A fake Claude Code transcript (JSONL): `turns` is a list of (role, content)."""
    f = tmp_path / "t.jsonl"
    rows = []
    for role, content in turns:
        rows.append({"type": role, "message": {"role": role, "content": content}})
    f.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return f


def test_last_reply_only(tmp_path):
    f = transcript(tmp_path, [
        ("user", "prima"),
        ("assistant", [{"type": "text", "text": "Vecchia risposta con G.1"}]),
        ("user", "seconda"),
        ("assistant", [{"type": "thinking", "thinking": "penso a M.8"}, {"type": "tool_use", "name": "x", "input": {}}]),
        ("user", [{"type": "tool_result", "content": "G.9 nel risultato"}]),
        ("assistant", [{"type": "text", "text": "Fatto N.16 — Impostazioni da pagina."}]),
    ])
    assert cs.last_reply(f) == "Fatto N.16 — Impostazioni da pagina."


def run_hook(payload, capsys):
    sys.stdin = io.StringIO(json.dumps(payload))
    try:
        code = cs.main([])
    finally:
        sys.stdin = sys.__stdin__
    return code, capsys.readouterr().out


def test_hook_blocks_bare_id(tmp_path, capsys):
    f = transcript(tmp_path, [("user", "x"), ("assistant", [{"type": "text", "text": "Avvio M.8 e M.10."}])])
    code, out = run_hook({"transcript_path": str(f), "stop_hook_active": False}, capsys)
    assert code == 0
    data = json.loads(out)
    assert data["decision"] == "block"
    assert "M.8" in data["reason"] and "M.10" in data["reason"]


def test_hook_passes_good_reply(tmp_path, capsys):
    f = transcript(tmp_path, [("user", "x"), ("assistant", [{"type": "text", "text": "M.8 — Piano leggero è partito."}])])
    assert run_hook({"transcript_path": str(f), "stop_hook_active": False}, capsys) == (0, "")


def test_hook_never_loops(tmp_path, capsys):
    f = transcript(tmp_path, [("user", "x"), ("assistant", [{"type": "text", "text": "Avvio M.8."}])])
    assert run_hook({"transcript_path": str(f), "stop_hook_active": True}, capsys) == (0, "")


def test_hook_survives_bad_input(capsys):
    assert run_hook({"transcript_path": "non/esiste.jsonl"}, capsys) == (0, "")
