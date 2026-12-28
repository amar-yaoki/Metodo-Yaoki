"""M.15 (lista METODO): la suite gira in parallelo, e i test che scrivono restano fuori dal repository.

Criterio: la suite del Metodo gira in piu' processi (pytest-xdist) con gli stessi test
passati, falliti e saltati della suite in fila. Perche' sia possibile, ogni test che
scrive file veri del repository (il test del manuale D.1 e quelli trovati con la misura
delle impronte sha256 del passo (a)) lavora in una cartella temporanea.

N.60: il confronto salta `PJ-*`, `REF-*` e `_backup-claude-memory/`, che altre sessioni scrivono mentre la suite gira
(era la causa dei rossi a caso). Scelta la strada piu' piccola: un filtro sui percorsi, invece di una copia del repository.

Prova: ogni file di `ISOLATI`, lanciato con pytest in un processo a parte, non cambia
l'impronta sha256 di nessun file seguito da git e non crea file nuovi nel repository;
la libreria `pytest-xdist` si importa.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

import pytest

import xdist  # noqa: F401  (M.15: la libreria del parallelo c'e')

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
CACHE = ("__pycache__/", ".pytest_cache/")
# N.60: cartelle che altre sessioni scrivono mentre la suite gira (progetti, riferimenti, memoria): il test isolato
# non puo' toccarle, e se le contassimo un commit altrui darebbe rosso. Il resto del repository resta controllato.
DI_ALTRI = ("PJ-", "REF-", "_backup-claude-memory/")
ISOLATI = [
    "_infra/metodo/tests/test_manuale_d1.py",
]


def di_altri(nome: str) -> bool:
    """True per un percorso (con / o barra rovescia) nelle cartelle che altre sessioni scrivono."""
    return nome.replace("\\", "/").startswith(DI_ALTRI)


def git(*args: str) -> bytes:
    """Git nel repository dei test, stdout in byte: le impronte sono dati, non testo."""
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, check=True).stdout


def impronte() -> dict[str, str]:
    """sha256 di ogni file seguito da git fuori da `DI_ALTRI` (un file assente vale "assente")."""
    fuori = {}
    for nome in git("ls-files", "-z").decode("utf-8").split("\0"):
        if nome and not di_altri(nome):
            file = ROOT / nome
            fuori[nome] = hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else "assente"
    return fuori


def non_tracciati() -> set[str]:
    """File nuovi del repository, fuori dalle cartelle di cache di Python e pytest."""
    righe = git("status", "--porcelain", "-z", "--untracked-files=all").decode("utf-8")
    return {r[3:].replace("\\", "/") for r in righe.split("\0")
            if r.startswith("?? ") and not di_altri(r[3:]) and not any(c in r[3:].replace("\\", "/") for c in CACHE)}


@pytest.mark.parametrize("file", ISOLATI)
def test_file_isolato_non_scrive_nel_repository(file):
    prima, nuovi_prima = impronte(), non_tracciati()
    esito = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", file],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert esito.returncode == 0, esito.stdout[-4000:]
    dopo = impronte()
    cambiati = sorted(nome for nome in dopo if prima.get(nome) != dopo[nome])
    assert cambiati == [], f"{file} scrive nel repository: {cambiati}"
    assert sorted(non_tracciati() - nuovi_prima) == [], f"{file} crea file nuovi nel repository"
