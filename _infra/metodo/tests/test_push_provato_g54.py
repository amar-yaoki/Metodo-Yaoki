"""G.54: un push su main che porta _infra o .githooks passa solo con la suite completa verde e l'ok del pilota."""
import json
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

METODO = Path(__file__).resolve().parents[1]
ROOT = METODO.parents[1]
sys.path.insert(0, str(METODO))
import guardia_push  # noqa: E402

OGGI = date(2026, 12, 23)
OK = "Pilota 23/12"
ZERO = "0" * 40


def git(repo: Path, *a: str, check: bool = True, env: dict | None = None) -> subprocess.CompletedProcess:
    """Git nel repository di prova, senza hook né identità del PC."""
    return subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid", *a], check=check,
                          capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)


def scrivi(repo: Path, rel: str, testo: str, messaggio: str = "cambio") -> str:
    """Un file, un commit; restituisce lo sha intero."""
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(testo, encoding="utf-8")
    git(repo, "add", "--", rel)
    git(repo, "commit", "-q", "-m", messaggio)
    return git(repo, "rev-parse", "HEAD").stdout.strip()


def rapporto(repo: Path, commit: str, **cambi) -> str:
    """Il rapporto di suite.py per quel commit, committato (verde e completo se non si dice altro)."""
    data = {"commit": commit[:8], "comando": "sh _infra/metodo/lancia.sh -m pytest -q -n auto _infra", "passati": 9, "falliti": 0,
            "copie": {"esito": "verde"}, **cambi}
    return scrivi(repo, f"_docs/suite/SUITE-{commit[:8]}.json", json.dumps(data), "rapporto")


@pytest.fixture
def repo(tmp_path) -> Path:
    """Un repository con un remoto: su GitHub c'è già il primo commit."""
    remoto, r = tmp_path / "remoto.git", tmp_path / "repo"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remoto)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(r)], check=True)
    git(r, "config", "core.autocrlf", "false")
    git(r, "config", "core.hooksPath", str(tmp_path / "nessuno"))
    git(r, "remote", "add", "origin", str(remoto))
    scrivi(r, "_infra/a.py", "a = 1\n", "primo")
    git(r, "push", "-q", "origin", "main")
    return r


def esito(repo: Path, ok: str = OK, ref: str = "refs/heads/main", remoto: str | None = None):
    """Il verdetto della guardia per il push di HEAD."""
    testa = git(repo, "rev-parse", "HEAD").stdout.strip()
    remoto = remoto or git(repo, "rev-parse", "origin/main").stdout.strip()
    return guardia_push.check_push(repo, "origin", f"refs/heads/main {testa} {ref} {remoto}\n", ok, OGGI)


def test_soli_documenti_passano_senza_suite_e_senza_ok(repo):
    scrivi(repo, "_docs/nota.md", "nota\n")
    assert esito(repo, ok="").action == "consenti"


def test_codice_senza_suite_si_ferma_e_dice_quali_commit(repo):
    primo = scrivi(repo, "_infra/a.py", "a = 2\n", "tocca il codice")
    secondo = scrivi(repo, ".githooks/pre-commit", "#!/bin/sh\n", "tocca un hook")
    documento = scrivi(repo, "_docs/nota.md", "nota\n", "solo nota")
    d = esito(repo)
    assert d.action == "blocca"
    assert primo[:8] in d.reason and secondo[:8] in d.reason and "tocca un hook" in d.reason
    assert documento[:8] not in d.reason


def test_suite_verde_e_ok_del_pilota_passa(repo):
    rapporto(repo, scrivi(repo, "_infra/a.py", "a = 2\n"))
    assert esito(repo).action == "consenti"


def test_un_commit_dopo_la_suite_non_e_provato(repo):
    provato = scrivi(repo, "_infra/a.py", "a = 2\n")
    rapporto(repo, provato)
    dopo = scrivi(repo, "_infra/a.py", "a = 3\n")
    d = esito(repo)
    assert d.action == "blocca" and dopo[:8] in d.reason and provato[:8] not in d.reason


@pytest.mark.parametrize("ok", ["", "Pilota", "Pilota 22/12", "23/12"])
def test_senza_ok_di_oggi_con_il_nome_si_ferma(repo, ok):
    rapporto(repo, scrivi(repo, "_infra/a.py", "a = 2\n"))
    d = esito(repo, ok=ok)
    assert d.action == "blocca" and guardia_push.OK_ENV in d.reason


