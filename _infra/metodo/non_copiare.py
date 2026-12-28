"""Il codice non si copia (Metodo Yaoki R04, punto G.43 «AI-Slop prevention»): valido per qualsiasi progetto.

Porta nel Metodo il controllo KN.7 di un progetto reale (`componenti_unici.py`, sezione «copie»), corretto con la misura
del 17/11 (`CONSEGNA-G43-misura.md`), e gli mette accanto jscpd 4.0.5 per la CI. Tutto ciò che cambia tra progetti sta
in `<repository>/.metodo/copie.json`, mai qui:
    {"zone": [{"nome": "frontend", "radice": "frontend/src", "estensioni": [".vue", ".js"], "salta": ["locales"],
               "prefissi": [],            # facoltativo: sottozona (file che cominciano così, dentro la radice)
               "righe": 6,                # finestra: quante righe significative uguali fanno una copia
               "distinte": 4,             # righe diverse minime nella finestra (toglie le liste di <th>, <option>…)
               "file_max_riga": 5,        # conta tra le «distinte» solo una riga che sta in al più 5 file della zona
                                          # (toglie gli scheletri: <thead>, <script setup>, defineProps, «caricamento»)
               "caratteri_minimi": 14,    # righe più corte non contano
               "maschera_nomi": true,     # i nomi (variabili, funzioni) valgono tutti uguali: prende i nomi cambiati
               "stesso_file": true,       # conta anche la copia dentro lo stesso file
               "modo": "blocca" | "avvisa",
               "precisione": 0.75, "misurata": "gg/mm/aaaa", "ia": "<modello>",     # obbligatori per «blocca»
               "guardate": 16, "coppie_zona": 40}],   # coppie guardate a mano e coppie della zona alla misura
     "jscpd": true,                       # si accende per progetto; solo in CI e nel giro pulito (--jscpd)
     "jscpd_opzioni": {"modo": "mild", "righe": 6, "token": 50},   # «jscpd_righe» in una zona vale per quella zona
     "partenza": {"kn7": [{"zona": "...", "a": "...", "b": "...", "finestre": 3}],
                  "jscpd": [{"a": "...", "b": "...", "cloni": 1}]}}
KN.7 — una copia è una finestra di `righe` righe significative uguali (spazi normalizzati, testo tra apici mascherato,
fuori: righe corte, commenti, import per linguaggio, righe di sole chiusure o di soli nomi) in due file della stessa zona, o due volte
nello stesso file. Si conta per COPPIA DI FILE (quante finestre diverse hanno in comune). Una sottozona (`prefissi`)
rifà il conto con la sua finestra e vale per le coppie che trova.
L'ELENCO DI PARTENZA (`partenza.kn7`, `partenza.jscpd`, per coppia di file) può solo scendere: coppia nuova o con più
finestre/cloni = BLOCCO; coppia con meno o sparita = avviso «aggiorna l'elenco».
BLOCCA O AVVISA (condizione di una Regia di progetto, 18/11): una zona di KN.7 blocca solo se in `copie.json` ha una precisione
misurata ≥ 0,67, con la data e `ia:`, su 16 coppie guardate a mano (`guardate`); se la zona ne ha meno di 16
(`coppie_zona`) valgono se sono state guardate tutte e sono almeno 5 (Regia del Metodo 16, 18/11); sotto le 5 coppie la
zona resta «avvisa». Altrimenti avvisa. «blocca» senza quella misura = rifiutato.
jscpd blocca sempre (CI e giro pulito); senza Node dice «jscpd saltato: manca Node» e non blocca.
USCITA ONESTA, solo per il pilota (casa: `_docs/metodo/regia/SKILL.md` Regola 11): una riga `Copia ammessa: <motivo>`
nel messaggio del commit (hook commit-msg), o in un commit precedente del ramo (rispetto a origin/main; in CI
`--base`), lascia passare le coppie nuove; il
controllo stampa motivo e SHA, la Regia le mette nell'elenco di partenza. Mai --no-verify.

Uso (dalla radice del repository, o dalla copia `.metodo/non_copiare.py` di un progetto):
    py non_copiare.py [<file-messaggio>] [--radice <cartella>] [--config <copie.json>]
                      [--message-file <file>] [--base <ref>] [--jscpd] [--misura] [--json]
Uscita: 0 nessuna copia nuova che blocca; 3 blocco (o `copie.json` non valido); 2 uso sbagliato.
Senza `.metodo/copie.json` il controllo è spento (uscita 0) e lo dice.
"""
import argparse
import functools
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # R.5: testi.py, when it is next to the script
COPY = Path(".metodo") / "non_copiare.py"
CONFIG = Path(".metodo") / "copie.json"
HEADER = ("# GENERATO da _infra/metodo/non_copiare.py con l'allineamento (myaoki.py) — NON MODIFICARE:\n"
          "# si cambia l'originale e si rigenera (Metodo Yaoki, G.43).\n")
