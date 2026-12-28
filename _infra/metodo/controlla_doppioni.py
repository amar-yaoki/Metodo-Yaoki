"""Controllo X.1 (Metodo Yaoki R04): ogni regola scritta sta in un posto solo.

Legge _infra/metodo/doppioni.json (regola → frase → file di casa) e cerca le frasi nei file del metodo
(nucleo, moduli, prompt per le IA esterne). Una regola è in ordine se compare in una sola riga del suo
file di casa e in nessun altro file. I messaggi degli hook, i «nega» dei permessi e i documenti storici
(_interchange, archivio, STORIA.md) restano fuori: non sono testo di regole da leggere.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_doppioni.py
"""
import json
import re
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import originali  # noqa: E402
import testi  # noqa: E402

ROOT = originali.ROOT
RULES = Path(__file__).resolve().parent / "doppioni.json"
# R.5: the name of each rule of doppioni.json as it is shown, one dictionary entry per rule.
NAMES = {
    "only_pilot_verifies": "script.controlla_doppioni.only_pilot_verifies",
    "no_verify": "script.controlla_doppioni.no_verify",
    "work_session": "script.controlla_doppioni.work_session",
    "open_sessions": "script.controlla_doppioni.open_sessions",
    "note_for_direction": "script.controlla_doppioni.note_for_direction",
    "own_files": "script.controlla_doppioni.own_files",
    "copy_allowed": "script.controlla_doppioni.copy_allowed",
    "no_add_all": "script.controlla_doppioni.no_add_all",
}


def scan(root: Path, config: dict) -> list[dict]:
    """For each rule, the lines matching it per file and the problems found (empty = in order)."""
    files = sorted({p for pattern in config["file"] for p in root.glob(pattern) if p.is_file()})
    nomi = [p.relative_to(root).as_posix() for p in files]
    # R.5: le frasi sono italiane: si cercano nel testo italiano, che nella copia pubblica è `.it.md` (il nome resta quello principale)
    texts = {rel: originali.percorso(root, rel, "it").read_text(encoding="utf-8").splitlines() for rel in nomi}
    results = []
    for rule in config["regole"]:
        rx = re.compile(rule["frase"])
        hits = {name: [i + 1 for i, line in enumerate(lines) if rx.search(line)] for name, lines in texts.items()}
        hits = {name: rows for name, rows in hits.items() if rows}
        home = rule["casa"]
        problems = [testi.messaggio("script.controlla_doppioni.copy_outside_home", root,
                                    file=name, rows=",".join(map(str, rows)))
                    for name, rows in hits.items() if name != home]
        if home is not None:
            n = len(hits.get(home, []))
            if n == 0:
                problems.append(testi.messaggio("script.controlla_doppioni.missing_from_home", root, home=home))
            elif n > 1:
                problems.append(testi.messaggio("script.controlla_doppioni.repeated_in_home", root,
                                                n=n, home=home, rows=",".join(map(str, hits[home]))))
        results.append({"regola": rule["regola"],
                        "casa": home or testi.messaggio("script.controlla_doppioni.nowhere", root),
                        "problemi": problems})
    return results


def shown(rule: str, root: Path = ROOT) -> str:
    """R.5: the name of a rule in the language of the root (a rule without an entry stays as it is)."""
    return testi.messaggio(NAMES[rule], root) if rule in NAMES else rule


def main() -> int:
    """Check the real repository and print one line per rule."""
    sys.stdout.reconfigure(encoding="utf-8")
    results = scan(ROOT, json.loads(RULES.read_text(encoding="utf-8")))
    for r in results:
        print(testi.messaggio("script.controlla_doppioni.rule_line", ROOT,
                              segno="✓" if not r["problemi"] else "✗", rule=shown(r["regola"]), home=r["casa"]))
        for p in r["problemi"]:
            print(testi.messaggio("script.controlla_doppioni.problem_line", ROOT, problema=p))
    bad = sum(bool(r["problemi"]) for r in results)
    print(testi.messaggio("script.controlla_doppioni.esito", ROOT, ok=len(results) - bad, tot=len(results)))
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
