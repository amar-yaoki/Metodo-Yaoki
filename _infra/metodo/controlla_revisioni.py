"""Revisioni datate delle regole «revisione» (Metodo Yaoki R04, punto N.19 parte 2).

Le regole che nessuna macchina può controllare (riscontro `revisione` nel registro) le guarda la Regia, a ogni chiusura e in R.1,
e le spunta in `.metodo/revisioni.json`:
    {"revisioni": [{"regola": "ux:2", "data": "2026-10-19", "esito": "ok", "chi": "regia"}]}
Conta l'ultima revisione di ogni regola. Una regola mai guardata, o guardata da più di 30 giorni, è ✗.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_revisioni.py [--radice <cartella>] [--oggi AAAA-MM-GG]    elenco delle regole in ritardo; codice 1 se ce n'è una
"""
import json
import sys
from datetime import date
from pathlib import Path

import testi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
REVISIONI = Path(".metodo") / "revisioni.json"
MAX_DAYS = 30


def load(root: Path) -> list[dict]:
    """The reviews written so far; an empty list when the file is missing."""
    f = Path(root) / REVISIONI
    if not f.is_file():
        return []
    return json.loads(f.read_text(encoding="utf-8")).get("revisioni", [])


def in_ritardo(root: Path, entries: list[dict], today: date | None = None) -> list[dict]:
    """The `revisione` rules of the registry never reviewed or reviewed more than 30 days ago: {regola, ultima, giorni}."""
    today = today or date.today()
    last: dict[str, date] = {}
    for r in load(root):
        d = date.fromisoformat(r["data"])
        if r["regola"] not in last or d > last[r["regola"]]:
            last[r["regola"]] = d
    out = []
    for e in entries:
        if e.get("riscontro") != "revisione":
            continue
        d = last.get(e["id"])
        if d is None:
            out.append({"regola": e["id"], "ultima": None, "giorni": None})
        elif (today - d).days > MAX_DAYS:
            out.append({"regola": e["id"], "ultima": d.isoformat(), "giorni": (today - d).days})
    return out


def main(argv: list[str]) -> int:
    """Print the late rules; exit 1 if there are any."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    root, today = ROOT, date.today()
    if "--radice" in argv:
        root = Path(argv[argv.index("--radice") + 1])
    if "--oggi" in argv:
        today = date.fromisoformat(argv[argv.index("--oggi") + 1])
    sys.path.insert(0, str(HERE))
    import controlla_regole
    late = in_ritardo(root, controlla_regole.load_registry(root), today)
    for r in late:
        if r["ultima"] is None:
            print(testi.messaggio("script.controlla_revisioni.line_never", root, regola=r["regola"]))
        else:
            print(testi.messaggio("script.controlla_revisioni.line_last", root,
                                  regola=r["regola"], ultima=r["ultima"], giorni=r["giorni"]))
    print(testi.messaggio("script.controlla_revisioni.esito", root, n=len(late), massimo=MAX_DAYS))
    return 1 if late else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
