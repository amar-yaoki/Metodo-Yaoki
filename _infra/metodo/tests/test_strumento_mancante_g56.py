"""G.56 (lista METODO): se manca il programma che misura il codice, «non peggiorare» ferma il commit.

Prima scriveva «non misurato» e lasciava passare: il codice peggiorava senza che nessuno lo vedesse. Il test toglie il
programma (nascosto a `shutil.which`) e vuole il codice 3 con il comando per installarlo; senza quel tipo di codice passa.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import misura_aree  # noqa: E402
import non_peggiorare  # noqa: E402
import originali  # noqa: E402

WHICH = shutil.which
PROGRAMMI = ("radon", "ruff", "lizard", "shellcheck")


def repo(folder: Path, name: str, text: str) -> Path:
    """A repository with one file, the same on the base branch and now: no measure can get worse."""
    for args in (("init", "-q", "-b", "main"), ("add", "-A"), ("commit", "-q", "-m", "base")):
        if args[0] == "add":
            (folder / name).write_text(text, encoding="utf-8")
        subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@t", *args], check=True, capture_output=True)
    return folder


def hide(monkeypatch, *names: str) -> None:
    """These programs are not on the computer; the others of PROGRAMMI are."""
    def which(cmd, *args, **kwargs):
        if cmd in names:
            return None
        return WHICH(cmd, *args, **kwargs) or (sys.executable if cmd in PROGRAMMI else None)
    monkeypatch.setattr(misura_aree.shutil, "which", which)


@pytest.mark.parametrize("file, text, program, package", [
    ("a.py", "x = 1\n", "radon", "radon"), ("a.py", "x = 1\n", "ruff", "ruff"),
    ("a.php", "<?php\n", "lizard", "lizard"), ("a.sh", "echo ok\n", "shellcheck", "shellcheck-py")])
def test_senza_il_programma_il_commit_si_ferma(tmp_path, monkeypatch, capsys, file, text, program, package):
    hide(monkeypatch, program)
    assert non_peggiorare.main(["x", str(repo(tmp_path, file, text)), "--base", "main"]) == 3
    err = capsys.readouterr().err
    assert program in err and re.search(rf"pip install {package}$", err, re.M), err


@pytest.mark.parametrize("file, text", [("nota.md", "ciao\n"), ("q.sql", "select 1;\n")])
def test_senza_codice_da_misurare_passa(tmp_path, monkeypatch, file, text):
    """No code, or a language for which the Metodo has no program (SQL): nothing to install, nothing to block."""
    hide(monkeypatch, *PROGRAMMI)
    assert non_peggiorare.main(["x", str(repo(tmp_path, file, text)), "--base", "main"]) == 0


def test_il_codice_tolto_non_chiede_il_programma(tmp_path, monkeypatch):
    """What counts is the code of now: a Python file that is only on the base asks for nothing."""
    folder = repo(tmp_path, "a.py", "x = 1\n")
    (folder / "a.py").unlink()
    hide(monkeypatch, *PROGRAMMI)
    assert non_peggiorare.main(["x", str(folder), "--base", "main"]) == 0


def test_il_programma_installato_fuori_dal_path_si_trova(tmp_path, monkeypatch):
    """`pip install` on Windows puts the program in a folder that is often not in the PATH: it is installed all the same."""
    name = "radon.exe" if sys.platform == "win32" else "radon"
    (tmp_path / name).write_bytes(b"")
    (tmp_path / name).chmod(0o755)
    monkeypatch.setenv("PATH", "")
    monkeypatch.setattr(misura_aree.sysconfig, "get_path", lambda *a, **k: str(tmp_path))
    assert Path(misura_aree.program("radon")).name.lower() == name


def test_il_readme_chiede_i_programmi_tra_quelli_che_servono():
    """Installed by the launcher (R.1): with two Pythons on the PC a bare `pip` can fill the one that the Metodo does not use."""
    for lang in ("it", "en"):
        text = originali.percorso(ROOT, "README.md", lang).read_text(encoding="utf-8")
        line = next(r for r in text.splitlines() if "pip install pytest" in r)
        command = re.search(r"`sh _infra/metodo/lancia\.sh -m pip install (pytest [^`]*)`", line).group(1).split()
        assert {"ruff", "radon", "lizard", "shellcheck-py"} <= set(command), (lang, command)


def test_radon_e_ruff_leggono_solo_i_file_di_git(tmp_path, monkeypatch):
    """A.13 holds for them too: a folder of libraries that git ignores is not the project (on a real one it took minutes)."""
    folder = repo(tmp_path, "a.py", "import os\n")
    (folder / ".gitignore").write_text(".venv/\n", encoding="utf-8")
    (folder / ".venv").mkdir()
    (folder / ".venv" / "lib.py").write_text("import os\n", encoding="utf-8")
    seen: list[str] = []
    monkeypatch.setattr(misura_aree, "tool", lambda cmd, root: seen.extend([*cmd, str(root or "")]) or "")
    misura_aree.ruff_value(folder)
    misura_aree.radon_value(folder)
    names = [Path(s).name for s in seen]
    assert names.count("a.py") == 2 and "lib.py" not in names and str(folder) not in seen, seen
