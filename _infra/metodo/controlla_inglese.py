"""La copia pubblica è in inglese (Metodo Yaoki R04, punto R.5): rosso se trova italiano dove non deve.

Si lancia nella copia esportata da `esporta_metodo.py` (nel banco di lavoro l'originale è italiano: lì dice che salta).
Guarda ciò che l'utente legge: i documenti `.md` (non quelli `.it.md`, che sono la seconda lingua), `LICENSE`, i comandi e le skill,
il registro delle regole, l'indice del manuale e il testo inglese del dizionario `stile/testi.json` (tappa 3a),
i messaggi degli script di `_infra/` (tappa 3b: `print`, `SystemExit`, `sys.exit`, eccezioni sollevate, aiuto di `argparse`;
gruppo 3: anche i testi restituiti con `return`, i valori dei dizionari e il docstring stampato con `__doc__`)
e i testi mostrati dai file di shell (`echo`, `printf`), hook compresi.
Dopo la seconda lettura guarda anche i blocchi recintati dei documenti (alberi, modelli, esempi), i nomi dei passi e gli `echo` dei
workflow di `.github/` e il testo visibile dei modelli HTML: lì le righe sono corte, e l'italiano si riconosce anche dalle parole che
nella copia stanno solo nei testi italiani (`parole_italiane`).
Una riga è italiana quando ha almeno 2 parole italiane e più di quelle inglesi (`controlla_traduzione.righe_italiane`).
Commenti e test del codice restano italiani fino alla v2.0 (decisione del pilota, 16/12): non si guardano.

`ATTESA` è l'elenco dei file non ancora tradotti, con la tappa di R.5 che li traduce: si stampano come «in attesa» e non fanno
rosso; l'elenco si accorcia a ogni tappa e a fine R.5 è vuoto.

Uso (dalla radice della copia):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_inglese.py [cartella]
Uscita 0 se non c'è italiano fuori dall'attesa, 1 altrimenti.
"""
import ast
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import controlla_traduzione  # noqa: E402
import lista_radice  # noqa: E402
import testi  # noqa: E402

# R.5: tappe 1 (documenti), 2 (nomi) e 3a (JSON) fatte. Tappa 3b: gli script con messaggi italiani nella copia del 21/12;
# ognuno esce dall'elenco quando i suoi messaggi passano dal dizionario `stile/testi.json` nella lingua scelta.
ATTESA: dict[str, tuple[str, ...]] = {}
# Esenti con il motivo: il formato della lista ACCETTAZIONE usa i nomi italiani degli stati (le guardie e il Piano li leggono):
# tradurre i nomi degli stati è un cambio di formato, non una traduzione (v2.0, da decidere con il pilota).
ESENTI = {"_docs/" + "ACCETTAZIONE-PROGETTO-R01.md": "script.controlla_inglese.exempt_reason"}


def documenti(root: Path) -> list[Path]:
    """I file che l'utente legge: `.md` senza i `.it.md`, e `LICENSE`."""
    out = [p for p in root.rglob("*.md") if not p.name.endswith(".it.md") and not {"tests", ".git"} & set(p.relative_to(root).parts)]
    out += [p for p in [root / "LICENSE"] if p.is_file()]
    return sorted(out)


def in_attesa(root: Path) -> dict[str, str]:
    """Percorso relativo -> tappa, per i file dell'elenco di attesa che ci sono."""
    out = {}
    for tappa, modelli in ATTESA.items():
        for modello in modelli:
            for p in root.glob(modello):
                out[p.relative_to(root).as_posix()] = tappa
    return out


VIRGOLA = re.compile(r"(?<![\d,.])\d{1,2},\d{1,2}(?![\d,])")  # «2,5 s»: in inglese il separatore dei decimali è il punto


def italiani(root: Path) -> dict[str, list[str]]:
    """Percorso relativo -> righe italiane, per ogni documento che ne ha."""
    out = {}
    for p in documenti(root):
        testo = p.read_text(encoding="utf-8", errors="replace")
        righe = controlla_traduzione.righe_italiane(testo)
        righe += [r.strip() for r in testo.splitlines() if r.strip() not in righe and VIRGOLA.search(controlla_traduzione.CODICE.sub("", r))]
        if righe:
            out[p.relative_to(root).as_posix()] = righe
    return out