@pytest.mark.parametrize("cambi", [
    {"falliti": 1}, {"passati": 0}, {"copie": {"esito": "ROSSO"}},
    {"comando": "sh _infra/metodo/lancia.sh -m pytest -q -n auto _infra/piano"},
])
def test_rapporto_rosso_vuoto_o_parziale_non_vale(repo, cambi):
    rapporto(repo, scrivi(repo, "_infra/a.py", "a = 2\n"), **cambi)
    assert esito(repo).action == "blocca"


def test_rapporto_non_committato_o_illeggibile_non_vale(repo):
    c = scrivi(repo, "_infra/a.py", "a = 2\n")
    f = repo / "_docs" / "suite" / f"SUITE-{c[:8]}.json"
    f.parent.mkdir(parents=True)
    f.write_text(json.dumps({"commit": c[:8], "comando": "x _infra", "passati": 1, "falliti": 0}), encoding="utf-8")
    assert esito(repo).action == "blocca"
    scrivi(repo, f"_docs/suite/SUITE-{c[:8]}.json", "{rotto", "rapporto rotto")
    assert esito(repo).action == "blocca"


def test_altri_rami_e_cancellazioni_non_si_guardano(repo):
    scrivi(repo, "_infra/a.py", "a = 2\n")
    assert esito(repo, ok="", ref="refs/heads/prova").action == "consenti"
    assert guardia_push.check_push(repo, "origin", f"(delete) {ZERO} refs/heads/main {'1' * 40}\n", "", OGGI).action == "consenti"
    assert guardia_push.check_push(repo, "origin", "", "", OGGI).action == "consenti"


def test_il_primo_commit_di_una_copia_passa_ma_il_secondo_no(repo):
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    assert esito(repo, ok="", remoto=ZERO).action == "consenti"
    scrivi(repo, "_infra/a.py", "a = 2\n")
    assert esito(repo, ok="", remoto=ZERO).action == "blocca"


def test_remoto_sconosciuto_si_guarda_lo_stesso(repo):
    scrivi(repo, "_infra/a.py", "a = 2\n")
    assert esito(repo, remoto="1" * 40).action == "blocca"


def test_unione_di_due_rami_provati_va_provata(repo):
    base = git(repo, "rev-parse", "HEAD").stdout.strip()
    rapporto(repo, scrivi(repo, "_infra/a.py", "a = 2\n"))
    git(repo, "checkout", "-q", "-b", "altro", base)
    rapporto(repo, scrivi(repo, "_infra/b.py", "b = 1\n"))
    git(repo, "checkout", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "unione", "altro")
    unione = git(repo, "rev-parse", "HEAD").stdout.strip()
    d = esito(repo)
    assert d.action == "blocca" and unione[:8] in d.reason
    rapporto(repo, unione)
    assert esito(repo).action == "consenti"


def test_push_vero_con_l_hook(repo):
    """Il git push vero passa dall'hook: fermo senza prova, passa con la suite e l'ok."""
    shutil.copytree(METODO, repo / "_infra" / "metodo", ignore=shutil.ignore_patterns("tests", "log", "__pycache__", "manuale"))
    (repo / ".githooks").mkdir()
    shutil.copy(ROOT / ".githooks" / "pre-push", repo / ".githooks" / "pre-push")
    (repo / ".githooks" / "pre-push").chmod(0o755)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "metodo")
    codice = git(repo, "rev-parse", "HEAD").stdout.strip()
    git(repo, "config", "core.hooksPath", ".githooks")
    pulito = {k: v for k, v in os.environ.items() if k != guardia_push.OK_ENV}
    con_ok = {**pulito, guardia_push.OK_ENV: f"Pilota {date.today():%d/%m}"}
    fermo = git(repo, "push", "origin", "main", check=False, env=con_ok)
    assert fermo.returncode != 0 and codice[:8] in fermo.stderr
    rapporto(repo, codice)
    assert git(repo, "push", "origin", "main", check=False, env=pulito).returncode != 0
    passa = git(repo, "push", "origin", "main", check=False, env=con_ok)
    assert passa.returncode == 0, passa.stderr
