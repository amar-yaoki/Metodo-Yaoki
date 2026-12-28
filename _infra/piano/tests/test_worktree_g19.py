"""G.19 (lista METODO): le verifiche di commit e di origin funzionano anche con GIT_DIR impostato (hook lanciato da un worktree).

Nei worktree Git imposta GIT_DIR nell'hook: vince su `git -C <cartella>` e le verifiche guardavano il repository sbagliato
(«PROVA FALSA» per un commit che esiste in PJ-x/app).
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "metodo"))
import gen_piano as g  # noqa: E402
import guardia_prove as gp  # noqa: E402


def make_repo(path: Path) -> str:
    path.mkdir()
    (path / "who.txt").write_text(path.name, encoding="utf-8")  # different content: the two repos never share a commit id
    for args in (("init", "-q", "-b", "main"), ("add", "-A"), ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "x")):
        subprocess.run(["git", "-C", str(path), *args], check=True, capture_output=True)
    return subprocess.run(["git", "-C", str(path), "rev-parse", "--short", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def test_commit_exists_ignores_git_dir_of_the_hook(tmp_path, monkeypatch):
    docs, code = tmp_path / "docs", tmp_path / "code"
    make_repo(docs)
    sha = make_repo(code)
    monkeypatch.setenv("GIT_DIR", str(docs / ".git"))
    assert g.commit_exists(code, sha) is True


def test_origin_lookup_ignores_git_dir_of_the_hook(tmp_path, monkeypatch):
    docs, code = tmp_path / "docs", tmp_path / "code"
    make_repo(docs)
    make_repo(code)
    (code / "tests").mkdir()
    (code / "tests" / "x.py").write_text("", encoding="utf-8")
    for args in (("add", "-A"), ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "t"),
                 ("update-ref", "refs/remotes/origin/main", "HEAD"), ("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")):
        subprocess.run(["git", "-C", str(code), *args], check=True, capture_output=True)
    monkeypatch.setenv("GIT_DIR", str(docs / ".git"))
    assert gp.origin_lookup(code, "tests/x.py") == ("origin/main", 0)
