"""R.2 e R.6 (lista METODO): i passi del README si eseguono come scritti in una cartella nuova e non lasciano residui.

I comandi si LEGGONO dal README della copia esportata (inglese e italiano), non si riscrivono qui: se il README cambia,
cambia la prova. Ordine: il blocco «Da una copia, senza clone», poi i passi 2, 3 e 4 di «Installare», poi il Piano di
«Usarlo ogni giorno». La cartella dell'utente è finta: il passo 3 scrive lì, mai in quella vera.
Il passo 4 è il comando vero con due test scelti (uno confronta un messaggio in italiano, R.3): lanciare qui tutta la suite chiamerebbe di nuovo questo file.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "_infra" / "metodo"
README = {"en": ("README.md", "## Install", "### From a copy", "## Use it every day"),
          "it": ("README.it.md", "## Installare", "### Da una copia", "## Usarlo ogni giorno")}
RESIDUI = {"__pycache__", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
SH = shutil.which("sh") or "sh"


def comandi(testo: str, lingua: str) -> tuple[list[str], list[str], list[str]]:
    """The commands as written: the block «from a copy», the numbered steps after the first, the Plan of every day."""
    _, install, copia, giorno = README[lingua]
    sezione = testo.split(install, 1)[1].split("\n## ", 1)[0]
    passi, da_copia = sezione.split(copia, 1)
    blocco = re.search(r"^```\w*\n(.*?)^```", da_copia, re.S | re.M).group(1).splitlines()
    numerati = [c for riga in passi.splitlines() if re.match(r"[2-9]\. ", riga) for c in re.findall(r"`(sh [^`]+)`", riga)]
    piano = [c for c in re.findall(r"`(sh [^`]+)`", testo.split(giorno, 1)[1].split("\n## ", 1)[0]) if "--lista" in c]
    return blocco, numerati, piano[:1]


def installa(lingua: str, base: Path) -> tuple[Path, Path, list[tuple[str, int, str]]]:
    """A copy on a «new PC», with every step of the README done; the outcome of each command."""
    copia, casa = base / "copia", base / "casa"
    casa.mkdir()
    r = subprocess.run([sys.executable, str(HERE / "esporta_metodo.py"), "--dest", str(copia)], capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, r.stderr
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PYTHON", "PYTEST", "METODO_"))}
    env |= {"HOME": str(casa), "USERPROFILE": str(casa), "GIT_AUTHOR_NAME": "Prova", "GIT_AUTHOR_EMAIL": "prova@example.test",
            "GIT_COMMITTER_NAME": "Prova", "GIT_COMMITTER_EMAIL": "prova@example.test"}
    testo = (copia / README[lingua][0]).read_text(encoding="utf-8")
    blocco, numerati, piano = comandi(testo, lingua)
    esiti = []
    for comando in [*blocco, *numerati, *piano]:
        if not comando.strip() or (os.name == "nt" and comando.startswith("chmod ")):
            continue  # the README says to skip chmod on Windows
        vero = comando + " -k 'test_lanciatore_non_scrive_pyc or test_kernel_without_declaration'" if "-m pytest" in comando else comando
        fatto = subprocess.run([SH, "-c", vero], cwd=copia, env=env, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", stdin=subprocess.DEVNULL, timeout=300)
        esiti.append((comando, fatto.returncode, (fatto.stdout + fatto.stderr)[-1500:]))
    return copia, casa, esiti


@pytest.mark.parametrize("lingua", ["en", "it"])
def test_i_passi_del_readme_come_scritti(lingua, tmp_path):
    """One test per language: the installation is long and with `-n auto` every test would do it again."""
    copia, casa, esiti = installa(lingua, tmp_path)
    assert [e for e in esiti if e[1] != 0] == []
    fatti = " ".join(c for c, _, _ in esiti)
    for pezzo in ("git init", "git commit", "gen_skill.py", "gen_agents.py", "gen_comandi.py", "-m pytest", "gen_piano.py"):
        assert pezzo in fatti, f"passo non trovato nel README: {pezzo}"
    assert list(casa.rglob("myaoki.md")), "il passo 3 non ha installato /myaoki"
    # one test after the other the suite takes very long: who installs thinks it is stuck
    assert all("-n auto" in c for c, _, _ in esiti if "-m pytest" in c)
    rimasti = sorted(p.relative_to(copia).as_posix() for p in copia.rglob("*")
                     if ".git" not in p.relative_to(copia).parts and (p.name in RESIDUI or p.suffix == ".pyc"))
    assert rimasti == [], "R.6: residui dopo i passi"