BLOCK_CODE = 3
QUANTE = {"finestre": ("script.non_copiare.finestre_one", "script.non_copiare.finestre_many"),
          "cloni": ("script.non_copiare.cloni_one", "script.non_copiare.cloni_many")}   # one, many
PRECISIONE_MINIMA = 0.67
CAMPIONE = 16          # coppie guardate a mano per misurare la precisione
CAMPIONE_MINIMO = 5    # una zona con meno coppie: guardate tutte, ma almeno 5
JSCPD = "jscpd@4.0.5"
ALONE = (ImportError, OSError, AttributeError, KeyError, ValueError)  # R.5: no dictionary next to the copy, or an older one
AMMESSA_RE = re.compile(r"^Copia ammessa:[ \t]*(\S.*)$", re.MULTILINE)
SALTA_SEMPRE = {"node_modules", "vendor", "dist", ".git", "__pycache__", "venv", ".venv"}
JS_IGNORATE = ("import ", "//", "/*", "*", "<!--")
RIGHE_IGNORATE = {".py": ("#", "from ", "import "), ".js": JS_IGNORATE, ".ts": JS_IGNORATE, ".vue": JS_IGNORATE,
                  ".php": ("//", "#", "/*", "*", "use ", "namespace ", "require", "include"), ".css": ("/*", "*")}
SOLO_CHIUSURA = re.compile(r"^(?:(?:</[\w.:-]+>|[\]\)\};,])\s*)+$")
SOLO_NOMI = re.compile(r"^[\w$]+(?:\s*,\s*[\w$]+)*\s*,?$")   # «a, b, c,»: elenco di nomi (destrutturati, esportati)
TRA_APICI = re.compile(r"""(['"`]).*?\1""")
SPAZI = re.compile(r"\s+")
NOME = re.compile(r"\$?[A-Za-z_][A-Za-z_0-9]*")
PAROLE_CHIAVE = set(
    "function return const let var if else for foreach while do try catch finally throw new await async import export "
    "from def class in is not and or None True False elif except raise with as pass break continue null true false "
    "this self public private protected static use namespace echo isset empty array yield lambda global switch case "
    "default typeof instanceof void delete of".split())
JSCPD_FORMATI = {".py": "python", ".js": "javascript", ".ts": "typescript", ".vue": "markup", ".php": "php", ".css": "css",
                 ".scss": "scss"}


# --------------------------------------------------------------------------- configurazione

def _msg(key: str, **fields) -> str:
    """R.5: a line of the single dictionary; a copy alone (no testi.py next to it) says the key with its data."""
    try:
        import testi
        return testi.messaggio(key, **fields)
    except ALONE:
        return f"{key}: {fields}"


def carica_config(radice: Path, percorso: Path | None = None) -> dict | None:
    """Read `.metodo/copie.json` of the repository (or the given file); None when there is none."""
    f = percorso or radice / CONFIG
    return json.loads(f.read_text(encoding="utf-8")) if f.is_file() else None


