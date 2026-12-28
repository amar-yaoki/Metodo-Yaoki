"""N.1 (lista METODO): AGENTS.md è il nucleo (≤ 50 righe), CLAUDE.md lo importa in ≤ 5 righe.

Nessuna informazione del vecchio CLAUDE.md si perde: la mappa assegna ogni riga non vuota a un
file vivo, dove una frase di controllo deve esserci (controlla_mappa.py).
"""
import pytest
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_mappa  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]


def test_agents_is_short_and_versioned():
    agents = ROOT / "AGENTS.md"
    assert agents.exists() and len(agents.read_text(encoding="utf-8").splitlines()) <= 50
    ignored = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", "AGENTS.md"]).returncode == 0
    assert not ignored


def test_claude_imports_agents_in_5_lines():
    lines = (ROOT / "CLAUDE.md").read_text(encoding="utf-8").splitlines()
    assert len(lines) <= 5 and "@AGENTS.md" in lines


def test_old_claude_is_archived_whole():
    if not (ROOT / "_docs/archive/R03-12_10_2026/CLAUDE.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/archive/R03-12_10_2026/CLAUDE.md")
    old = ROOT / "_docs" / "archive" / "R03-12_10_2026" / "CLAUDE.md"
    assert old.exists() and len(old.read_text(encoding="utf-8").splitlines()) >= 170


def test_every_path_in_agents_exists():
    assert controlla_mappa.missing_paths(ROOT / "AGENTS.md", ROOT) == []


def test_real_map_has_no_gaps():
    if not (ROOT / "_docs/archive/R03-12_10_2026/CLAUDE.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/archive/R03-12_10_2026/CLAUDE.md")
    assert controlla_mappa.check(ROOT / "_infra" / "metodo" / "mappa_nucleo.json", ROOT) == []


def test_map_finds_uncovered_line_and_missing_phrase(tmp_path):
    (tmp_path / "old.md").write_text("riga uno\n\nriga tre\n", encoding="utf-8")
    (tmp_path / "dest.md").write_text("qui c'è riga uno\n", encoding="utf-8")
    m = tmp_path / "mappa.json"
    m.write_text(json.dumps({"originale": "old.md", "unita": [
        {"nome": "uno", "righe": [1, 1], "dove": "dest.md", "frase": "riga uno"},
        {"nome": "tre", "righe": [2, 2], "dove": "dest.md", "frase": "riga tre"}]}), encoding="utf-8")
    problems = controlla_mappa.check(m, tmp_path)
    assert any("riga 3" in p for p in problems)
    assert any("tre" in p and "dest.md" in p for p in problems)
