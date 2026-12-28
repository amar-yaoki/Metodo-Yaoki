"""G.7 (lista METODO): il commit avvisa (poi blocca) per stati e numeri che invecchiano.

File controllati: CLAUDE.md, AGENTS.md (radice e PJ-*), _docs/PROGETTI.md, copie della memoria
in _backup-claude-memory/*.md. Solo le righe aggiunte dal commit; le frasi in stati-eccezioni.txt
passano. Prima di blocco_dal la guardia avvisa soltanto.
"""
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import guardia_stati  # noqa: E402

PATTERNS = "STAND-?BY\nCOMPLETAT[OAIE]\n\\b[0-9]+ test\\b\n"
EXCEPTIONS = "completato/risolto/100%\n"
BLOCK = {"blocco_dal": "2026-10-01"}
WARN = {"blocco_dal": "2026-12-31"}
TODAY = date(2026, 10, 20)


def run(repo: Path, *a: str) -> None:
    """Run git in repo."""
    subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True)


def repo(tmp_path: Path) -> Path:
    """A repo with the rule files and a project CLAUDE.md that already has an old stale number."""
    run(tmp_path, "init", "-q")
    run(tmp_path, "config", "user.email", "t@t")
    run(tmp_path, "config", "user.name", "t")
    (tmp_path / ".githooks").mkdir()
    (tmp_path / ".githooks" / "stati-patterns.txt").write_text(PATTERNS, encoding="utf-8")
    (tmp_path / ".githooks" / "stati-eccezioni.txt").write_text(EXCEPTIONS, encoding="utf-8")
    (tmp_path / "PJ-x").mkdir()
    (tmp_path / "PJ-x" / "CLAUDE.md").write_text("# X\nVecchio: 447 test verdi\n", encoding="utf-8")
    run(tmp_path, "add", "-A")
    run(tmp_path, "commit", "-q", "-m", "init")
    return tmp_path


def append(repo: Path, rel: str, text: str) -> None:
    """Append a line to a file and stage it."""
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text((f.read_text(encoding="utf-8") if f.exists() else "") + text + "\n", encoding="utf-8")
    run(repo, "add", rel)


def test_new_stale_number_warns_before_block_date(tmp_path):
    r = repo(tmp_path)
    append(r, "PJ-x/CLAUDE.md", "Oggi 512 test verdi")
    d = guardia_stati.check_staged(r, WARN, TODAY)
    assert d.action == "avvisa" and "512 test" in d.reason


def test_new_stale_number_blocks_after_block_date(tmp_path):
    r = repo(tmp_path)
    append(r, "_docs/PROGETTI.md", "| SH | Alfa | STAND-BY |")
    d = guardia_stati.check_staged(r, BLOCK, TODAY)
    assert d.action == "blocca" and "PROGETTI.md" in d.reason


def test_plain_sentence_passes(tmp_path):
    r = repo(tmp_path)
    append(r, "PJ-x/CLAUDE.md", "Lo stato è solo nella lista ACCETTAZIONE.")
    assert guardia_stati.check_staged(r, BLOCK, TODAY).action == "consenti"


def test_exception_passes(tmp_path):
    r = repo(tmp_path)
    append(r, "CLAUDE.md", 'Nessuna AI scrive "completato/risolto/100%" per un punto non verificato.')
    assert guardia_stati.check_staged(r, BLOCK, TODAY).action == "consenti"


def test_old_lines_and_other_files_are_ignored(tmp_path):
    r = repo(tmp_path)
    append(r, "PJ-x/CLAUDE.md", "Riga nuova senza numeri.")
    append(r, "PJ-x/docs/note.md", "447 test verdi")
    append(r, "_backup-claude-memory/sessioni/SESSIONE-x.md", "COMPLETATO")
    assert guardia_stati.check_staged(r, BLOCK, TODAY).action == "consenti"


def test_memory_copy_is_checked(tmp_path):
    r = repo(tmp_path)
    append(r, "_backup-claude-memory/project_x.md", "v2 COMPLETATA")
    assert guardia_stati.check_staged(r, BLOCK, TODAY).action == "blocca"


def test_full_scan_lists_existing_hits(tmp_path):
    r = repo(tmp_path)
    hits = guardia_stati.scan_all(r)
    assert [(h[0], h[2]) for h in hits] == [("PJ-x/CLAUDE.md", "447 test")]
