"""Attribuzione delle consegne di altre IA (Metodo Yaoki R04, punto N.19 parte 2, regola collaborazione-ia:7).

Per ogni nota `_interchange/CONSEGNA-<SIGLA>-<ID>-<modello>.md` la riga del punto <ID> nella lista ACCETTAZIONE del progetto
deve avere nelle prove un tag `ia:<modello>`. La lista si trova dalla sigla: METODO = `_docs/ACCETTAZIONE-METODO-R*.md`;
un altro progetto = `PJ-*<sigla>*/docs/internal/ACCETTAZIONE-*-R*.md` (ultima revisione). Se la lista non si trova (progetto non
presente) la consegna è saltata: non si inventa un esito. Le consegne già archiviate (`_interchange-archive/`) non si guardano.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_attribuzione.py     consegne senza `ia:` nelle prove; codice 1 se ce n'è una
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
sys.path.insert(0, str(HERE))
import gen_piano  # noqa: E402
import lista_radice  # noqa: E402
import testi  # noqa: E402

NOTE = re.compile(r"^CONSEGNA-(?P<sigla>[A-Z][A-Z0-9]*)-(?P<id>[A-Z]{1,3}\.\d+[a-z]?)-(?P<model>.+)\.md$")


def _revision(p: Path) -> int:
    """Revision number of a list file (…-R<n>-…)."""
    return int(re.search(r"-R(\d+)-", p.name).group(1))


def find_list(root: Path, sigla: str) -> Path | None:
    """The list ACCETTAZIONE with the highest revision for a sigla, or None when the project is not here."""
    if sigla == "METODO":
        found = [p for p in [lista_radice.trova(root)] if p]  # R.3: nella copia esportata è la lista del progetto
    else:
        found = [f for d in root.glob("PJ-*") if sigla.lower() in d.name.lower()
                 for f in (d / "docs" / "internal").glob("ACCETTAZIONE-*-R*.md")]
    return max(found, key=lista_radice.revisione) if found else None


def problemi(root: Path = ROOT, saltate: list[str] | None = None) -> list[str]:
    """One line per delivery whose point has no `ia:` tag in its prove (or is not in the list).

    `saltate` (optional) receives one line per delivery that cannot be checked, with the reason (R.3).
    """
    out = []
    for note in sorted((root / "_interchange").glob("CONSEGNA-*.md")):
        m = NOTE.match(note.name)
        lst = find_list(root, m.group("sigla")) if m else None
        if not lst:
            if saltate is not None:
                if not m:
                    saltate.append(testi.messaggio("script.controlla_attribuzione.saltata_bad_name", root, nota=note.name))
                else:
                    saltate.append(testi.messaggio("script.controlla_attribuzione.saltata_missing_list", root,
                                                   nota=note.name, sigla=m.group("sigla")))
            continue
        data = gen_piano.parse(lst.read_text(encoding="utf-8"))
        items = {it["id"]: it for s in data["sections"] for it in s["items"]}
        item = items.get(m.group("id"))
        if item is None:
            out.append(testi.messaggio("script.controlla_attribuzione.point_not_in_list", root,
                                       nota=note.name, id=m.group("id"), lista=lst.name))
        elif not any(t.lower().startswith("ia:") for t in item["prove"] or []):
            out.append(testi.messaggio("script.controlla_attribuzione.missing_ia", root,
                                       nota=note.name, id=m.group("id"), modello=m.group("model"), lista=lst.name))
    return out


def main(argv: list[str]) -> int:
    """Print the deliveries without attribution; exit 1 if there are any."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    saltate: list[str] = []
    bad = problemi(ROOT, saltate)
    for p in bad:
        print(testi.messaggio("script.controlla_attribuzione.problem_line", ROOT, problema=p))
    for p in saltate:  # R.3: un controllo che salta dice perché
        print(testi.messaggio("script.controlla_attribuzione.skipped_line", ROOT, problema=p))
    visti = len(list((ROOT / "_interchange").glob("CONSEGNA-*.md")))
    print(testi.messaggio("script.controlla_attribuzione.esito_problems", ROOT, n=len(bad)) if bad
          else testi.messaggio("script.controlla_attribuzione.esito_ok", ROOT,
                               controllate=visti - len(saltate), saltate=len(saltate)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