def errori_config(conf: dict) -> list[str]:
    """Problems of the configuration: a zone in «blocca» needs a measured precision ≥ 0.67 with date and ia:, on 16
    pairs looked at by hand, or on all the pairs of the zone when it has fewer, but at least 5."""
    out = []
    for z in conf.get("zone", []):
        nome, modo = z.get("nome", "?"), z.get("modo", "avvisa")
        if modo not in ("blocca", "avvisa"):
            out.append(_msg("script.non_copiare.bad_mode", zone=nome, mode=modo))
        elif modo == "blocca":
            p = z.get("precisione")
            if not isinstance(p, (int, float)) or p < PRECISIONE_MINIMA or not z.get("misurata") or not z.get("ia"):
                out.append(_msg("script.non_copiare.no_precision", zone=nome))
            elif not _campione_valido(z.get("guardate"), z.get("coppie_zona")):
                out.append(_msg("script.non_copiare.small_sample", zone=nome, seen=z.get("guardate"), pairs=z.get("coppie_zona")))
    return out


def _campione_valido(guardate, coppie_zona) -> bool:
    """16 pairs looked at by hand, or all the pairs of a smaller zone when they are at least 5."""
    if not isinstance(guardate, int) or guardate < CAMPIONE_MINIMO:
        return False
    return guardate >= CAMPIONE or (isinstance(coppie_zona, int) and guardate >= coppie_zona)


# --------------------------------------------------------------------------- KN.7: le copie

@functools.lru_cache(maxsize=None)
def _maschera(riga: str) -> str:
    """Every name that is not a keyword becomes «I»: a copy with the names changed reads the same."""
    return NOME.sub(lambda m: m.group(0) if m.group(0).lstrip("$") in PAROLE_CHIAVE else "I", riga)


def _righe_significative(testo: str, minimo: int, ignorate: tuple[str, ...] = JS_IGNORATE,
                         maschera: bool = False) -> list[tuple[int, str, str]]:
    """Lines that count for a copy as (line number, text, key): spaces squeezed, quoted text masked; short lines,
    comments, imports (by language), lines of only closing tags or brackets and lists of names left out.
    The key is the masked text."""
    righe = []
    for n, riga in enumerate(testo.splitlines(), 1):
        s = SPAZI.sub(" ", TRA_APICI.sub("S", riga)).strip()
        if len(s) >= minimo and not s.startswith(ignorate) and not SOLO_CHIUSURA.match(s) and not SOLO_NOMI.match(s):
            righe.append((n, s, _maschera(s) if maschera else s))
    return righe


def _aggiungi(coppie: dict, contenuti: dict, finestra: int, a: str, ka: int, b: str, kb: int) -> None:
    """Count one shared window for the pair (a, b); remember the first lines and whether the names differ."""
    ra, rb = contenuti[a][ka:ka + finestra], contenuti[b][kb:kb + finestra]
    info = coppie.setdefault((a, b), {"finestre": 0, "nomi_cambiati": False, "righe_a": None, "righe_b": None})
    info["finestre"] += 1
    if [r[1] for r in ra] != [r[1] for r in rb]:
        info["nomi_cambiati"] = True
    if info["righe_a"] is None or ra[0][0] < info["righe_a"][0]:
        info["righe_a"], info["righe_b"] = (ra[0][0], ra[-1][0]), (rb[0][0], rb[-1][0])


