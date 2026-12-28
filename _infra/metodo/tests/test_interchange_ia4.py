"""IA.4 (lista METODO): `_interchange/` contiene solo brief e consegne aperti; il resto è in archivio con INDEX."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_interchange as ci  # noqa: E402


def make(tmp_path: Path, live: list[str], archived: list[str], index: str) -> Path:
    (tmp_path / "_interchange").mkdir()
    (tmp_path / "_interchange-archive").mkdir()
    for name in live:
        (tmp_path / "_interchange" / name).write_text("x", encoding="utf-8")
    for name in archived:
        (tmp_path / "_interchange-archive" / name).write_text("x", encoding="utf-8")
    (tmp_path / "_interchange-archive" / "INDEX.md").write_text(index, encoding="utf-8")
    return tmp_path


def test_brief_delivery_and_patch_are_allowed(tmp_path):
    root = make(tmp_path, ["BRIEF-ALFA-C.9-deepseek-v3.2.md", "CONSEGNA-ALFA-C.9-deepseek-v3.2.md", "c9.patch"], [], "")
    assert ci.problems(root) == []


def test_old_names_are_out_of_form(tmp_path):
    root = make(tmp_path, ["PROMPT-QWEN-ALFA-FASE1.md", "TASK-CL-verify-R02-21_07_2026.md", "BRIEF-senza-forma.md"], [], "")
    assert len(ci.problems(root)) == 3


def test_archived_file_needs_its_index_line(tmp_path):
    root = make(tmp_path, [], ["A.md", "B.md"], "- `A.md` — riassunto\n")
    assert ci.problems(root) == ["_interchange-archive/B.md: manca la riga in INDEX.md"]


def test_real_repository_is_clean():
    assert ci.problems(ci.ROOT) == []
