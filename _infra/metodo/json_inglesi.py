"""I JSON che l'utente legge, in inglese nella copia pubblica (Metodo Yaoki R04, punto R.5, tappa 3a).

Nel banco di lavoro l'originale è italiano (`registro_regole.json`, `manuale/indice.json`); accanto, un file `.en.json` tiene
solo ciò che non si ricava da altro: i campi `come` e `nota` del registro per id, i titoli e i testi dell'indice per testo italiano.
Nella copia esportata l'inglese prende il nome principale e l'italiano diventa `.it.json` (come i documenti, `originali.py`).
Nel registro `titolo` e `dove` non si traducono: si generano dai documenti inglesi della copia (`controlla_regole.find_rules`).
Una voce che manca nel file inglese resta italiana: l'esportazione non si ferma, `controlla_inglese.py` la trova.
"""
import json
from pathlib import Path

import controlla_regole

REGISTRO = "_infra/metodo/registro_regole.json"
INDICE = "_infra/metodo/manuale/indice.json"
TRADOTTI = (REGISTRO, INDICE)


def inglese(rel: str) -> str:
    """Il file con i testi inglesi di un JSON del banco: `x.json` → `x.en.json`."""
    return rel.removesuffix(".json") + ".en.json"


def italiano(rel: str) -> str:
    """Il nome dell'italiano nella copia: `x.json` → `x.it.json`."""
    return rel.removesuffix(".json") + ".it.json"


def _leggi(f: Path) -> dict:
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else {}


def registro_en(it: dict, testi: dict, root: Path) -> dict:
    """Il registro in inglese: `titolo` e `dove` dai documenti inglesi di root, `come` e `nota` dal file inglese per id."""
    regole = controlla_regole.find_rules(root)
    out = []
    for voce in it.get("regole", []):
        nuova = dict(voce)
        nuova.update(regole.get(voce.get("id"), {}))
        for campo in ("come", "nota"):
            if campo in voce:
                nuova[campo] = testi.get(campo, {}).get(voce.get("id"), voce[campo])
        out.append(nuova)
    return {**it, "regole": out}


def indice_en(it, testi: dict):
    """L'indice in inglese: ogni `titolo` e `testo` tradotto con le tabelle `titoli` e `testi`; nota e titolo del manuale a parte."""
    if isinstance(it, list):
        return [indice_en(v, testi) for v in it]
    if not isinstance(it, dict):
        return it
    out = {k: indice_en(v, testi) for k, v in it.items()}
    if isinstance(it.get("titolo"), str):
        out["titolo"] = testi.get("titoli", {}).get(it["titolo"], it["titolo"])
    if isinstance(it.get("testo"), str):
        out["testo"] = testi.get("testi", {}).get(it["testo"], it["testo"])
    return out


def scambia(dest: Path, sorgente: Path) -> None:
    """Nella copia dest: l'italiano di ogni JSON tradotto va in `.it.json`, l'inglese prende il nome principale."""
    for rel in TRADOTTI:
        f = dest / rel
        if not f.is_file():
            continue
        it = _leggi(f)
        testi = _leggi(sorgente / inglese(rel))
        en = registro_en(it, testi, dest) if rel == REGISTRO else indice_en(it, testi)
        if rel == INDICE:
            en.update({k: testi[k] for k in ("_nota", "titolo") if k in testi})
        f.replace(dest / italiano(rel))
        f.write_text(json.dumps(en, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        copia_en = dest / inglese(rel)
        if copia_en.is_file():
            copia_en.unlink()