def _coppie_in_comune(contenuti: dict[str, list[tuple[int, str, str]]], finestra: int, distinte: int = 0,
                      stesso_file: bool = False, file_max_riga: int = 0,
                      in_file: Counter | None = None) -> dict[tuple[str, str], dict]:
    """For each pair of files, how many distinct windows of `finestra` significant lines they share (with at least
    `distinte` different lines, counting only the lines found in at most `file_max_riga` files when it is set: a line
    that is everywhere is a skeleton, not a copy); with `stesso_file` a window found twice, apart, in one file counts
    as the pair (a, a). `in_file`: in how many files each line is (default: counted on `contenuti`; a sub-zone passes the
    count of its whole zone, so a skeleton line stays common even where the sub-zone has few files)."""
    if in_file is None:
        in_file = Counter(testo for righe in contenuti.values() for testo in {r[1] for r in righe})
    rara = (lambda testo: in_file[testo] <= file_max_riga) if file_max_riga else (lambda testo: True)
    indice: dict[tuple, dict[str, list[int]]] = defaultdict(lambda: defaultdict(list))
    for rel, righe in contenuti.items():
        chiavi = [r[2] for r in righe]
        for k in range(len(righe) - finestra + 1):
            w = tuple(chiavi[k:k + finestra])
            # distinct on the key (a list of `const x = ref(null)` is one masked line), rarity on the real text
            # (a renamed line is rare): the key stays masked, so it matches the renamed copy
            minimo = min(distinte, finestra)
            if len(set(w)) >= minimo and len({r[1] for r in righe[k:k + finestra] if rara(r[1])}) >= minimo:
                indice[w][rel].append(k)
    coppie: dict[tuple[str, str], dict] = {}
    for per_file in indice.values():
        ordinati = sorted(per_file)
        for i, a in enumerate(ordinati):
            for b in ordinati[i + 1:]:
                _aggiungi(coppie, contenuti, finestra, a, per_file[a][0], b, per_file[b][0])
            if stesso_file:
                pos = per_file[a]
                lontane = [p for p in pos if p - pos[0] >= finestra]
                if lontane:
                    _aggiungi(coppie, contenuti, finestra, a, pos[0], a, lontane[0])
    return coppie


def _file_della_zona(radice: Path, z: dict) -> list[Path]:
    """The files of a zone: under its root, with its extensions, outside the skipped folders, inside its prefixes."""
    base = radice / z["radice"]
    salta = SALTA_SEMPRE | set(z.get("salta", []))
    prefissi = tuple(z.get("prefissi") or ())
    out = []
    for p in sorted(base.rglob("*")) if base.is_dir() else []:
        if p.is_file() and p.suffix in z["estensioni"] and not salta & set(p.relative_to(base).parts[:-1]):
            if not prefissi or p.relative_to(base).as_posix().startswith(prefissi):
                out.append(p)
    return out


def trova_copie(radice: Path, conf: dict) -> dict[tuple[str, str], dict]:
    """Pairs of files that share code, over every zone: {(a, b): {finestre, nomi_cambiati, righe_a, righe_b, zona}};
    paths from the repository root. A later zone (a sub-zone) replaces the result of an earlier one for the same pair."""
    trovate: dict[tuple[str, str], dict] = {}
    letti: dict[tuple[Path, int], list[tuple[int, str, str]]] = {}   # a file read once for all the zones
    for z in conf.get("zone", []):
        tutti = {}   # the whole zone without its prefixes: the rarity of a line is counted there
        minimo, maschera = z.get("caratteri_minimi", 14), z.get("maschera_nomi", False)
        for p in _file_della_zona(radice, {**z, "prefissi": []}):
            if (p, minimo) not in letti:
                letti[(p, minimo)] = _righe_significative(p.read_text(encoding="utf-8", errors="replace"), minimo,
                                                          RIGHE_IGNORATE.get(p.suffix, JS_IGNORATE))
            righe = letti[(p, minimo)]
            tutti[p.relative_to(radice).as_posix()] = [(n, s, _maschera(s)) for n, s, _ in righe] if maschera else righe
        in_file = Counter(testo for righe in tutti.values() for testo in {r[1] for r in righe})
        prefissi = tuple(z.get("prefissi") or ())
        base = Path(z["radice"]).as_posix().rstrip("/") + "/"
        contenuti = {rel: righe for rel, righe in tutti.items() if not prefissi or rel[len(base):].startswith(prefissi)}
        for coppia, info in _coppie_in_comune(contenuti, z.get("righe", 6), z.get("distinte", 0), z.get("stesso_file", False),
                                              z.get("file_max_riga", 0), in_file).items():
            trovate[coppia] = {**info, "zona": z.get("nome", z["radice"])}
    return trovate


