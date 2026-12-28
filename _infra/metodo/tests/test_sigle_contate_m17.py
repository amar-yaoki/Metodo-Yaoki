"""M.17 (lista METODO): l'hook delle sigle (G.30) conta i suoi blocchi, e il riassunto di sessione li riporta.

Approvato dal pilota 27/10 («Approvo tutte le proposte della sezione 2»); il pilota 28/10: «riusciamo a fare M.17 ed M.19?».
Misura di partenza: nella Regia 14 l'hook ha fatto riscrivere più di 10 risposte intere.
Ogni blocco si scrive in un file fuori dal repository (cartella temporanea, come la pagella di N.27);
`--conta [AAAA-MM-GG]` dice quanti blocchi per sessione in quel giorno, per la riga «Sigle G.30:» del riassunto.
La seconda parte del criterio (l'hook chiede di riscrivere solo le righe) scatta solo dopo 3 sessioni sopra 1.
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_sigle_chat as cs  # noqa: E402
from test_sigle_chat_g30 import run_hook, transcript  # noqa: E402


def test_each_block_is_counted_per_session(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cs, "COUNT_DIR", tmp_path / "conta")
    f = transcript(tmp_path, [("user", "x"), ("assistant", [{"type": "text", "text": "Avvio M.8."}])])
    for session in ("s1", "s1", "s2"):
        run_hook({"transcript_path": str(f), "stop_hook_active": False, "session_id": session}, capsys)
    good = transcript(tmp_path, [("user", "x"), ("assistant", [{"type": "text", "text": "Avvio M.8 — Piano leggero."}])])
    run_hook({"transcript_path": str(good), "stop_hook_active": False, "session_id": "s3"}, capsys)
    assert cs.counts(date.today()) == {"s1": 2, "s2": 1}


def test_conta_prints_the_line_for_the_summary(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(cs, "COUNT_DIR", tmp_path / "conta")
    f = transcript(tmp_path, [("user", "x"), ("assistant", [{"type": "text", "text": "Avvio M.8."}])])
    run_hook({"transcript_path": str(f), "stop_hook_active": False, "session_id": "s1"}, capsys)
    assert cs.main(["--conta", date.today().isoformat()]) == 0
    out = capsys.readouterr().out
    assert "Sigle G.30: 1" in out and "s1" in out
    assert json.loads((tmp_path / "conta" / f"sigle-{date.today().isoformat()}.jsonl").read_text(encoding="utf-8")
                      .splitlines()[0])["sigle"] == ["M.8"]
