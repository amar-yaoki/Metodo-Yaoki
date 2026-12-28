"""Il solo posto che dice quale file è di quale lingua (Metodo Yaoki R04, punto R.5).

Nel banco di lavoro il nome principale (`AGENTS.md`, `SKILL.md`, `LICENSE`…) è l'italiano, che è l'originale, e l'inglese gli
sta accanto (`*.en.md`). Nella copia pubblica (`esporta_metodo.py`) è il contrario: l'inglese ha il nome principale e
l'italiano è `*.it.md`. La copia si riconosce da `AGENTS.it.md` nella radice. Il README ha il suo risolutore
(`esporta_metodo.readme`, N.56).

Gli script chiedono un documento con il suo nome principale: `percorso(root, "AGENTS.md", "en")`.
"""
import json
import os
from pathlib import Path

_QUI = Path(__file__).resolve().parent
IN_PROGETTO = _QUI.name == ".metodo"  # R.1: la copia che `myaoki.py --allinea` mette in un progetto
ROOT = _QUI.parent if IN_PROGETTO else _QUI.parents[1]
SEGNO = "AGENTS.it.md"  # c'è solo nella copia pubblica
AMBIENTE = "METODO_LINGUA"  # nella copia, e solo per lei, vince sulle impostazioni: la usano i test, che confrontano i messaggi in italiano
_COMANDI = "_infra/metodo/comandi/"  # a pezzi: il controllo dei riferimenti non lo prende per un file citato

# Documenti la cui versione inglese non si chiama `<nome>.en.md` accanto al principale: principale → (inglese nel banco,
# italiano nella copia). Il comando tiene le altre lingue fuori da `.claude/commands/`, dove sarebbero comandi in più.
ECCEZIONI = {
    "LICENSE": ("LICENSE.en.md", "LICENSE.it.md"),
    ".claude/commands/myaoki.md": (_COMANDI + "myaoki.en.md", _COMANDI + "myaoki.it.md"),
}


def scambiata(root: Path = ROOT) -> bool:
    """True nella copia pubblica, dove l'inglese ha il nome principale."""
    return (root / SEGNO).is_file()


def gemello(rel: str, lingua: str) -> str:
    """Il nome del file che non è il principale: `lingua` dice quale lingua contiene."""
    if rel in ECCEZIONI:
        return ECCEZIONI[rel][0 if lingua == "en" else 1]
    return rel.removesuffix(".md") + f".{lingua}.md"


def nome(rel: str, lingua: str, root: Path = ROOT) -> str:
    """Il percorso relativo (con `/`) del documento `rel` (nome principale) nella lingua."""
    if not (rel.endswith(".md") or rel in ECCEZIONI):
        return rel  # solo i documenti hanno due lingue (script, hook e JSON no)
    principale = "en" if scambiata(root) else "it"
    return rel if lingua == principale else gemello(rel, lingua)


def percorso(root: Path, rel: str, lingua: str) -> Path:
    """Il file del documento `rel` (nome principale) nella lingua."""
    return root / nome(rel, lingua, root)


def principale_di(inglese: str) -> str:
    """Il nome principale di un file inglese del banco di lavoro (`X.en.md` → `X.md`, `LICENSE.en.md` → `LICENSE`)."""
    for rel, (en, _) in ECCEZIONI.items():
        if en == inglese:
            return rel
    return inglese.removesuffix(".en.md") + ".md"


def lingua_scelta(root: Path = ROOT) -> str:
    """La lingua in cui i generatori scrivono senza che gliene chiedano una: nel banco di lavoro l'italiano (l'originale);
    nella copia pubblica quella di `METODO_LINGUA`, poi di `.metodo/impostazioni.json`, altrimenti l'inglese; in un progetto
    (R.1) quella delle sue impostazioni, altrimenti l'inglese."""
    if not (IN_PROGETTO or scambiata(root)):
        return "it"
    if not IN_PROGETTO and root.resolve() == ROOT and os.environ.get(AMBIENTE) in ("it", "en"):
        return os.environ[AMBIENTE]
    try:
        scelta = json.loads((root / ".metodo" / "impostazioni.json").read_text(encoding="utf-8")).get("lingua")
    except (OSError, ValueError, AttributeError):
        return "en"
    return scelta if scelta in ("it", "en") else "en"