# R.5 tappa 3a: i JSON che l'utente legge. Del dizionario a due lingue conta solo il testo inglese.
JSON = ("_infra/metodo/registro_regole.json", "_infra/metodo/manuale/indice.json")
DIZIONARIO = "_infra/metodo/stile/testi.json"
PERCORSO = re.compile(r"\S+/\S+")  # un percorso (`_docs/metodo/nuovo-progetto/SKILL.md`) è un nome, non testo da tradurre


NOMI = {"id", "file", "riscontro"}  # campi che sono nomi (id, percorsi, valori fissi), non testo da tradurre


def _valori(dati) -> list[str]:
    """Tutti i testi di un JSON, a qualsiasi profondità, tranne i campi che sono nomi."""
    if isinstance(dati, str):
        return [dati]
    if isinstance(dati, dict):
        return [t for k, v in dati.items() if k not in NOMI for t in _valori(v)]
    if isinstance(dati, list):
        return [t for v in dati for t in _valori(v)]
    return []


def json_italiani(root: Path) -> dict[str, list[str]]:
    """Percorso relativo -> testi italiani, per i JSON letti dall'utente e per l'inglese del dizionario."""
    testi = {}
    for rel in JSON:
        if (root / rel).is_file():
            testi[rel] = _valori(json.loads((root / rel).read_text(encoding="utf-8")))
    if (root / DIZIONARIO).is_file():
        voci = json.loads((root / DIZIONARIO).read_text(encoding="utf-8"))
        testi[DIZIONARIO] = [v.get("en", "") for v in voci.values() if isinstance(v, dict)]
    out = {}
    for rel, valori in testi.items():
        righe = [r for v in valori for r in controlla_traduzione.righe_italiane(PERCORSO.sub("", v))]
        if righe:
            out[rel] = righe
    return out


# R.5 tappa 3b: le chiamate il cui testo l'utente vede.
MOSTRANO = {"print", "SystemExit", "exit", "error", "add_argument", "ArgumentParser", "append", "extend", "insert",
           "fase", "Avanzamento", "avanzamento", "passo", "check"}


# Gruppo 3: parole che bastano a riconoscere un messaggio corto («scritto /x in …», «3 su 4 comandi freschi», «Voci doppie»).
IT_MESSAGGI = re.compile(r"\b(di|da|del|dei|al|alla|con|su|sul|nei|nelle|dalla|nessun|nessuna|trovat[aeio]|scritt[aeio]|voc[ei]|comandi"
                         r"|fresc(?:o|a|hi|he)|vecchi[ao]?|blocco|bloccat[oaie]|codice|aggiungi|controll[oi]|punt[oi]|prove|togli|avvisa)\b", re.I)


# Non sono prosa italiana: opzioni (`--punto`), nomi con il trattino (`standard-codice`), «€ per month» e i nomi degli stati, che sono il formato della lista.
NON_PROSA = re.compile(r"--[\w-]+|\b\w+(?:-\w+)+\b|\bper month\b|\bda (?:approvare|fare|dettagliare)\b|\bnon approvato\b|\bpassato al progetto\b", re.I)
# Tabelle di dati, non messaggi: l'inglese che l'utente legge sta nel dizionario o accanto, nella stessa tabella.
DATI = {
    "_infra/metodo/esporta_metodo.py": {"RISCRITTURE"},  # testi da cercare e cambiare nei documenti, solo nel banco di lavoro
    "_infra/metodo/impostazioni.py": {"AREE"},  # coppie (italiano, inglese)
    "_infra/metodo/regole_progetti.py": {"REGOLE"},  # i titoli mostrati vengono da `titolo()`
    "_infra/piano/gen_piano.py": {"STATE_LABELS", "AREAS", "STATES", "EVIDENCE"},  # nomi degli stati e delle aree (la pagina usa `plan.state_*`), parole cercate
    "_infra/piano/servizi.py": {"COLUMNS", "TO_FILL"},  # colonne cercate nel registro
    "_infra/metodo/controlla_brief.py": {"PLACEHOLDERS"},  # segnaposti cercati, nelle due lingue
    "_infra/metodo/disinstalla.py": {"IN_CORSO"},  # stati scritti nel registro della disinstallazione
    "_infra/metodo/obiettivo.py": {"PURE"},  # nomi delle misure, chiavi di `soglie.json`
    "_infra/metodo/tipo_giro.py": {"BLOCK_MARKERS"},  # frasi di Windows cercate, nelle due lingue
    # righe di prova date alle guardie e valori attesi: ciò che si mostra è la voce del dizionario accanto
    "_infra/metodo/prova_ux.py": {"FILES"},  # i file finti dati al controllo
    **{f"_infra/metodo/prova_{n}.py": {"CASES"} for n in ("guardia", "letto", "prove", "stati")},
}


