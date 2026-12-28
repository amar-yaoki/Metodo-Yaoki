"""Prova del pilota per G.1 (Metodo Yaoki R04): la guardia al commit in azione, con commit veri.

Crea un repository temporaneo con la stessa guardia (.githooks/commit-msg + guardia.py), con il
blocco già attivo, e prova tre commit su una lista ACCETTAZIONE di esempio. Non tocca la radice del Metodo.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_guardia.py
"""
import json
import shutil
import sys
from pathlib import Path

import prova_comune  # noqa: E402
import testi  # noqa: E402
from prova_comune import BLOCKED, PASS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LIST = """# ACCETTAZIONE PROVA R01

## Fase C

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| C.10 | import CSV | feature | da fare | 11/10 | criterio | |
| C.13 | cestino non cancella le mail | bug | in lavorazione | 12/10 | criterio | |
"""
CASES = [
    ("script.prova_guardia.own_row", "| in lavorazione | 12/10 |", "| provato | 12/10 |",
     "fix: cestino\n\nPunto: C.13", PASS),
    ("script.prova_guardia.other_row", "| C.10 | import CSV | feature | da fare |",
     "| C.10 | import CSV | feature | verificato |", "fix: cestino\n\nPunto: C.13", BLOCKED),
    ("script.prova_guardia.no_author", "| C.10 | import CSV | feature | da fare |",
     "| C.10 | import CSV | feature | in lavorazione |", "docs: aggiorno la lista", BLOCKED),
]


def main() -> int:
    """Run the three commits and print what happened, in plain words."""
    tmp, run = prova_comune.repo_di_prova("guardia", ("commit-msg",),
                                          ("metodo/guardia.py",))
    try:
        (tmp / "_infra" / "metodo" / "guardia.json").write_text(json.dumps({"blocco_dal": "2000-01-01"}), encoding="utf-8")
        lista = tmp / "docs" / "ACCETTAZIONE-PROVA-R01-12_10_2026.md"
        lista.parent.mkdir()
        lista.write_text(LIST, encoding="utf-8")
        run("add", ".")
        run("commit", "-q", "-m", "base\n\nRegia: prova")
        run("config", "core.hooksPath", ".githooks")
        ok = True
        for i, (title, old, new, msg, expected) in enumerate(CASES, 1):
            run("reset", "-q", "--hard")
            lista.write_text(lista.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
            run("add", ".")
            r = run("commit", "-q", "-m", msg)
            got = PASS if r.returncode == 0 else BLOCKED
            ok &= got == expected
            prova_comune.caso(i, title, expected, got)
            if got == BLOCKED:
                prova_comune.perche(((r.stderr or "").strip().splitlines() or [""])[0])  # the guard speaks first; the checks not copied here complain after it
            print()
        print(testi.messaggio("script.prova_guardia.works" if ok else "script.prova_guardia.broken", ROOT))
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
