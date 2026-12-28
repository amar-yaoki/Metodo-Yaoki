"""Una sola suite intera alla volta per PC, per tutti i progetti (Metodo Yaoki R04, punto G.53).

Due suite insieme sullo stesso computer si rubano la macchina e danno rossi falsi. Chi lancia una suite intera (e2e, giro
pulito, suite del Metodo) prende il turno: un file bloccato dal sistema operativo nella cartella dell'utente. Se il turno
è occupato si aspetta e si dice chi lo tiene; se chi lo tiene muore, il sistema lo libera da solo.

Uso (da qualsiasi cartella):
    sh _infra/metodo/lancia.sh _infra/metodo/una_suite.py [--nome TESTO] [--attesa MINUTI] -- <comando>
    sh _infra/metodo/lancia.sh _infra/metodo/una_suite.py --chi        dice chi tiene il turno, senza prenderlo
Uscita: quella del comando; 4 se il turno non si è liberato in tempo (il comando non è partito); 2 uso sbagliato.
`suite.py` prende il turno da solo. METODO_SUITE_LOCK cambia il file (test).
"""
import argparse
import os
import shutil
import subprocess
import sys
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

import percorsi
import testi

ROOT = Path(__file__).resolve().parents[2]
OCCUPATO = 4
ATTESA = 90  # minutes: longer than one clean round (about an hour)
DENTRO = "METODO_SUITE_TURNO"  # set for the children of who holds the turn: they never wait for their own parent
BYTE = 4096  # the locked byte is far from the text, so that the others can read who holds the turn


class Occupato(Exception):
    """The turn did not become free within the waiting time."""


def percorso() -> Path:
    """The lock file of this computer, the same for every project and worktree."""
    return Path(os.environ.get("METODO_SUITE_LOCK") or percorsi.lucchetto_suite())


def _blocca(f) -> bool:
    """Take the lock of the operating system without waiting; False when another process holds it."""
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(BYTE)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _libera(f) -> None:
    """Give the lock back."""
    if os.name == "nt":
        import msvcrt
        f.seek(BYTE)
        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    else:
        import fcntl
        fcntl.flock(f, fcntl.LOCK_UN)


def _apri(path: Path):
    """The lock file open for reading and writing, made empty when it is missing."""
    path.touch(exist_ok=True)
    return path.open("r+b", buffering=0)


def chi(path: Path | None = None) -> str | None:
    """Who holds the turn now, or None when it is free."""
    path = path or percorso()
    if not path.exists():
        return None
    with _apri(path) as f:
        if _blocca(f):
            _libera(f)
            return None
        f.seek(0)
        return f.read(BYTE).decode("utf-8", "replace").strip("\0 \n") or "?"


@contextmanager
def turno(nome: str, attesa: float = ATTESA * 60, passo: float = 5.0):
    """Hold the turn while the block runs; waits at most `attesa` seconds, then raises Occupato with who holds it."""
    if os.environ.get(DENTRO):
        yield
        return
    with _apri(percorso()) as f:
        fine, detto = time.monotonic() + attesa, False
        while not _blocca(f):
            tiene = chi() or "?"
            if time.monotonic() >= fine:
                raise Occupato(tiene)
            if not detto:
                print(testi.messaggio("script.una_suite.waiting", ROOT, who=tiene, minutes=round(attesa / 60)), file=sys.stderr, flush=True)
                detto = True
            time.sleep(passo)
        f.seek(0)
        f.truncate()
        f.write(f"{nome} · PID {os.getpid()} · {datetime.now():%d/%m/%Y %H:%M} · {Path.cwd()}".encode()[:BYTE])
        os.environ[DENTRO] = "1"
        try:
            yield
        finally:
            del os.environ[DENTRO]
            f.truncate(0)
            _libera(f)


def main(argv: list[str]) -> int:
    """Command line: see the module docstring."""
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    prima, comando = (argv[:argv.index("--")], argv[argv.index("--") + 1:]) if "--" in argv else (argv, [])
    ap = argparse.ArgumentParser()
    ap.add_argument("--nome")
    ap.add_argument("--attesa", type=float, default=ATTESA)
    ap.add_argument("--chi", action="store_true")
    a = ap.parse_args(prima)
    if a.chi:
        print(chi() or testi.messaggio("script.una_suite.free", ROOT))
        return 0
    if not comando:
        print(testi.messaggio("script.una_suite.usage", ROOT), file=sys.stderr)
        return 2
    try:
        with turno(a.nome or " ".join(comando)[:120], a.attesa * 60):
            return subprocess.run([shutil.which(comando[0]) or comando[0], *comando[1:]]).returncode
    except Occupato as exc:
        print(testi.messaggio("script.una_suite.busy", ROOT, who=exc), file=sys.stderr)
        return OCCUPATO


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