def totale_finestre(radice: Path, conf: dict | None = None) -> int | None:
    """Total copied windows of KN.7 (the «copie» row of misura_aree.py); None when the project has no copie.json."""
    conf = conf if conf is not None else carica_config(radice)
    return None if conf is None else sum(i["finestre"] for i in trova_copie(radice, conf).values())


# --------------------------------------------------------------------------- jscpd (CI e giro pulito)

def trova_jscpd(radice: Path, conf: dict) -> dict[tuple[str, str], dict] | None:
    """Pairs of files with clones found by jscpd 4.0.5, one run per zone without prefixes; None when Node (npx) is missing."""
    npx = shutil.which("npx")
    if npx is None:
        return None
    opz = conf.get("jscpd_opzioni", {})
    trovate: dict[tuple[str, str], dict] = {}
    for z in conf.get("zone", []):
        if z.get("prefissi"):
            continue
        estensioni = [e.lstrip(".") for e in z["estensioni"]]
        formati = sorted({JSCPD_FORMATI[e] for e in z["estensioni"] if e in JSCPD_FORMATI})
        pattern = "**/*." + (estensioni[0] if len(estensioni) == 1 else "{" + ",".join(estensioni) + "}")
        ignora = ",".join(f"**/{s}/**" for s in sorted(SALTA_SEMPRE | set(z.get("salta", []))))
        with tempfile.TemporaryDirectory(prefix="jscpd-") as out:
            subprocess.run([npx, "--yes", JSCPD, z["radice"], "--format", ",".join(formati), "--pattern", pattern,
                            "--ignore", ignora, "--mode", opz.get("modo", "mild"),
                            "--min-lines", str(z.get("jscpd_righe", opz.get("righe", z.get("righe", 6)))), "--min-tokens", str(opz.get("token", 50)),
                            "-r", "json", "-o", out, "--silent"], cwd=radice, capture_output=True, check=False)
            rapporto = Path(out) / "jscpd-report.json"
            duplicati = json.loads(rapporto.read_text(encoding="utf-8")).get("duplicates", []) if rapporto.is_file() else []
        for d in duplicati:
            fa, fb = d["firstFile"], d["secondFile"]
            a, b = (_rel(radice, fa["name"]), (fa["start"], fa["end"])), (_rel(radice, fb["name"]), (fb["start"], fb["end"]))
            (a, ra), (b, rb) = sorted([a, b])
            info = trovate.setdefault((a, b), {"cloni": 0, "nomi_cambiati": False, "righe_a": ra, "righe_b": rb,
                                               "zona": z.get("nome", z["radice"])})
            info["cloni"] += 1
    return trovate


