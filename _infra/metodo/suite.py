"""Suite completa del Metodo con rapporto (Metodo Yaoki R04, punto G.34).

Lancia i test su un albero pulito e scrive il rapporto `_docs/suite/SUITE-<commit>.json`
(commit, data, comando, passati, falliti, saltati, nomi dei test falliti, durata). Il rapporto si committa e si cita nella riga
del punto con `suite:_docs/suite/SUITE-<commit>.json`: la guardia delle prove (G.34) controlla che esista,
che sia verde e che sia girato su un commit che contiene quelli della riga.
Albero pulito: nessuna modifica né file nuovo nella cartella dei test, in `.githooks` e in `_infra`
(un file cambiato e non committato renderebbe il rapporto falso rispetto al commit).

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/suite.py                      tutti i test di _infra (circa 13 minuti)
    sh _infra/metodo/lancia.sh _infra/metodo/suite.py --test <cartella>    solo quella cartella
    sh _infra/metodo/lancia.sh _infra/metodo/suite.py --fila               in un processo solo (M.15: di norma `-n auto` se c'è pytest-xdist)
Uscita: 0 rapporto scritto e verde; 3 rapporto scritto e rosso; 1 albero non pulito; 2 errore; 4 un'altra suite occupa il PC.
G.53: la suite intera (non --test) prende il turno unico del PC (una_suite.py) e aspetta al massimo --attesa minuti.
G.43: dopo i test il giro lancia `non_copiare.py --jscpd` (jscpd blocca anche qui: la CI può mancare); una copia nuova
rende il rapporto rosso (`copie` nel rapporto); senza Node «jscpd saltato: manca Node», non blocca.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import testi  # noqa: E402
import una_suite  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
NON_COPIARE = Path(__file__).resolve().with_name("non_copiare.py")
REPORTS = Path("_docs") / "suite"
COUNT = re.compile(r"(\d+) (passed|failed|skipped|error|errors)\b")


def git(root: Path, *a: str) -> str:
    """Git in root, stdout stripped."""
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", check=True).stdout.strip()


def dirty(root: Path, paths: list[str]) -> list[str]:
    """Changed or new files under these paths (empty list = clean)."""
    existing = [p for p in paths if (root / p).exists()]
    return git(root, "status", "--porcelain", "--", *existing).splitlines() if existing else []


def counts(summary: str) -> dict:
    """passati/falliti/saltati from pytest's last line; errors count as failures."""
    found = {k: int(n) for n, k in COUNT.findall(summary)}
    return {"passati": found.get("passed", 0), "falliti": found.get("failed", 0) + found.get("error", 0) + found.get("errors", 0),
            "saltati": found.get("skipped", 0)}


def has_xdist() -> bool:
    """True when pytest-xdist is installed (M.15)."""
    import importlib.util
    return importlib.util.find_spec("xdist") is not None


def copie(root: Path) -> dict:
    """G.43: non_copiare.py --jscpd on the tree («Copia ammessa:» read from the commits of the branch): esito and text."""
    sys.path.insert(0, str(NON_COPIARE.parent))
    import non_copiare
    base = non_copiare._ramo_base(root)
    cmd = [sys.executable, str(NON_COPIARE), "--radice", str(root), "--jscpd", *(["--base", base] if base else [])]
    r = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    testo = (r.stdout + r.stderr).strip()
    esito = "ROSSO" if r.returncode != 0 else "saltato" if testi.messaggio("script.non_copiare.jscpd_skipped", ROOT) in testo else "verde"
    return {"comando": "sh _infra/metodo/lancia.sh _infra/metodo/non_copiare.py --jscpd" + (f" --base {base}" if base else ""), "esito": esito,
            "testo": testo.splitlines()[-20:]}


def main(argv: list[str]) -> int:
    """Command line: see the module docstring."""
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("--radice", default=str(ROOT))
    ap.add_argument("--test", default="_infra")
    ap.add_argument("--fila", action="store_true", help=testi.messaggio("script.suite.fila_help", ROOT))
    ap.add_argument("--attesa", type=float, default=una_suite.ATTESA, help=testi.messaggio("script.suite.wait_help", ROOT))
    a = ap.parse_args(argv)
    root = Path(a.radice)
    try:
        bad = dirty(root, [a.test, ".githooks", "_infra"])
        commit = git(root, "rev-parse", "--short", "HEAD")
    except (OSError, subprocess.CalledProcessError) as exc:
        print(testi.messaggio("script.suite.error", ROOT, error=exc), file=sys.stderr)
        return 2
    if bad:
        print(testi.messaggio("script.suite.dirty", ROOT), file=sys.stderr)
        for line in bad:
            print(f"  {line}", file=sys.stderr)
        return 1
    if a.test != "_infra" or root.resolve() != ROOT:
        return giro(root, a.test, a.fila, commit)
    try:
        with una_suite.turno(f"suite.py {commit}", a.attesa * 60):
            return giro(root, a.test, a.fila, commit)
    except una_suite.Occupato as exc:
        print(testi.messaggio("script.una_suite.busy", ROOT, who=exc), file=sys.stderr)
        return una_suite.OCCUPATO


def giro(root: Path, test: str, fila: bool, commit: str) -> int:
    """Run the tests and the check of the copies, write the report and give the exit code (0 green, 3 red)."""
    parallel = [] if fila or not has_xdist() else ["-n", "auto"]  # M.15: same tests, more processes
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", *parallel, test]
    print(testi.messaggio("script.suite.launching", ROOT, path=test, commit=commit), file=sys.stderr)
    start = time.monotonic()
    run = subprocess.run(cmd, cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    lines = [l for l in run.stdout.splitlines() if l.strip()]
    data = {"commit": commit, "data": datetime.now().isoformat(timespec="seconds"),
            "comando": " ".join(["sh _infra/metodo/lancia.sh -m pytest -q", *parallel, test]), **counts(lines[-1] if lines else ""),
            "test_falliti": [l.split(" ", 1)[1].split(" - ")[0] for l in lines if l.startswith(("FAILED ", "ERROR "))],
            "durata_s": round(time.monotonic() - start, 1)}
    if run.returncode not in (0, 1) and not data["falliti"]:
        data["falliti"] = 1  # pytest could not run the tests: never a green report
    print(testi.messaggio("script.suite.checking_copies", ROOT), file=sys.stderr)
    data["copie"] = copie(root)
    if data["copie"]["esito"] == "ROSSO":
        data["falliti"] += 1
        data["test_falliti"].append(testi.messaggio("script.suite.copies_name", ROOT))
    out = root / REPORTS / f"SUITE-{commit}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if data["copie"]["esito"] != "verde":
        print(testi.messaggio("script.suite.copies_summary", ROOT, esito=testi.messaggio("script.suite.copies_red" if data["copie"]["esito"] == "ROSSO" else "script.suite.copies_skipped", ROOT),
                              testo="\n".join(data["copie"]["testo"])))
    verdict = testi.messaggio("script.suite.green" if data["falliti"] == 0 else "script.suite.red", ROOT)
    print(testi.messaggio("script.suite.result", ROOT, verdict=verdict, passed=data["passati"],
                          failed=data["falliti"], skipped=data["saltati"], duration=data["durata_s"],
                          report=(REPORTS / out.name).as_posix()))
    return 0 if data["falliti"] == 0 else 3


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