def messaggio_italiano(testo: str) -> bool:
    """Un messaggio è corto: basta una parola italiana, se sono più di quelle inglesi (i documenti ne vogliono due)."""
    if "NON MODIFICARE" in testo:  # l'intestazione di un file generato è un commento, e i segni li leggono gli script
        return False
    prosa = NON_PROSA.sub("", PERCORSO.sub("", controlla_traduzione.CODICE.sub("", testo)))
    italiane = sum(len(parole.findall(prosa)) for parole in (controlla_traduzione.IT, controlla_traduzione.IT_ALTRE, IT_MESSAGGI))
    return italiane >= 1 and italiane > len(controlla_traduzione.EN.findall(prosa))


# Ciò che in un messaggio non è una frase: stili ed etichette HTML, nomi di file composti (`pagella-….json`), righe di tabella (la lista).
NON_FRASE = re.compile(r"(?s:<style>.*?(?:</style>|\Z))|<[^>]*>|\S*-\s*\.\w+|^\s*\|.*", re.M)


def parola_italiana(testo: str, vocabolario: set[str]) -> bool:
    """Terza lettura: un messaggio di uno script con una parola che nella copia sta solo nei testi italiani («Totale:», «progetti»)."""
    return "NON MODIFICARE" not in testo and bool(_parole(FORMATO.sub(" ", NON_PROSA.sub(" ", NON_FRASE.sub(" ", testo)))) & vocabolario)


def _testo(nodo) -> str:
    """Le parti fisse di una stringa o di una f-string (le parti calcolate non sono testo da tradurre)."""
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
        return nodo.value
    if isinstance(nodo, ast.JoinedStr):
        return " ".join(v.value for v in nodo.values if isinstance(v, ast.Constant) and isinstance(v.value, str))
    if isinstance(nodo, ast.BinOp) and not isinstance(nodo.op, ast.Div):  # `/` unisce percorsi, non frasi
        return _testo(nodo.left) + " " + _testo(nodo.right)
    return ""


def _nome(chiamata: ast.Call) -> str:
    f = chiamata.func
    return f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""


def _testi(nodo) -> list[str]:
    """I testi di un'espressione: anche dentro tuple, liste, dizionari e scelte `a if x else b` (le chiamate no)."""
    if _testo(nodo):
        return [_testo(nodo)]
    if isinstance(nodo, (ast.Tuple, ast.List, ast.Set)):
        figli = nodo.elts
    elif isinstance(nodo, ast.Dict):
        figli = _valori_dizionario(nodo)
    elif isinstance(nodo, ast.IfExp):
        figli = [nodo.body, nodo.orelse]
    elif isinstance(nodo, ast.BoolOp):
        figli = nodo.values
    else:
        return []
    return [t for f in figli for t in _testi(f)]


def _valori_dizionario(nodo: ast.Dict) -> list:
    """I valori di un dizionario; se ha le due lingue (`it` e `en`) conta solo l'inglese."""
    chiavi = [k.value if isinstance(k, ast.Constant) else None for k in nodo.keys]
    due_lingue = {"it", "en"} <= set(chiavi)
    return [v for k, v in zip(chiavi, nodo.values) if not (due_lingue and k == "it")]


def _valori_interni(albero) -> set[str]:
    """I testi che lo script confronta o usa come chiave: sono valori del codice (esiti, stati), non frasi per l'utente."""
    out = set()
    for nodo in ast.walk(albero):
        if isinstance(nodo, ast.Compare):
            out |= {t for n in [nodo.left, *nodo.comparators] for t in _testi(n)}
        elif isinstance(nodo, ast.Dict):
            out |= {k.value for k in nodo.keys if isinstance(k, ast.Constant) and isinstance(k.value, str)}
    return out


