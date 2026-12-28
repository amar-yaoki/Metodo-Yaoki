"""G.14 (lista METODO): niente nomi riservati di Windows.

Il criterio: `sh _infra/metodo/lancia.sh _infra/metodo/controlla_nomi_windows.py <cartella>` elenca con file e riga
i percorsi tracciati e le stringhe dei file `.py` che usano un nome riservato di Windows
(CON, PRN, AUX, NUL, COM1-COM9, LPT1-LPT9), anche minuscolo e con estensione, ed esce 3.
I casi si provano con stringhe e con un repository Git finto in `tmp_path`: su Windows non
si possono creare file o cartelle con quei nomi.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import controlla_nomi_windows as cn  # noqa: E402


def git(repo: Path, *args: str) -> str:
    """Run git in the fake repository and return its stdout."""
    result = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return result.stdout


def fake_repo(tmp_path: Path) -> Path:
    """A throw-away Git repository, with no commit needed for `git ls-files`."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    return repo


def track(repo: Path, name: str, text: str) -> None:
    """Write a file and add it to the fake repository's index."""
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    git(repo, "add", "--", name)


def test_reserved_names():
    for name in ["CON", "con", "nul.txt", "NUL.log", "com1", "COM9", "lpt1", "LPT9.tar.gz"]:
        assert cn.is_reserved(name), name
    for name in ["console", "com0", "com10", "lpt10", "auxiliary", "nulify", "foo.con", "ok.txt", ""]:
        assert not cn.is_reserved(name), name


def test_path_components():
    hits = cn.path_hits([
        "ok.txt",
        "con/file.txt",
        "tmp/NUL.log",
        "src/aux",
        "src/com1.py",
        "src/COM10.txt",
        "src/nul.txt",
        "docs/con.toml",
        "src/console.py",
    ])
    assert {(path, part) for path, _, part in hits} == {
        ("con/file.txt", "con"),
        ("tmp/NUL.log", "NUL.log"),
        ("src/aux", "aux"),
        ("src/com1.py", "com1.py"),
        ("src/nul.txt", "nul.txt"),
        ("docs/con.toml", "con.toml"),
    }
    assert all(line == 0 for _, line, _ in hits)


def test_string_literals():
    assert cn.string_hits("con") == ["con"]
    assert cn.string_hits("tmp/NUL.log") == ["NUL.log"]
    assert cn.string_hits(r"aux\x") == ["aux"]
    assert cn.string_hits("C:\\temp\\con\\x") == ["con"]
    assert cn.string_hits("con/") == ["con"]
    assert cn.string_hits("una parola con dentro") == []
    assert cn.string_hits("console") == []
    assert cn.string_hits("") == []


def test_script_finds_reserved_string_in_py_file(tmp_path, capsys):
    repo = fake_repo(tmp_path)
    track(repo, "bad.py", 'ok = "console"\npath = "tmp/NUL.log"\n')

    code = cn.main([str(repo)])

    out = capsys.readouterr().out
    assert code == cn.REFUSED_CODE
    assert "bad.py:2" in out
    assert "NUL.log" in out
    assert "bad.py:1" not in out


def test_script_finds_reserved_tracked_path(tmp_path, capsys, monkeypatch):
    repo = fake_repo(tmp_path)
    track(repo, "ok.py", 'name = "console"\n')
    monkeypatch.setattr(cn, "tracked_files", lambda folder: ["con/file.txt", "ok.py"])

    code = cn.main([str(repo)])

    out = capsys.readouterr().out
    assert code == cn.REFUSED_CODE
    assert "con/file.txt:0" in out
    assert "con" in out


def test_script_passes_clean_repo(tmp_path, capsys):
    repo = fake_repo(tmp_path)
    track(repo, "ok.py", 'name = "console"\n')

    code = cn.main([str(repo)])

    out = capsys.readouterr().out
    assert code == 0
    assert out == ""


def test_script_ignores_itself_and_its_test(tmp_path, capsys):
    repo = fake_repo(tmp_path)
    track(repo, "controlla_nomi_windows.py", 'X = "con"\n')
    track(repo, "test_nomi_windows_g14.py", 'X = "tmp/NUL.log"\n')

    code = cn.main([str(repo)])

    out = capsys.readouterr().out
    assert code == 0
    assert out == ""
