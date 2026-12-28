"""Controllo della mappa del nucleo (Metodo Yaoki R04, punto N.1): nessuna informazione persa.

Il vecchio CLAUDE.md globale (R03, 178 righe) diventa il nucleo AGENTS.md. Ogni sua riga non vuota
deve essere assegnata, in _infra/metodo/mappa_nucleo.json, a un'unità che dice in quale file vivo
si trova oggi quell'informazione e con quale frase (espressione regolare) la si riconosce lì.
Il controllo fallisce se una riga non è assegnata o se una frase manca dal suo file.
Serve anche dopo: chi sposta o archivia un file del metodo (X.1, X.2, N.3) deve tenere verde la mappa.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_mappa.py
"""
import json
import re
import sys
from pathlib import Path

import originali
import testi

ROOT = Path(__file__).resolve().parents[2]
MAP = ROOT / "_infra" / "metodo" / "mappa_nucleo.json"
PATH_RX = re.compile(r"`(_docs/[^`*]+?|_infra/[^`*]+?|_backup-claude-memory/[^`*]*?|_interchange[^`*]*?)`")


def check(map_file: Path, root: Path) -> list[str]:
    """Problems of the map: original lines not assigned, phrases missing from their file."""
    data = json.loads(map_file.read_text(encoding="utf-8"))
    original = (root / data["originale"]).read_text(encoding="utf-8").splitlines()
    covered = set()
    problems = []
    for u in data["unita"]:
        a, b = u["righe"]
        covered |= set(range(a, b + 1))
        dest = root / u["dove"]
        text = dest.read_text(encoding="utf-8") if dest.exists() else ""
        if not re.search(u["frase"], text):
            problems.append(testi.messaggio("script.controlla_mappa.missing_phrase", root, nome=u["nome"], dove=u["dove"]))
    for n, line in enumerate(original, 1):
        if line.strip() and not re.fullmatch(r"-{3,}", line.strip()) and n not in covered:  # --- = separator, no information
            problems.append(testi.messaggio("script.controlla_mappa.unassigned_line", root,
                                            n=n, testo=line.strip()[:60]))
    return problems


def missing_paths(agents: Path, root: Path) -> list[str]:
    """Paths quoted in the nucleus (`_docs/…`, `_infra/…`) that do not exist."""
    out = []
    for p in PATH_RX.findall(agents.read_text(encoding="utf-8")):
        if not (root / p.rstrip("/")).exists():
            out.append(p)
    return out


def main() -> int:
    """Print one line per unit (✓/✗) and the unassigned lines; exit 1 on any problem."""
    sys.stdout.reconfigure(encoding="utf-8")
    data = json.loads(MAP.read_text(encoding="utf-8"))
    if originali.scambiata(ROOT) and not (ROOT / data["originale"]).is_file():
        # R.5: the archive stays in the workbench: in the public copy there is nothing to compare. In the workbench a missing original is an error.
        print(testi.messaggio("script.controlla_mappa.no_original", ROOT, path=data["originale"]))
        return 0
    problems = check(MAP, ROOT)
    unit_problems = {u["nome"]: testi.messaggio("script.controlla_mappa.missing_phrase", ROOT,
                                                nome=u["nome"], dove=u["dove"]) for u in data["unita"]}
    bad_units = {nome for nome, testo in unit_problems.items() if testo in problems}
    for u in data["unita"]:
        mark = "✗" if u["nome"] in bad_units else "✓"
        print(testi.messaggio("script.controlla_mappa.unit_line", ROOT, mark=mark,
                              prima=u["righe"][0], ultima=u["righe"][1], nome=u["nome"], dove=u["dove"]))
    for p in problems:
        if p not in unit_problems.values():
            print(testi.messaggio("script.controlla_mappa.problem_line", ROOT, problema=p))
    for p in missing_paths(ROOT / "AGENTS.md", ROOT) if (ROOT / "AGENTS.md").exists() else []:
        problems.append(p)
        print(testi.messaggio("script.controlla_mappa.missing_path", ROOT, percorso=p))
    print(testi.messaggio("script.controlla_mappa.summary", ROOT, n=len(data["unita"]), p=len(problems)))
    if not problems:
        print(testi.messaggio("script.controlla_mappa.esito_ok", ROOT))
    else:
        print(testi.messaggio("script.controlla_mappa.esito_bad", ROOT))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
