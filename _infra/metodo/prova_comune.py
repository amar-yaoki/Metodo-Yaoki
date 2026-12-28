"""Le parole comuni alle prove del pilota (R.5): `prova_guardia.py`, `prova_prove.py`, `prova_stati.py`.

L'esito di un commit è uno dei tre codici qui sotto (si confrontano questi, mai le parole); la riga stampata viene dal dizionario.
"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import originali
import testi

ROOT = Path(__file__).resolve().parents[2]
PASS, WARNED, BLOCKED = "pass", "warned", "blocked"
WORDS = {PASS: "script.prova_comune.passes", WARNED: "script.prova_comune.passes_with_warning", BLOCKED: "script.prova_comune.blocked"}
# What a hook needs next to the guards to run them: the launcher (N.17) and the dictionary (R.5).
RUNTIME = ("metodo/lancia.sh", "metodo/frasi.sh", "metodo/testi.py", "metodo/originali.py", "metodo/stile/testi.json")


def lingua_dei_test() -> None:
    """In the public copy the tests compare the Italian messages, as in the workbench. For the `conftest.py` of the two folders of
    tests (R.3): before the modules are read, because some choose the language there. A test that launches another copy removes it."""
    if originali.scambiata(ROOT):
        os.environ[originali.AMBIENTE] = "it"


def stessa_lingua(tmp: Path) -> None:
    """The temporary folder speaks the language of this root: the scripts read the same signs there (`originali.lingua_scelta`, R.5)."""
    if originali.scambiata(ROOT):
        (tmp / originali.SEGNO).write_text("", encoding="utf-8")
        (tmp / ".metodo").mkdir(exist_ok=True)
        (tmp / ".metodo" / "impostazioni.json").write_text(json.dumps({"lingua": originali.lingua_scelta(ROOT)}), encoding="utf-8")


def repo_di_prova(name: str, hooks: tuple, scripts: tuple) -> tuple:
    """A temporary git repository with these hooks and guards, and `run(*git arguments)` inside it (the caller deletes the folder)."""
    tmp = Path(tempfile.mkdtemp(prefix=f"prova-{name}-"))
    run = lambda *a: subprocess.run(["git", "-C", str(tmp), *a], capture_output=True, text=True, encoding="utf-8", errors="replace")
    run("init", "-q")
    run("config", "user.name", "prova")
    run("config", "user.email", "prova@prova")
    for f in [f".githooks/{h}" for h in hooks] + [f"_infra/{f}" for f in (*scripts, *RUNTIME)]:
        (tmp / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, tmp / f)
    stessa_lingua(tmp)
    return tmp, run


def caso(i: int, title: str, expected: str, got: str) -> None:
    """The two lines of a case: what it does, and the expected and real outcome."""
    print(f"{i}. {testi.messaggio(title, ROOT)}")
    verdict = testi.messaggio("script.prova_comune.right" if got == expected else "script.prova_comune.wrong", ROOT)
    print(testi.messaggio("script.prova_comune.outcome", ROOT, expected=testi.messaggio(WORDS[expected], ROOT),
                          got=testi.messaggio(WORDS[got], ROOT), verdict=verdict))


def perche(text: str) -> None:
    """The message of the guard under a case."""
    print(testi.messaggio("script.prova_comune.message", ROOT, text=text))
