"""La lista ACCETTAZIONE della radice (Metodo Yaoki R04, punto R.4): un solo risolutore per `/myaoki` e per il Piano dei Piani.

Nel banco di lavoro è la lista del Metodo (`_docs/ACCETTAZIONE-METODO-R<nn>-*.md`, la revisione più alta); nella copia
esportata, che non ha quella lista, è la lista vuota del progetto (`_docs/ACCETTAZIONE-PROGETTO-R<nn>.md`).
"""
import re
from pathlib import Path

PREFISSI = ("ACCETTAZIONE-METODO-R", "ACCETTAZIONE-PROGETTO-R")
REVISIONE = re.compile(r"-R(\d+)(?:-|\.md$)")


def revisione(path: Path) -> int:
    """Numero di revisione R<nn> nel nome di una lista, -1 se manca."""
    m = REVISIONE.search(path.name)
    return int(m.group(1)) if m else -1


def e_copia(root: Path) -> bool:
    """True nella copia esportata: la lista del Metodo non c'è (c'è solo quella vuota del progetto)."""
    return not list((root / "_docs").glob(PREFISSI[0] + "*.md"))


def trova(root: Path) -> Path | None:
    """La lista della radice: prima quella del Metodo, poi quella del progetto; None se non c'è nessuna."""
    for prefisso in PREFISSI:
        liste = [p for p in (root / "_docs").glob(prefisso + "*.md") if revisione(p) >= 0]
        if liste:
            return max(liste, key=revisione)
    return None