def messaggi(codice: str, dati: set[str] = frozenset()) -> list[str]:
    """I messaggi di uno script: testi passati alle chiamate che mostrano e alle eccezioni, restituiti o nei dizionari.
    `dati`: i nomi delle tabelle di `DATI`, che non si guardano."""
    try:
        albero = ast.parse(codice)
    except SyntaxError:
        return []
    albero.body = [n for n in albero.body if not (isinstance(n, (ast.Assign, ast.AnnAssign)) and dati
                   & {t.id for b in (n.targets if isinstance(n, ast.Assign) else [n.target]) for t in ast.walk(b) if isinstance(t, ast.Name)})]
    interni = _valori_interni(albero)
    italiano_a_parte = {id(n) for d in ast.walk(albero) if isinstance(d, ast.Dict)
                        for v in d.values if v not in _valori_dizionario(d) for n in ast.walk(v)}
    # Terza lettura: gli elenchi in cima allo script (fasi, casi di una prova), stampati da un'altra riga.
    elenchi = [t for n in albero.body if isinstance(n, ast.Assign) and isinstance(n.value, (ast.Tuple, ast.List)) for t in _testi(n.value)]
    mostrati, valori = [], []  # (riga, colonna, testo): lo stesso testo visto due volte (return di un dizionario) conta una volta
    for nodo in ast.walk(albero):
        if id(nodo) in italiano_a_parte:
            continue
        argomenti = []
        if isinstance(nodo, ast.Call) and _nome(nodo) in MOSTRANO:
            argomenti = (list(nodo.args) if _nome(nodo) != "add_argument" else []) + [k.value for k in nodo.keywords if k.arg in ("help", "description", "epilog")]
        elif isinstance(nodo, ast.Call) and _nome(nodo) == "get":
            argomenti = [a for a in nodo.args[1:] if isinstance(a, (ast.List, ast.Tuple))]  # il testo di riserva: `.get(x, ["…"])`
        elif isinstance(nodo, ast.Raise) and isinstance(nodo.exc, ast.Call) and _nome(nodo.exc) not in MOSTRANO:
            argomenti = list(nodo.exc.args)
        mostrati += [(a.lineno, a.col_offset, t) for a in argomenti if not isinstance(a, ast.Dict) for t in _testi(a)]
        if isinstance(nodo, ast.Return) and nodo.value is not None:
            valori += [(nodo.lineno, 0, t) for t in _testi(nodo.value)]
        elif isinstance(nodo, ast.Dict):
            valori += [(v.lineno, 0, t) for v in _valori_dizionario(nodo) for t in _testi(v)]
        elif isinstance(nodo, ast.Name) and nodo.id == "__doc__":
            mostrati.append((nodo.lineno, nodo.col_offset, ast.get_docstring(albero) or ""))
    return [t for _, _, t in dict.fromkeys(mostrati) if t] + [t for t in dict.fromkeys([t for _, _, t in valori] + elenchi)
                                                             if " " in t.strip() and t not in interni]


# Gruppo 3: ciò che un file di shell mostra (il resto della riga dopo `echo` o `printf`, senza i commenti).
SHELL_MOSTRA = re.compile(r"\b(?:echo|printf)\b(.*)")


def messaggi_shell(codice: str) -> list[str]:
    """I testi tra virgolette mostrati da un file di shell."""
    righe = [m.group(1) for riga in codice.splitlines() if not riga.lstrip().startswith("#") for m in [SHELL_MOSTRA.search(riga)] if m]
    return [a or b for riga in righe for a, b in re.findall(r'"([^"]*)"|\'([^\']*)\'', riga) if a or b]


def shell(root: Path) -> list[Path]:
    """I file di shell della copia: `.sh` di `_infra/` e gli hook senza estensione di `.githooks/`."""
    hook = [p for p in (root / ".githooks").glob("*") if p.is_file() and not p.suffix] if (root / ".githooks").is_dir() else []
    return sorted([*hook, *(root / "_infra").rglob("*.sh")] if (root / "_infra").is_dir() else hook)


