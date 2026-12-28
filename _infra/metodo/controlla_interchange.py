"""Controllo di `_interchange/` (Metodo Yaoki R04, punto IA.4): solo brief e consegne aperti, archivio con indice.

In `_interchange/` possono stare solo i file dei lavori con le IA esterne nella forma di oggi
(collaborazione-ia Regole 3 e 4): `BRIEF-<SIGLA>-<ID>-<modello>.md`, `CONSEGNA-<SIGLA>-<ID>-<modello>.md`
e le patch `*.patch` (più `.gitkeep`, che tiene la cartella in Git quando è vuota). Ogni file di `_interchange-archive/` ha la sua riga in `_interchange-archive/INDEX.md`.
Che un brief sia ancora aperto lo sa la Regia, non la macchina: chiuso il punto, lo sposta in archivio.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_interchange.py
Codice di uscita: 0 in regola · 1 file fuori forma in _interchange/ o file d'archivio senza riga di indice.
"""
import re
import sys
from pathlib import Path

import testi

ROOT = Path(__file__).resolve().parents[2]
ALLOWED = re.compile(r"^\.gitkeep$|^(BRIEF|CONSEGNA)-[A-Z0-9]+-[A-Z0-9]+\.[0-9a-z]+-[A-Za-z0-9.\-]+\.md$|^.+\.patch$")


def problems(root: Path = ROOT) -> list[str]:
    """Every file out of form in _interchange/ and every archived file missing from INDEX.md."""
    out = []
    live, archive = root / "_interchange", root / "_interchange-archive"
    for f in sorted(p for p in live.iterdir() if p.is_file()) if live.is_dir() else []:
        if not ALLOWED.match(f.name):
            out.append(testi.messaggio("script.controlla_interchange.bad_file", root, file=f.name))
    index = (archive / "INDEX.md").read_text(encoding="utf-8") if (archive / "INDEX.md").is_file() else ""
    for f in sorted(p for p in archive.iterdir() if p.is_file()) if archive.is_dir() else []:
        if f.name != "INDEX.md" and f"`{f.name}`" not in index:
            out.append(testi.messaggio("script.controlla_interchange.missing_index_line", root, file=f.name))
    return out


def main() -> int:
    """Print the problems, or that the folder is clean."""
    sys.stdout.reconfigure(encoding="utf-8")
    found = problems()
    for p in found:
        print(testi.messaggio("script.controlla_interchange.problem_line", ROOT, problema=p))
    live = ROOT / "_interchange"
    n = len([p for p in live.iterdir() if p.is_file() and p.name != ".gitkeep"]) if live.is_dir() else 0
    if not found:
        print(testi.messaggio("script.controlla_interchange.esito_ok", ROOT, n=n))
    else:
        print(testi.messaggio("script.controlla_interchange.esito_problems", ROOT, k=len(found), n=n))
    return 0 if not found else 1


if __name__ == "__main__":
    sys.exit(main())
