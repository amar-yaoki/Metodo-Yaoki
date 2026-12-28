"""Vista corta della lista (Metodo Yaoki R04, punto N.22): la lista ACCETTAZIONE senza le righe `verificato`.

La lista resta una sola e resta la fonte dello stato: questa è solo una vista generata, per leggere meno.
N.29: anche le righe «passato al progetto» sono chiuse e non si mostrano.
Restano intestazione, Obiettivo 8+, Rotta, urgenze e ogni riga non verificata (da fare, in lavorazione, provato,
da approvare, rinviato…), con la sua intestazione di tabella. Sotto ogni tabella una riga dice quanti punti
verificati non sono mostrati e quali: la loro storia si legge nella lista, solo se serve.
Le tabelle senza colonna «Stato» (Obiettivo 8+) restano intere.
N.31: nelle righe «provato» la nota diventa «nota nella lista» (criterio, stato e prove restano): aspettano solo il pilota.
M.14: nelle altre righe aperte una nota più lunga di `NOTE_MAX` caratteri si taglia lì e dice che è intera nella lista.
La Regia la legge all'avvio al posto della lista intera (modulo regia, Regola 6); `misura_contesto.py` la conta così.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/vista_corta.py [lista]       senza argomento: la lista del Metodo (misura_contesto.json)
Uscita: 0 vista stampata; 2 lista non trovata.
"""
import json
import sys
from pathlib import Path

import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
CONFIG = Path(__file__).resolve().with_name("misura_contesto.json")


def _cells(line: str) -> list[str]:
    """The cells of a markdown table row."""
    return [c.strip() for c in line.strip().strip("|").split("|")]


HIDDEN = {"verificato": ("script.vista_corta.verified_one", "script.vista_corta.verified_many"),
          "passato al progetto": ("script.vista_corta.handed_over_one",
                                  "script.vista_corta.handed_over_many")}  # N.29
# N.31: a «provato» point only waits for the pilot; the Regia needs criterion, state and proofs, the note stays in the list
NOTE_SHORT = {"provato"}
NOTE_HIDDEN = testi.messaggio("script.vista_corta.note_hidden", ROOT)
# M.14: the note of an open row is cut at a fixed length; criterion, state and proofs are never cut
NOTE_MAX = 300
NOTE_CUT = testi.messaggio("script.vista_corta.note_cut", ROOT)


def _cut(note: str) -> str:
    """The note cut at NOTE_MAX characters, at the last space, with the pointer to the whole note."""
    if len(note) <= NOTE_MAX:
        return note
    head = note[:NOTE_MAX]
    return (head.rsplit(" ", 1)[0] if " " in head else head) + NOTE_CUT


def _hidden_line(state: str, ids: list[str]) -> str:
    """The note under a table for the closed points of one state left out."""
    one, many = HIDDEN[state]
    return f"_{len(ids)} {testi.messaggio(one if len(ids) == 1 else many, ROOT)}: {', '.join(ids)}_"


def vista(md: str) -> str:
    """The list without the rows whose state is `verificato`; one note per table with the hidden points."""
    out, hidden, state_col, note_col = [], {}, None, None

    def close_table() -> None:
        if hidden:
            out.append("")
            out.extend(_hidden_line(st, ids) for st, ids in hidden.items())
            hidden.clear()

    for line in md.replace("\r\n", "\n").split("\n"):
        is_row = line.lstrip().startswith("|")
        if not is_row and state_col is not None:
            close_table()
            state_col = None
        if is_row:
            cells = _cells(line)
            if state_col is None and "Stato" in cells:
                state_col = cells.index("Stato")
                note_col = cells.index("Note") if "Note" in cells else None
            elif state_col is not None and len(cells) > state_col and cells[state_col] in HIDDEN:
                hidden.setdefault(cells[state_col], []).append(cells[0])
                continue
            elif state_col is not None and note_col is not None and len(cells) > note_col and cells[state_col] in NOTE_SHORT:
                cells[note_col] = NOTE_HIDDEN  # N.31
                line = "| " + " | ".join(cells) + " |"
            elif state_col is not None and note_col is not None and len(cells) > note_col and len(cells[note_col]) > NOTE_MAX:
                cells[note_col] = _cut(cells[note_col])  # M.14
                line = "| " + " | ".join(cells) + " |"
        out.append(line)
    close_table()
    return "\n".join(out)


def default_list() -> Path:
    """The Metodo list named in misura_contesto.json."""
    return ROOT / json.loads(CONFIG.read_text(encoding="utf-8"))["lista"]


def main(argv: list[str]) -> int:
    """Command line: see the module docstring."""
    sys.stdout.reconfigure(encoding="utf-8")
    f = Path(argv[0]) if argv else default_list()
    if not f.is_file():
        print(testi.messaggio("script.vista_corta.list_not_found", ROOT, path=f), file=sys.stderr)
        return 2
    print(vista(f.read_text(encoding="utf-8")))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
