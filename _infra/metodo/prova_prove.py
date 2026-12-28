"""Prova del pilota per P.10 (Metodo Yaoki R04): la guardia delle prove in azione, con commit veri.

Crea un repository temporaneo con lo stesso pre-commit del repo documentale (segreti + guardia
delle prove) e prova quattro commit su una lista ACCETTAZIONE di esempio. Non tocca la radice del Metodo.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_prove.py
"""
import shutil
import sys
from pathlib import Path

import prova_comune  # noqa: E402
import testi  # noqa: E402
from prova_comune import BLOCKED, PASS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HEAD = """# ACCETTAZIONE PROVA R01

## Fase C

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| C.9 | vecchio punto con una prova falsa già scritta | processo | provato | 01/10 | criterio · commit:docs@0000000 | |
"""
BASE_ROW = "| C.10 | import CSV | processo | da fare | 12/10 | criterio | |"
# (title, new C.10 row — {h} = a real commit of the repo, expected)
CASES = [
    ("script.prova_prove.invented_commit", "| C.10 | import CSV | processo | provato | 12/10 | criterio · commit:docs@1234567 | |",
     BLOCKED),
    ("script.prova_prove.missing_test", "| C.10 | import CSV | processo | provato | 12/10 | criterio · test:tests/test_inventato.py | |",
     BLOCKED),
    ("script.prova_prove.true_proofs",
     "| C.10 | import CSV | processo | provato | 12/10 | criterio · test:tests/test_import.py · commit:docs@{h} | |", PASS),
    ("script.prova_prove.untouched_row",
     "| C.10 | import CSV | processo | in lavorazione | 12/10 | criterio | |", PASS),
]


def main() -> int:
    """Run the four commits and print what happened, in plain words."""
    sys.stdout.reconfigure(encoding="utf-8")
    tmp, run = prova_comune.repo_di_prova("prove", ("pre-commit", "secret-patterns.txt"),
                                          ("metodo/guardia_prove.py", "metodo/guardia.py", "piano/gen_piano.py"))
    try:
        (tmp / "tests").mkdir()
        (tmp / "tests" / "test_import.py").write_text("def test_import():\n    pass\n", encoding="utf-8")
        lista = tmp / "docs" / "ACCETTAZIONE-PROVA-R01-12_10_2026.md"
        lista.parent.mkdir()
        lista.write_text(HEAD + BASE_ROW + "\n", encoding="utf-8")
        run("add", ".")
        run("commit", "-q", "-m", "base")
        h = run("rev-parse", "--short", "HEAD").stdout.strip()
        run("config", "core.hooksPath", ".githooks")
        ok = True
        for i, (title, new, expected) in enumerate(CASES, 1):
            lista.write_text(HEAD + new.format(h=h) + "\n", encoding="utf-8")
            run("add", ".")
            r = run("commit", "-q", "-m", f"prova {i}")
            got = PASS if r.returncode == 0 else BLOCKED
            ok &= got == expected
            prova_comune.caso(i, title, expected, got)
            if got == BLOCKED:
                why = [l for l in (r.stderr or "").splitlines() if l.startswith(("PROVA FALSA", "FALSE PROOF"))]
                prova_comune.perche(why[0] if why else (r.stderr or "").strip()[-200:])
            if r.returncode == 0:
                run("reset", "-q", "--soft", "HEAD~1")  # back to the base list for the next case
            print()
        print(testi.messaggio("script.prova_prove.works" if ok else "script.prova_prove.broken", ROOT))
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
