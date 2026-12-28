"""Checklist del pilota (Metodo Yaoki R04, punto N.19 parte 2): le regole che solo il pilota può confermare.

Ogni progetto (e il Metodo) ha `.metodo/checklist.json`:
    {"voci": [{"regola": "sicurezza:1", "data": "2026-10-19", "firma": "<pilota>:19/10", "scadenza": "2027-10-19"}]}
  regola     ID della regola nel registro (`registro_regole.json`, riscontro `pilota`)
  data       giorno in cui il pilota l'ha guardata (AAAA-MM-GG)
  firma      «<pilota>:gg/mm», scritta dal pilota; vuota o malformata = non firmata
  scadenza   facoltativa (AAAA-MM-GG): dopo quel giorno la voce è scaduta
Una voce non firmata o scaduta è ✗. Il Piano (`gen_piano.py`) mostra le voci ✗.
Un file assente = nessuna voce (il Piano non dice niente); `--registro` dice anche quali regole `pilota` del registro non hanno voce.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_checklist.py [<cartella del repository>] [--registro]    ✓/✗ per voce; codice 1 se ce n'è una ✗
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

import testi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CHECKLIST = Path(".metodo") / "checklist.json"
SIGNATURE = re.compile(r"^[a-z][\w-]*:\d{1,2}/\d{1,2}$", re.IGNORECASE)


def load(repo: Path) -> list[dict]:
    """The entries of the repository checklist; an empty list when the file is missing."""
    f = Path(repo) / CHECKLIST
    if not f.is_file():
        return []
    return json.loads(f.read_text(encoding="utf-8")).get("voci", [])


def _problem(voce: dict, today: date) -> str:
    """Why an entry is ✗ (empty string = ✓)."""
    if not SIGNATURE.match(str(voce.get("firma", "")).strip()):
        return testi.messaggio("script.controlla_checklist.unsigned", ROOT)
    scadenza = voce.get("scadenza")
    if scadenza and today > date.fromisoformat(scadenza):
        return testi.messaggio("script.controlla_checklist.expired", ROOT,
                               data=f"{date.fromisoformat(scadenza):%d/%m/%Y}")
    return ""


def check(repo: Path, today: date | None = None) -> list[dict]:
    """One result per entry: {regola, ok, motivo}."""
    today = today or date.today()
    out = []
    for v in load(repo):
        motivo = _problem(v, today)
        out.append({"regola": v.get("regola", "?"), "ok": not motivo, "motivo": motivo})
    return out


def mancanti(repo: Path, entries: list[dict]) -> list[str]:
    """Rules of the registry with riscontro `pilota` that have no entry in the checklist."""
    have = {v.get("regola") for v in load(repo)}
    return [e["id"] for e in entries if e.get("riscontro") == "pilota" and e["id"] not in have]


def avvisi(repo: Path, today: date | None = None) -> list[str]:
    """One line per ✗ entry, for the Piano."""
    return [testi.messaggio("script.controlla_checklist.warning", repo, rule=r["regola"], motivo=r["motivo"])
            for r in check(repo, today) if not r["ok"]]


def main(argv: list[str]) -> int:
    """Print ✓/✗ per entry for a repository folder (default: the Metodo root); exit 1 if any is ✗."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in argv if not a.startswith("--")]
    repo = Path(args[0]) if args else ROOT
    results = check(repo)
    for r in results:
        coda = f" — {r['motivo']}" if r["motivo"] else ""
        print(testi.messaggio("script.controlla_checklist.entry_line", repo,
                              segno="✓" if r["ok"] else "✗", rule=r["regola"], coda=coda))
    bad = sum(not r["ok"] for r in results)
    missing: list[str] = []
    if "--registro" in argv:
        import controlla_regole
        missing = mancanti(repo, controlla_regole.load_registry())
        for rid in missing:
            print(testi.messaggio("script.controlla_checklist.missing_entry", repo, id=rid))
    print(testi.messaggio("script.controlla_checklist.esito", repo,
                          n=len(results), bad=bad, m=len(missing)))
    return 1 if bad or missing else 0


if __name__ == "__main__":
    sys.path.insert(0, str(HERE))
    sys.exit(main(sys.argv[1:]))