def _rel(radice: Path, nome: str) -> str:
    """A path of the jscpd report, from the repository root."""
    p = Path(nome)
    p = p if p.is_absolute() else radice / p
    try:
        return p.resolve().relative_to(radice.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


# --------------------------------------------------------------------------- il guscio comune

def leggi_ammesse(messaggi: str, sha: str = "") -> list[tuple[str, str]]:
    """The «Copia ammessa: motivo» lines of a commit message, as [(sha, motive)]."""
    sha = sha or _msg("script.non_copiare.current_commit")
    return [(sha, m.group(1).strip()) for m in AMMESSA_RE.finditer(messaggi)]


def _ammesse_da_git(radice: Path, base: str) -> list[tuple[str, str]]:
    """The «Copia ammessa:» lines of the commits `base..HEAD`, each with its SHA (CI)."""
    out = subprocess.run(["git", "-C", str(radice), "log", "--format=%H%x1f%B%x1e", f"{base}..HEAD"],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", check=False).stdout
    ammesse: list[tuple[str, str]] = []
    for blocco in out.split("\x1e"):
        if "\x1f" in blocco:
            sha, corpo = blocco.split("\x1f", 1)
            ammesse += leggi_ammesse(corpo, sha.strip())
    return ammesse


def _dove(a: str, b: str, info: dict) -> str:
    """«a:12-20 ↔ b:40-48», or «a: righe 12-20 e 40-48 (stesso file)»."""
    ra, rb = info["righe_a"], info["righe_b"]
    if a == b:
        return _msg("script.non_copiare.same_file", file=a, a1=ra[0], a2=ra[1], b1=rb[0], b2=rb[1])
    return f"{a}:{ra[0]}-{ra[1]} ↔ {b}:{rb[0]}-{rb[1]}"


def _quante(n: int, misura: str) -> str:
    """«1 finestra», «3 finestre», «1 clone», «2 cloni»."""
    one, many = QUANTE[misura]
    return _msg(one) if n == 1 else _msg(many, n=n)


def confronta(trovate: dict[tuple[str, str], dict], partenza: list[dict], motore: str, misura: str,
              ammesse: list[tuple[str, str]], modi: dict[str, str]) -> tuple[list[str], list[str]]:
    """Compare the pairs found with the starting list (it can only go down): (blocks, notices). The same shell for KN.7
    (`misura` = finestre) and jscpd (`misura` = cloni); a zone in «avvisa» turns its blocks into notices."""
    voci = {(e["a"], e["b"]): e for e in partenza}
    chiave = "kn7" if motore == "KN.7" else "jscpd"
    blocchi: list[str] = []
    avvisi: list[str] = []
    for (a, b), info in sorted(trovate.items()):
        n, voce = info[misura], voci.get((a, b))
        if voce is not None and n <= voce[misura]:
            if n < voce[misura]:
                avvisi.append(_msg("script.non_copiare.update_lower", engine=motore, a=a, b=b, count=_quante(n, misura),
                                   listed=voce[misura], entry=chiave))
            continue
        cosa = (_msg("script.non_copiare.new_copy", count=_quante(n, misura)) if voce is None
                else _msg("script.non_copiare.grown_copy", count=_quante(n, misura), listed=voce[misura]))
        nomi = _msg("script.non_copiare.names_changed") if info.get("nomi_cambiati") else ""
        testo = _msg("script.non_copiare.found", engine=motore, zone=info["zona"], where=_dove(a, b, info), what=cosa, names=nomi)
        if ammesse:
            sha, motivo = ammesse[0]
            avvisi.append(_msg("script.non_copiare.allowed", text=testo, sha=sha[:9], reason=motivo, entry=chiave))
        elif modi.get(info["zona"], "blocca") == "avvisa":
            avvisi.append(_msg("script.non_copiare.warn_zone", text=testo))
        else:
            blocchi.append(_msg("script.non_copiare.blocked", text=testo))
    for (a, b) in sorted(set(voci) - set(trovate)):
        avvisi.append(_msg("script.non_copiare.update_gone", engine=motore, a=a, b=b, entry=chiave))
    return blocchi, avvisi


def _ramo_base(radice: Path) -> str | None:
    """The main branch the current branch comes from (origin/main, origin/master, main, master), or None."""
    for nome in ("origin/main", "origin/master", "main", "master"):
        r = subprocess.run(["git", "-C", str(radice), "rev-parse", "--verify", "--quiet", nome + "^{commit}"],
                           capture_output=True, text=True, check=False)
        if r.returncode == 0:
            return nome
    return None


def _radice_git(cartella: Path) -> Path:
    """The top of the git repository that holds the folder, or the folder itself."""
    r = subprocess.run(["git", "-C", str(cartella), "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=False)
    return Path(r.stdout.strip()) if r.returncode == 0 and r.stdout.strip() else cartella


def _elenco(trovate: dict[tuple[str, str], dict], misura: str) -> list[dict]:
    """The pairs as starting-list entries (for --misura and --json)."""
    return [{"zona": i["zona"], "a": a, "b": b, misura: i[misura]} for (a, b), i in sorted(trovate.items())]


def main(argv: list[str]) -> int:
    """Run KN.7 (and jscpd with --jscpd) on the repository; print blocks and notices; return 0, 3 (block) or 2."""
    if hasattr(sys.stdout, "reconfigure"):   # Windows consoles (cp1252) cannot print «↔»
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=_msg("script.non_copiare.usage"))
    ap.add_argument("messaggio", nargs="?", help="commit message file (hook commit-msg)")
    ap.add_argument("--radice", help="repository root (default: the git top of the current folder)")
    ap.add_argument("--config", help="copie.json to use (default: <radice>/.metodo/copie.json)")
    ap.add_argument("--message-file", help="commit message (for the «Copia ammessa:» line)")
    ap.add_argument("--base", help="CI: read the «Copia ammessa:» lines of <base>..HEAD")
    ap.add_argument("--jscpd", action="store_true", help="also run jscpd 4.0.5 (CI and clean run)")
    ap.add_argument("--misura", action="store_true", help="print the pairs found and stop")
    ap.add_argument("--json", action="store_true", help="with --misura: JSON output")
    args = ap.parse_args(argv)
    radice = Path(args.radice).resolve() if args.radice else _radice_git(Path.cwd())
    if not radice.is_dir():
        print(_msg("script.non_copiare.no_folder", folder=radice), file=sys.stderr)
        return 2
    conf = carica_config(radice, Path(args.config) if args.config else None)
    if conf is None:
        print(_msg("script.non_copiare.off", file=CONFIG.as_posix(), folder=radice))
        return 0
    errori = errori_config(conf)
    if errori:
        for riga in errori:
            print(_msg("script.non_copiare.block_config", line=riga))
        return BLOCK_CODE
    t0 = time.perf_counter()
    kn7 = trova_copie(radice, conf)
    t_kn7 = time.perf_counter() - t0
    js = None
    if args.jscpd and conf.get("jscpd"):
        t1 = time.perf_counter()
        js = trova_jscpd(radice, conf)
        t_js = time.perf_counter() - t1
    if args.misura:
        dati = {"kn7": _elenco(kn7, "finestre"), "jscpd": _elenco(js or {}, "cloni")}
        if args.json:
            print(json.dumps(dati, ensure_ascii=False, indent=1))
        else:
            for e in dati["kn7"]:
                print(f"KN.7  {e['finestre']:4d}  {e['zona']}  {e['a']}  <->  {e['b']}")
            for e in dati["jscpd"]:
                print(f"jscpd {e['cloni']:4d}  {e['zona']}  {e['a']}  <->  {e['b']}")
        return 0
    ammesse: list[tuple[str, str]] = []
    for f in filter(None, (args.message_file, args.messaggio)):
        ammesse += leggi_ammesse(Path(f).read_text(encoding="utf-8", errors="replace"))
    base = args.base or (_ramo_base(radice) if args.messaggio else None)
    if base:   # CI, or the hook: a «Copia ammessa:» of an earlier commit of the branch still holds
        ammesse += _ammesse_da_git(radice, base)
    modi = {z.get("nome", z["radice"]): z.get("modo", "avvisa") for z in conf.get("zone", [])}
    partenza = conf.get("partenza", {})
    blocchi, avvisi = confronta(kn7, partenza.get("kn7", []), "KN.7", "finestre", ammesse, modi)
    riepilogo = [_msg("script.non_copiare.summary_kn7", pairs=len(kn7), windows=sum(i["finestre"] for i in kn7.values()), seconds=t_kn7)]
    if args.jscpd:
        if not conf.get("jscpd"):
            riepilogo.append(_msg("script.non_copiare.jscpd_off"))
        elif js is None:
            avvisi.append(_msg("script.non_copiare.jscpd_skipped"))
        else:
            b2, a2 = confronta(js, partenza.get("jscpd", []), "jscpd", "cloni", ammesse, {})
            blocchi += b2
            avvisi += a2
            riepilogo.append(_msg("script.non_copiare.summary_jscpd", pairs=len(js), clones=sum(i["cloni"] for i in js.values()), seconds=t_js))
    for riga in blocchi:
        print(_msg("script.non_copiare.block", line=riga))
    for riga in avvisi:
        print(_msg("script.non_copiare.warning", line=riga))
    for riga in riepilogo:
        print(riga)
    return BLOCK_CODE if blocchi else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
