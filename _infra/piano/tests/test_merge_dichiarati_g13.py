"""G.13 (lista METODO): un merge di una PR fatto dal pilota su GitHub non compare nel Piano come «commit senza
dichiarazione» quando i commit uniti sono dichiarati.

Trovato 15/10: dopo il merge della PR #2 il Piano avvisava per 02fd593 («Merge pull request #2»).
Un merge che porta solo commit già dichiarati non è un avviso; un merge che cambia la lista per conto
suo (conflitto risolto a mano, ritocco nel merge) lo resta.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

NAME = "ACCETTAZIONE-T-R01-12_10_2026.md"
LIST = ("# L\n\n## F\n\n| ID | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|\n"
        "| T.1 | a | processo | da fare | 12/10 | criterio | |\n"
        "| T.2 | b | processo | da fare | 12/10 | criterio | |\n"
        "| T.3 | c | processo | da fare | 12/10 | criterio | |\n")


def run(repo: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                          capture_output=True, text=True).stdout.strip()


def commit(repo: Path, text: str, msg: str) -> str:
    """Write the list, commit it (no hooks in the temp repo) and return the short hash."""
    (repo / NAME).write_text(text, encoding="utf-8")
    run(repo, "add", ".")
    run(repo, "commit", "-q", "--no-gpg-sign", "-m", msg)
    return run(repo, "rev-parse", "--short", "HEAD")


def pr_repo(tmp_path: Path) -> tuple[str, str]:
    """Guard commit on main, a declared PR commit on a branch, a declared commit on main; returns (guard, main)."""
    run(tmp_path, "init", "-q", "-b", "main")
    guard = commit(tmp_path, LIST, "arriva la guardia\n\nRegia: metodo")
    run(tmp_path, "checkout", "-q", "-b", "pr")
    commit(tmp_path, LIST.replace("| a | processo | da fare", "| a | processo | provato"), "lavoro\n\nPunto: T.1")
    run(tmp_path, "checkout", "-q", "main")
    main = commit(tmp_path, LIST.replace("| c | processo | da fare", "| c | processo | provato"), "altro\n\nPunto: T.3")
    return guard, main


def flagged(repo: Path, guard: str) -> list[str]:
    data = g.parse(LIST)
    g.verify_declarations(data, repo, NAME, guard)
    return [w for w in g.warnings(data) if "SENZA DICHIARAZIONE" in w]


def test_clean_merge_of_declared_commits_is_not_reported(tmp_path):
    guard, _ = pr_repo(tmp_path)
    run(tmp_path, "merge", "-q", "--no-ff", "--no-gpg-sign", "pr", "-m",
        "Merge pull request #2 from proprietario/pr")
    merge = run(tmp_path, "rev-parse", "--short", "HEAD")
    assert run(tmp_path, "log", "--format=%h", f"{guard}..HEAD", "--", NAME).splitlines()[0] == merge
    assert flagged(tmp_path, guard) == []


def test_merge_that_changes_the_list_by_itself_is_reported(tmp_path):
    guard, _ = pr_repo(tmp_path)
    run(tmp_path, "merge", "-q", "--no-ff", "--no-commit", "pr")
    text = (tmp_path / NAME).read_text(encoding="utf-8").replace("| b | processo | da fare", "| b | processo | verificato")
    (tmp_path / NAME).write_text(text, encoding="utf-8")
    run(tmp_path, "add", ".")
    run(tmp_path, "commit", "-q", "--no-gpg-sign", "-m", "Merge pull request #3 from proprietario/pr")
    merge = run(tmp_path, "rev-parse", "--short", "HEAD")
    found = flagged(tmp_path, guard)
    assert len(found) == 1 and merge in found[0], found


def test_plain_commit_without_declaration_is_still_reported(tmp_path):
    guard, _ = pr_repo(tmp_path)
    bad = commit(tmp_path, LIST.replace("| b | processo | da fare", "| b | processo | verificato"), "senza dichiarazione")
    found = flagged(tmp_path, guard)
    assert len(found) == 1 and bad in found[0], found
