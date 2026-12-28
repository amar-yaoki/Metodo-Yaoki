"""A.14 (lista METODO): un controllo cieco si ferma.

Un hook che non riesce a leggere ciò che deve controllare (indice di git rotto, file dell'indice illeggibile, commit che
non c'è) esce rosso e dice cosa non ha letto, mai verde. Un caso per ogni hook, più `controlla_kernel.py`, che nei
progetti gira da solo come copia (`non_copiare.py` legge i file dal disco, non da git).
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import ci_metodo  # noqa: E402

IT = {**os.environ, "PYTHONIOENCODING": "utf-8"}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=prova", "-c", "user.email=prova@prova",
                           "-c", "core.hooksPath=nessuno", *args], check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """Un repository con gli hook veri, un commit e un file pronto da committare."""
    shutil.copytree(ROOT / ".githooks", tmp_path / ".githooks")
    shutil.copytree(ROOT / "_infra", tmp_path / "_infra", ignore=shutil.ignore_patterns("tests", "__pycache__", "log"))
    git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "a.txt").write_text("uno\n", encoding="utf-8")
    git(tmp_path, "add", "a.txt")
    git(tmp_path, "commit", "-qm", "primo")
    (tmp_path / "a.txt").write_text("due\n", encoding="utf-8")
    git(tmp_path, "add", "a.txt")
    (tmp_path / "MSG").write_text("prova\n", encoding="utf-8")
    return tmp_path


def hook(repo: Path, name: str, *args: str, stdin: str = "") -> subprocess.CompletedProcess:
    return subprocess.run([ci_metodo.bash(), f".githooks/{name}", *args], cwd=repo, input=stdin, capture_output=True, text=True,
                          encoding="utf-8", env=IT)


def rompi_indice(repo: Path) -> None:
    (repo / ".git" / "index").write_bytes(b"non e' un indice")


@pytest.mark.parametrize("name,args", [("pre-commit", ()), ("commit-msg", ("MSG",))])
def test_indice_illeggibile_ferma_il_commit(repo, name, args):
    assert hook(repo, name, *args).returncode == 0, "con l'indice buono il commit passa"
    rompi_indice(repo)
    r = hook(repo, name, *args)
    assert r.returncode != 0, r.stdout + r.stderr
    assert "A.14" in r.stdout + r.stderr and "git diff --cached" in r.stdout + r.stderr


def test_file_dell_indice_illeggibile_ferma_il_commit(repo):
    """Il contenuto di un file pronto non si legge: la ricerca dei segreti non può dire «nessun segreto»."""
    sha = git(repo, "rev-parse", ":a.txt")
    oggetto = repo / ".git" / "objects" / sha[:2] / sha[2:]
    oggetto.chmod(0o666)
    oggetto.unlink()
    r = hook(repo, "pre-commit")
    assert r.returncode != 0, r.stdout + r.stderr
    assert "a.txt" in r.stdout + r.stderr and "A.14" in r.stdout + r.stderr


def test_commit_illeggibile_ferma_il_push(repo):
    buono, assente = git(repo, "rev-parse", "HEAD"), "1" * 40
    riga = "refs/heads/main {} refs/heads/main " + "0" * 40 + "\n"
    assert hook(repo, "pre-push", "origin", stdin=riga.format(buono)).returncode == 0
    r = hook(repo, "pre-push", "origin", stdin=riga.format(assente))
    assert r.returncode != 0, r.stdout + r.stderr
    assert "A.14" in r.stderr and assente[:8] in r.stderr


def test_la_copia_di_un_progetto_si_ferma_da_sola(repo):
    """Nei progetti gli hook sono altri: lo script stesso deve accorgersi che git non risponde."""
    cmd = [sys.executable, str(repo / "_infra" / "metodo" / "controlla_kernel.py"), "MSG"]
    assert subprocess.run(cmd, cwd=repo, capture_output=True, env=IT).returncode == 0
    rompi_indice(repo)
    r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, encoding="utf-8", env=IT)
    assert r.returncode == 3, r.stdout + r.stderr
    assert "A.14" in r.stdout + r.stderr