def script_italiani(root: Path) -> dict[str, list[str]]:
    """Percorso relativo -> messaggi italiani, per gli script di `_infra/` (i test no) e i file di shell."""
    # Solo nella copia: il banco di lavoro ha i documenti di tutti i progetti e non le due lingue una accanto all'altra.
    out, vocabolario = {}, parole_italiane(root) if lista_radice.e_copia(root) else set()
    for p in sorted((root / "_infra").rglob("*.py")) if (root / "_infra").is_dir() else []:
        if "tests" in p.relative_to(root).parts:
            continue
        italiani = [m for m in messaggi(p.read_text(encoding="utf-8", errors="replace"), DATI.get(p.relative_to(root).as_posix(), set()))
                    if messaggio_italiano(m) or parola_italiana(m, vocabolario)]
        if italiani:
            out[p.relative_to(root).as_posix()] = italiani
    for p in shell(root):
        italiani = [m for m in messaggi_shell(p.read_text(encoding="utf-8", errors="replace")) if messaggio_italiano(m)]
        if italiani:
            out[p.relative_to(root).as_posix()] = italiani
    return out


# Seconda lettura di R.5: alberi, modelli, workflow e pagine. Un elenco fisso di parole ne perde sempre qualcuna («indice ADR»,
# «rotte API»): le parole italiane si ricavano dalla copia, che porta le due lingue una accanto all'altra.
PAROLA = re.compile(r"[A-Za-zÀ-ÿ]{2,}")
# Nomi e codice, non prosa: codice in linea, segnaposti, percorsi, variabili, chiamate, file, nomi composti, sigle di due lettere.
NOMI_CODICE = re.compile(r"`[^`\n]*`|<[^<>\s]+>|\S*(?:[/\\_$=@{}\[\]]|::|->|\w\()\S*|\S*\w\.\w+|\b\w+(?:-\w+)+\b|\b[a-z]+[A-Z]\w*"
                         r"|\b(?:[A-Z][a-z0-9]+){2,}\b|\b[A-Z]{2}\b")
# Il formato della lista ACCETTAZIONE resta italiano (come in `ESENTI`): la riga dei titoli, i nomi degli stati e delle prove.
FORMATO = re.compile(r"^\| ID \|.*|\bda (?:approvare|fare|dettagliare)\b|\bin lavorazione\b|\b(?:non )?approvato\b|\bverificato\b|\bprovato\b"
                     r"|\bcriterio ·|· rosso-prima\b")
PAROLE_CODICE = {"async", "await", "const", "def", "int", "throw", "width", "height"}
YAML_MOSTRA = re.compile(r"^\s*(?:-\s+)?(?:name|description):\s*(.+)$|\becho\s+\"([^\"]*)\"(?!\s*>>)")
HTML_COMMENTO = re.compile(r"<!--.*?-->|/\*.*?\*/|^\s*//.*?$", re.S | re.M)
HTML_MOSTRA = re.compile(r">([^<>{}`;=\n]+)<|\b(?:title|placeholder|aria-label|alt)=\"([^\"{}]+)\"")


def _parole(testo: str) -> set[str]:
    """Le parole di un testo, minuscole, senza nomi e codice."""
    return {p.lower() for p in PAROLA.findall(NOMI_CODICE.sub(" ", testo))}


def parole_italiane(root: Path) -> set[str]:
    """Le parole che nella copia stanno nei testi italiani e in nessun testo inglese (documenti fuori dai blocchi e dizionario)."""
    italiane, inglesi = set(), set()
    for p in root.rglob("*.md"):
        if {"tests", ".git"} & set(p.relative_to(root).parts) or p.relative_to(root).as_posix() in ESENTI:
            continue
        fuori, _ = controlla_traduzione.separa(p.read_text(encoding="utf-8", errors="replace"))
        (italiane if p.name.endswith(".it.md") else inglesi).update(_parole(fuori))
    if (root / DIZIONARIO).is_file():
        for voce in json.loads((root / DIZIONARIO).read_text(encoding="utf-8")).values():
            if isinstance(voce, dict):
                italiane |= _parole(voce.get("it", ""))
                inglesi |= _parole(voce.get("en", ""))
    return italiane - inglesi - PAROLE_CODICE


