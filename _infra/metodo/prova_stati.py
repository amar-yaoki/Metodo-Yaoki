"""Prova del pilota per G.7 (Metodo Yaoki R04): la guardia degli stati in azione, con commit veri.

Crea un repository temporaneo con lo stesso pre-commit del repo documentale e le stesse regole
(.githooks/stati-patterns.txt, stati-eccezioni.txt) e prova quattro commit su un CLAUDE.md di
progetto. Non tocca la radice del Metodo.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_stati.py
"""
import json
import shutil
import sys
from pathlib import Path

import prova_comune  # noqa: E402
import testi  # noqa: E402
from prova_comune import BLOCKED, PASS, WARNED  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
WARN, BLOCK = {"blocco_dal": "2999-01-01"}, {"blocco_dal": "2000-01-01"}
# (title, line added to PJ-prova/CLAUDE.md, guard mode, expected)
CASES = [
    ("script.prova_stati.still_warning", "Stato: 447 test verdi", WARN, WARNED),
    ("script.prova_stati.block_on", "Stato: 447 test verdi", BLOCK, BLOCKED),
    ("script.prova_stati.plain_line", "Lo stato dei lavori è solo nella lista ACCETTAZIONE.", BLOCK, PASS),
    ("script.prova_stati.exception_line", 'Nessuna AI scrive "completato/risolto/100%".', BLOCK, PASS),
]


def main() -> int:
    """Run the four commits and print what happened, in plain words."""
    sys.stdout.reconfigure(encoding="utf-8")
    tmp, run = prova_comune.repo_di_prova("stati", ("pre-commit", "secret-patterns.txt", "stati-patterns.txt", "stati-eccezioni.txt"),
                                          ("metodo/guardia_stati.py", "metodo/guardia_prove.py", "metodo/guardia.py", "piano/gen_piano.py"))
    try:
        claude = tmp / "PJ-prova" / "CLAUDE.md"
        claude.parent.mkdir()
        base = "# Progetto di prova\n"
        claude.write_text(base, encoding="utf-8")
        run("add", ".")
        run("commit", "-q", "-m", "base")
        run("config", "core.hooksPath", ".githooks")
        ok = True
        for i, (title, line, conf, expected) in enumerate(CASES, 1):
            (tmp / "_infra" / "metodo" / "guardia.json").write_text(json.dumps(conf), encoding="utf-8")
            claude.write_text(base + line + "\n", encoding="utf-8")
            run("add", "PJ-prova/CLAUDE.md")
            r = run("commit", "-q", "-m", f"prova {i}")
            warned = "(G.7, " in (r.stderr or "")  # the warning, in any language: it is the only line with the day of the block
            got = BLOCKED if r.returncode else (WARNED if warned else PASS)
            ok &= got == expected
            prova_comune.caso(i, title, expected, got)
            if got != PASS:
                why = [l for l in (r.stderr or "").splitlines() if "G.7" in l]
                prova_comune.perche(why[0][:160] + "…" if why else "")
            if r.returncode == 0:
                run("reset", "-q", "--soft", "HEAD~1")  # back to the base file for the next case
            print()
        print(testi.messaggio("script.prova_stati.works" if ok else "script.prova_stati.broken", ROOT))
        return 0 if ok else 1
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
