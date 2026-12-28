"""Controllo di un brief per un meccanico esterno (Metodo Yaoki R04, punto IA.1).

La Regia lo lancia prima di mandare un brief a un'IA diversa da Claude. Il brief nasce dal modello
`_docs/metodo/collaborazione-ia/BRIEF.md`: ogni sezione obbligatoria (titolo «## <nome>») deve esserci
una volta sola, e non essere vuota né contenere «da riempire». In più: «ID e criterio» ha un ID di punto (es. `IA.1`),
«Attribuzione» ha il tag `ia:<modello>`, «Cosa non fare» dice di chiedere conferma prima di cancellare (R.7).

R.5: valgono anche i titoli inglesi del modello (`INGLESE`), per i brief scritti nella copia pubblica.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_brief.py _interchange/BRIEF-<SIGLA>-<ID>-<modello>.md
Uscita: 0 brief in regola · 3 manca una sezione o è vuota (il brief non parte) · 2 file non leggibile.
"""
import re
import sys
from pathlib import Path

import testi

ROOT = Path(__file__).resolve().parents[2]
BLOCK_CODE = 3
REQUIRED = [
    "ID e criterio",
    "Contesto minimo",
    "Pezzi da riusare (obbligatori)",  # G.43: il codice non si copia
    "File ammessi",
    "File vietati",
    "Comandi ammessi",
    "Cosa non fare",
    "Consegna attesa",
    "Prove richieste",
    "Attribuzione",
]
# R.5: the English names of the same sections (the brief template of the public copy).
INGLESE = {
    "ID e criterio": "ID and criterion",
    "Contesto minimo": "Minimal context",
    "Pezzi da riusare (obbligatori)": "Pieces to reuse (mandatory)",
    "File ammessi": "Allowed files",
    "File vietati": "Forbidden files",
    "Comandi ammessi": "Allowed commands",
    "Cosa non fare": "What not to do",
    "Consegna attesa": "Expected delivery",
    "Prove richieste": "Required proofs",
    "Attribuzione": "Attribution",
}
PLACEHOLDERS = ("da riempire", "to fill in")
POINT_ID = re.compile(r"\b[A-Z]{1,3}\.\d+[a-z]?\b")
# R.7: «Cosa non fare» dice di chiedere conferma alla Regia prima di cancellare.
DELETE_CONFIRM = re.compile(r"cancell[^\n]*conferma|conferma[^\n]*cancell"
                            r"|delet[^\n]*(?:confirm|\bask\b)|(?:confirm|\bask\b)[^\n]*delet", re.I)


def sections(text: str) -> dict[str, str]:
    """Body of every «## » section, by title; HTML comments are not content."""
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    parts = re.split(r"^## +(.+?)\s*$", text, flags=re.M)
    return {title: body.strip() for title, body in zip(parts[1::2], parts[2::2])}


def italian_titles(found: dict[str, str], english: dict[str, str]) -> dict[str, str]:
    """R.5: the sections under their Italian name, whichever language the file is written in."""
    back = {en: it for it, en in english.items()}
    return {back.get(title, title): body for title, body in found.items()}


def titles(text: str, english: dict[str, str]) -> list[str]:
    """R.5: every «## » title in order (repeats kept), under its Italian name."""
    back = {en: it for it, en in english.items()}
    return [back.get(t, t) for t in re.findall(r"^## +(.+?)\s*$", re.sub(r"<!--.*?-->", "", text, flags=re.S), flags=re.M)]


def problems(text: str) -> list[str]:
    """What keeps the brief from leaving: missing, empty or unfilled sections (empty list = in order)."""
    found = italian_titles(sections(text), INGLESE)
    seen = titles(text, INGLESE)
    out = [testi.messaggio("script.controlla_brief.repeated_section", ROOT, nome=name)
           for name in REQUIRED if seen.count(name) > 1]
    for name in REQUIRED:
        body = found.get(name)
        if body is None:
            out.append(testi.messaggio("script.controlla_brief.missing_section", ROOT, nome=name))
        elif not body:
            out.append(testi.messaggio("script.controlla_brief.empty_section", ROOT, nome=name))
        elif any(p in body.lower() for p in PLACEHOLDERS):
            out.append(testi.messaggio("script.controlla_brief.unfilled_section", ROOT, nome=name))
    if found.get("ID e criterio") and not POINT_ID.search(found["ID e criterio"]):
        out.append(testi.messaggio("script.controlla_brief.id_without_point", ROOT))
    if found.get("Cosa non fare") and not DELETE_CONFIRM.search(found["Cosa non fare"]):
        out.append(testi.messaggio("script.controlla_brief.no_delete_confirm", ROOT))
    if found.get("Attribuzione") and "ia:" not in found["Attribuzione"]:
        out.append(testi.messaggio("script.controlla_brief.no_ia_tag", ROOT))
    return out


def main(argv: list[str]) -> int:
    """Print ✓/✗ for the brief given as argument; exit 3 if it cannot leave."""
    sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) != 2:
        print(testi.messaggio("script.controlla_brief.usage", ROOT))
        return 2
    path = Path(argv[1])
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        print(testi.messaggio("script.controlla_brief.unreadable", ROOT, percorso=path, errore=exc))
        return 2
    found = problems(text)
    for p in found:
        print(testi.messaggio("script.controlla_brief.problem_line", ROOT, problema=p))
    if found:
        print(testi.messaggio("script.controlla_brief.esito_problems", ROOT, n=len(found)))
        return BLOCK_CODE
    print(testi.messaggio("script.controlla_brief.esito_ok", ROOT, n=len(REQUIRED), tot=len(REQUIRED)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
