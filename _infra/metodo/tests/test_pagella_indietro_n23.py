"""N.23 (lista METODO): la pagella avvisa se la cartella è indietro rispetto al ramo remoto.

La pagella aggiorna i riferimenti remoti con `fetch` (al massimo 20 secondi), conta i commit
`HEAD..@{u}` e mette il risultato in `pag["indietro"]`; `show_pagella` lo stampa in testa.
Se il fetch fallisce usa l'ultimo stato noto e lo dice; senza ramo remoto dice che non ha
controllato. Niente rete: il remoto è un repository nudo in `tmp_path`.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import myaoki  # noqa: E402


def git(repo: Path, *args: str, check: bool = True, timeout: int = 30) -> subprocess.CompletedProcess:
    """Git in a fake repository; no network, only local paths."""
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=check, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=timeout,
    )


def write(f: Path, text: str) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")


def init_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.email", "prova@prova")
    git(path, "config", "user.name", "prova")
    # N.34 with N.49: without settings the Method speaks English; the Italian lines below are checked word for word
    write(path / ".metodo" / "impostazioni.json", json.dumps({"lingua": "it"}))
    return path


def commit(path: Path, name: str, text: str, message: str) -> None:
    write(path / name, text)
    git(path, "add", name)
    git(path, "commit", "-q", "-m", message)


def bare_remote(tmp_path: Path) -> Path:
    remote = tmp_path / "remoto.git"
    subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(remote)], check=True)
    return remote


def repo_with_remote(tmp_path: Path) -> tuple[Path, Path]:
    """A work repo whose current branch tracks `origin` and has one pushed commit."""
    remote = bare_remote(tmp_path)
    work = init_repo(tmp_path / "work")
    commit(work, "a.txt", "1\n", "primo")
    git(work, "remote", "add", "origin", str(remote))
    git(work, "push", "-q", "-u", "origin", "HEAD")
    return work, remote


def another_clone(remote: Path, tmp_path: Path, commits: int) -> Path:
    """A second clone that pushes `commits` new commits to the bare remote."""
    other = tmp_path / "other"
    subprocess.run(["git", "clone", "-q", str(remote), str(other)], check=True)
    git(other, "config", "user.email", "prova@prova")
    git(other, "config", "user.name", "prova")
    for i in range(commits):
        commit(other, f"b{i}.txt", f"{i}\n", f"remoto {i}")
    git(other, "push", "-q", "origin", "HEAD")
    return other


def test_aligned_has_no_warning(tmp_path, capsys):
    work, _ = repo_with_remote(tmp_path)
    pag = myaoki.pagella(work)
    assert pag["indietro"] == {"commit": 0, "remoto": "origin/main", "motivo": ""}
    myaoki.show_pagella(pag)
    out = capsys.readouterr().out
    assert out.startswith("N.19 — Pagella")


def test_behind_prints_the_count_before_the_pagella(tmp_path, capsys):
    work, remote = repo_with_remote(tmp_path)
    another_clone(remote, tmp_path, 2)
    pag = myaoki.pagella(work)
    assert pag["indietro"]["commit"] == 2
    assert pag["indietro"]["remoto"] == "origin/main"
    assert pag["indietro"]["motivo"] == ""
    myaoki.main([str(work), "--applica"])
    first = capsys.readouterr().out.splitlines()[0]
    assert "indietro di 2 commit" in first
    assert "origin/main" in first
    assert "versione vecchia" in first


def test_no_upstream_says_not_checked(tmp_path, capsys):
    repo = init_repo(tmp_path / "solo")
    commit(repo, "a.txt", "1\n", "primo")
    pag = myaoki.pagella(repo)
    assert pag["indietro"]["commit"] is None
    assert "nessun ramo remoto" in pag["indietro"]["motivo"]
    myaoki.main([str(repo), "--applica"])
    first = capsys.readouterr().out.splitlines()[0]
    assert "Non ho controllato" in first
    assert "nessun ramo remoto" in first


def test_fetch_failure_uses_the_last_known_state(tmp_path, capsys):
    work, remote = repo_with_remote(tmp_path)
    another_clone(remote, tmp_path, 2)
    git(work, "fetch", "-q", "origin")  # the last known state is now 2 commits ahead
    remote.rename(tmp_path / "remoto-sparito.git")  # the remote disappears
    pag = myaoki.pagella(work)
    assert pag["indietro"]["commit"] == 2
    assert pag["indietro"]["remoto"] == "origin/main"
    assert "fetch" in pag["indietro"]["motivo"]
    myaoki.main([str(work), "--applica"])
    first = capsys.readouterr().out.splitlines()[0]
    assert "Non ho controllato" in first
    assert "indietro di 2 commit" in first
    assert "ultimo stato noto" in first
    assert "versione vecchia" in first


def test_json_contains_indietro(tmp_path, capsys):
    work, _ = repo_with_remote(tmp_path)
    code = myaoki.main([str(work), "--applica", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert code in (0, 1)
    assert data["indietro"] == {"commit": 0, "remoto": "origin/main", "motivo": ""}