def riga_italiana(riga: str, vocabolario: set[str]) -> bool:
    """Una riga corta (albero, modello, nome di un passo): basta una parola italiana, dell'elenco o del vocabolario della copia."""
    prosa = NOMI_CODICE.sub(" ", FORMATO.sub(" ", riga))
    return bool(controlla_traduzione.IT_BLOCCHI.search(prosa) or _parole(prosa) & vocabolario or messaggio_italiano(prosa))


def righe_yaml(testo: str) -> list[str]:
    """Ciò che GitHub mostra di un workflow: i nomi di workflow, job e passi e gli `echo` del log (non quelli scritti in un file)."""
    trovate = [YAML_MOSTRA.search(r) for r in testo.splitlines() if not r.lstrip().startswith("#")]
    return [(m.group(1) or m.group(2)).strip() for m in trovate if m]


def righe_html(testo: str) -> list[str]:
    """Il testo visibile di un modello HTML, anche dentro le stringhe degli script. Le parole di riserva dopo `||` e le `label:`
    di JavaScript non contano, e nemmeno un testo uguale a una voce italiana del dizionario: la pagina mostra quelle del dizionario
    (l'elenco chiuso di ciò che resta scritto nei modelli lo tiene il test di N.32)."""
    voci = {v["it"] for v in testi.VOCI.values()}
    return [t for a, b in HTML_MOSTRA.findall(HTML_COMMENTO.sub("", testo)) if (t := (a or b).strip()) and t not in voci]


def righe_corte_italiane(root: Path) -> dict[str, list[str]]:
    """Percorso relativo -> righe italiane nei blocchi recintati dei documenti, nei workflow e nei modelli HTML."""
    vocabolario = parole_italiane(root)
    fonti = {p: [r for b in controlla_traduzione.separa(p.read_text(encoding="utf-8", errors="replace"))[1] for r in b.splitlines()]
             for p in documenti(root)}
    fonti |= {p: righe_yaml(p.read_text(encoding="utf-8")) for p in (root / ".github").rglob("*.y*ml")}
    fonti |= {p: righe_html(p.read_text(encoding="utf-8")) for p in (root / "_infra").rglob("*.html")
              if "tests" not in p.relative_to(root).parts}
    out = {}
    for p, righe in fonti.items():
        trovate = [r.strip() for r in righe if riga_italiana(r, vocabolario)]
        if trovate:
            out[p.relative_to(root).as_posix()] = trovate
    return out


def main(argv: list[str]) -> int:
    """Stampa i documenti con italiano e quelli in attesa; uscita 1 se ce n'è uno fuori dall'attesa."""
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(argv[0]).resolve() if argv else ROOT
    if not lista_radice.e_copia(root):
        print(testi.messaggio("script.controlla_inglese.skipped_workbench", root))
        return 0
    attesa = in_attesa(root)
    script = script_italiani(root)
    trovati = {**italiani(root), **json_italiani(root), **script}
    for f, righe in righe_corte_italiane(root).items():
        trovati[f] = list(dict.fromkeys([*trovati.get(f, []), *righe]))
    rossi = {f: r for f, r in trovati.items() if f not in attesa and f not in ESENTI}
    for f, chiave_motivo in sorted(ESENTI.items()):
        if f in trovati:
            print(testi.messaggio("script.controlla_inglese.exempt_line", root, file=f,
                                  motivo=testi.messaggio(chiave_motivo, root)))
    for f, righe in sorted(rossi.items()):
        chiave = "script.controlla_inglese.messages_label" if f in script else "script.controlla_inglese.lines_label"
        print(testi.messaggio("script.controlla_inglese.italian_line", root, file=f, n=len(righe),
                              cosa=testi.messaggio(chiave, root), esempio=righe[0][:70]))
    for f, tappa in sorted(attesa.items()):
        if f in trovati:
            print(testi.messaggio("script.controlla_inglese.waiting_line", root,
                                  tappa=tappa, file=f, n=len(trovati[f])))
    n_attesa = len([f for f in attesa if f in trovati])
    if not rossi:
        print(testi.messaggio("script.controlla_inglese.esito_ok", root, n=n_attesa))
    else:
        print(testi.messaggio("script.controlla_inglese.esito_problems", root, k=len(rossi), n=n_attesa))
    return 1 if rossi else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
