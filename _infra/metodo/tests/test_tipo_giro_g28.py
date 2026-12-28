"""G.28 (lista METODO): un rapporto VERDE completo vale anche per un commit con lo stesso tree.

`tipo_giro.py --verifica-rapporto` accetta il rapporto di un commit diverso quando
`--repo` mostra lo stesso tree di git (file identici); un solo file diverso = rifiutato.
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import tipo_giro as tg  # noqa: E402


def git(repo, *args):
    """Run git in the fake repository."""
    r = subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout.strip()


def write(repo, files):
    """Write files into the fake repository."""
    for name, text in files.items():
        f = repo / name
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")


def make(tmp_path):
    """Fake repository: A (base), B (empty commit, same tree), C (one file changed)."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    write(repo, {"app/x.py": "1", "docs/a.md": "1"})
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "A")
    a = git(repo, "rev-parse", "HEAD")
    git(repo, "commit", "-q", "--allow-empty", "-m", "B")
    b = git(repo, "rev-parse", "HEAD")
    write(repo, {"app/x.py": "2"})
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "C")
    c = git(repo, "rev-parse", "HEAD")
    return repo, a, b, c


def report(tmp_path, **rows):
    """A report file with `key: value` rows."""
    f = tmp_path / "rapporto.txt"
    f.write_text("\n".join(f"{k}: {v}" for k, v in rows.items()) + "\n", encoding="utf-8")
    return f


def test_same_tree_accepts_the_other_commit(tmp_path):
    repo, a, b, _ = make(tmp_path)
    code, why = tg.check_report(report(tmp_path, tipo="completo", esito="VERDE", commit=a), b, repo)
    assert code == 0
    assert why == f"ok: file identici al commit {a} (tree {git(repo, 'rev-parse', a + '^{tree}')[:12]})"


def test_without_repo_the_other_commit_is_refused(tmp_path):
    repo, a, b, _ = make(tmp_path)
    code, why = tg.check_report(report(tmp_path, tipo="completo", esito="VERDE", commit=a), b)
    assert code == 3
    assert why == f"il rapporto è per il commit «{a}», non per {b}"


def test_one_changed_file_is_refused(tmp_path):
    repo, a, _, c = make(tmp_path)
    code, why = tg.check_report(report(tmp_path, tipo="completo", esito="VERDE", commit=a), c, repo)
    assert code == 3
    assert why == f"il rapporto è per il commit «{a}», con file diversi da {c} (tree diverso)"


def test_red_report_is_refused_even_with_same_tree(tmp_path):
    repo, a, b, _ = make(tmp_path)
    code, why = tg.check_report(report(tmp_path, tipo="completo", esito="ROSSO", commit=a), b, repo)
    assert code == 3
    assert why == "esito «ROSSO»: serve VERDE"


def test_light_report_is_refused_even_with_same_tree(tmp_path):
    repo, a, b, _ = make(tmp_path)
    code, why = tg.check_report(report(tmp_path, tipo="leggero", esito="VERDE", commit=a), b, repo)
    assert code == 3
    assert why == "giro «leggero»: il deploy vuole un giro completo sul commit esatto"


def test_missing_report_commit_is_refused(tmp_path):
    repo, _, b, _ = make(tmp_path)
    missing = "f" * 40
    code, why = tg.check_report(report(tmp_path, tipo="completo", esito="VERDE", commit=missing), b, repo)
    assert code == 3
    assert why == f"commit «{missing}» non trovato in {repo}: servono file identici, controllati da git"


def test_not_a_repository_is_refused(tmp_path):
    repo, a, b, _ = make(tmp_path)
    vuoto = tmp_path / "vuoto"
    vuoto.mkdir()
    code, why = tg.check_report(report(tmp_path, tipo="completo", esito="VERDE", commit=a), b, vuoto)
    assert code == 3
    assert why == f"commit «{a}» non trovato in {vuoto}: servono file identici, controllati da git"


def test_exact_commit_with_repo_is_ok(tmp_path):
    repo, a, _, _ = make(tmp_path)
    assert tg.check_report(report(tmp_path, tipo="completo", esito="VERDE", commit=a), a, repo) == (0, "ok")


def test_cli_accepts_same_tree_with_repo(tmp_path, capsys):
    repo, a, b, _ = make(tmp_path)
    f = report(tmp_path, tipo="completo", esito="VERDE", commit=a)
    assert tg.main(["--verifica-rapporto", str(f), "--commit", b, "--repo", str(repo)]) == 0
    out = capsys.readouterr().out
    assert out.startswith(f"rapporto valido per il deploy di {b}")
    assert "ok: file identici" in out
    assert tg.main(["--verifica-rapporto", str(f), "--commit", b]) == 3
