"""Copia il Metodo Yaoki pubblicabile in una cartella a parte (Metodo Yaoki R04, punto D.6).

Si copia a elenco ammesso: nella destinazione finisce solo ciò che è elencato qui sotto, mai
documenti di progetto, clienti o memoria. La lista ACCETTAZIONE nasce vuota (sola intestazione).

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/esporta_metodo.py --dest <cartella fuori dal repository>
"""
import os
import re
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_skill  # noqa: E402
import json_inglesi  # noqa: E402
import originali  # noqa: E402
import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]

# Elenco ammesso (percorsi relativi alla radice del repository).
FILES = [
    "AGENTS.md",
    "AGENTS.en.md",
    "CLAUDE.md",
    "CLAUDE.en.md",
    "KERNEL.md",
    "KERNEL.en.md",
    "LICENSE",
    "LICENSE.en.md",
    ".gitattributes",
    "_docs/ALCOA.md",
    "_docs/ALCOA.en.md",
    "_docs/FLA.md",
    "_docs/FLA.en.md",
    "_docs/SIGLE.md",
    "_docs/SIGLE.en.md",
    "_docs/metodo-v2-star.svg",
    "_docs/metodo-v2-stella.svg",
]
DIRS = [
    "_docs/metodo",
    "_infra/metodo",
    "_infra/piano",
    ".githooks",
    ".claude/skills",
    ".claude/commands",
    ".github",
]
# R.6: nessuna cache nella copia: `log`, `cache` e ogni cartella `*_cache` (`.pytest_cache`, `.ruff_cache`...), mai i `.pyc`.
SKIP_DIRS = {"__pycache__", "log", "cache"}


def saltare_cartella(nome: str) -> bool:
    """R.6: True per le cartelle che non si copiano (SKIP_DIRS e ogni cartella di cache, anche nascosta)."""
    return nome in SKIP_DIRS or nome.endswith("_cache")

# Script e test legati a un progetto reale (percorsi o commit di un cliente): non fanno parte del Metodo pubblico.
SKIP_FILES = {"_infra/metodo/prova_chi.py", "_infra/piano/prova_pilota.py",
              "_infra/piano/tests/test_prova_pilota_p11.py",
              # N.35: il personaggio del pannello resta nel prodotto che lo ha disegnato (decisione del pilota, 24/11):
              # senza questi file il pannello è senza personaggio. Il test di N.35 contiene la lista delle parole vietate.
              "_infra/metodo/stile/personaggio.svg", "_infra/metodo/stile/personaggio-felice.svg",
              "_infra/metodo/tests/test_sensei_n33.py", "_infra/metodo/tests/test_cartella_sola_n35.py",
              # N.35: controllano solo un punto della lista del banco di lavoro (Rotta e potatura di M.3)
              "_infra/metodo/tests/test_rotta_pulita_m3b.py", "_infra/metodo/tests/test_potatura_m3.py",
              # N.56: il contratto della copia esportata resta nel banco di lavoro, non si spedisce.
              "_infra/metodo/tests/test_suite_copia_n56.py",
              # N.57, N.58: provano la copia esportata dal banco di lavoro con `esporta` del test di N.35, che non si spedisce.
              "_infra/metodo/tests/test_piano_copia_n57.py", "_infra/metodo/tests/test_pagella_metodo_n58.py",
              # R.5: il controllo dell'inglese si prova dal banco di lavoro, che esporta la copia.
              "_infra/metodo/tests/test_inglese_r5.py", "_infra/metodo/tests/test_inglese_scambio_r5.py"}
# N.56: il solo posto che dice dove sta il README di ogni lingua in una radice. Nel banco di lavoro l'italiano è
# `README.md` e l'inglese `README.en.md`; nella copia esportata (N.54) l'italiano è `README.it.md` e l'inglese
# `README.md`. `RINOMINA` è il nome pubblico del README per lingua, uguale nel banco e nella copia.
README = {"it": "README.md", "en": "README.en.md"}
RINOMINA = {"it": "README.it.md", "en": "README.md"}


def readme(root: Path = ROOT) -> dict[str, Path]:
    """I due README della radice per lingua: nella copia esportata l'italiano è `README.it.md` (N.56)."""
    nomi = RINOMINA if (root / RINOMINA["it"]).is_file() else README
    return {lingua: root / nome for lingua, nome in nomi.items()}


# R.5: nella copia l'inglese prende il nome principale e l'italiano diventa `.it.md` (i nomi li dice `originali.py`). Le
# porte generate dei due README puntano ciascuna alle skill della sua lingua, e alle sigle spiegate (R.8).
LINK_README = {"README.md": (("SKILL.en.md", "SKILL.md"), ("/SIGLE.en.md", "/SIGLE.md"),
                             ('href="README.md"', 'href="README.it.md"')),
               "README.it.md": (("/SKILL.md", "/SKILL.it.md"), ("/SIGLE.md", "/SIGLE.it.md"),
                                ('href="README.en.md"', 'href="README.md"'))}

# N.35: i file che AGENTS.md e le skill citano ma che restano nel banco di lavoro (dati del pilota): nella copia nasce un
# modello vuoto, con la sola intestazione e una riga che dice a cosa serve. La parola «modello vuoto» li fa riconoscere
# ai test che hanno bisogno dei dati veri (saltano con un motivo scritto). Titolo e scopo, per percorso.
MODELLI = {
    "_docs/PROGETTI.md": {
        "it": ("Registro progetti", "Chi sono i tuoi progetti e dove stanno (sigla e percorso), niente versioni né stati."),
        "en": ("Project register", "Which projects are yours and where they are (code and path), no versions and no states.")},
    "_docs/MANUTENZIONE-PERIODICA.md": {
        "it": ("Manutenzione periodica", "Checklist umana a cadenza fissa (settimanale, mensile) per il tuo ambiente."),
        "en": ("Periodic maintenance", "A human checklist at a fixed rhythm (weekly, monthly) for your environment.")},
    "_docs/SETUP-NUOVO-PC.md": {
        "it": ("Setup nuovo PC", "Come rifare il tuo ambiente di lavoro su un PC nuovo."),
        "en": ("New PC setup", "How to rebuild your work environment on a new PC.")},
    "_docs/SERVIZI.md": {
        "it": ("Registro dei servizi", "Un servizio esterno che può costare ha qui una riga con il suo tetto di spesa."),
        "en": ("Register of services", "An external service that can cost money has a line here with its spending cap.")},
}
MODELLO_MARCA = "modello vuoto"
# R.5: la marca e la riga finale di un modello vuoto, per lingua; i test che hanno bisogno dei dati veri le cercano tutte.
MARCHE = {"it": (MODELLO_MARCA, "Compilalo per il tuo caso."), "en": ("empty template", "Fill it in for your case.")}

# R.2: il `.gitignore` della copia. Quello del banco di lavoro ignora tutto e riammette i documenti del pilota, non serve a chi
# riceve la copia: qui basta tenere fuori segreti, cache e file del computer, prima del `git add -A` del README.
GITIGNORE_COPIA = """# Metodo Yaoki: mai segreti nel repository (gestore di password).
.env
.env.*
*.env
*.key
*.pem
*.p12
*.pfx
id_rsa*
# Cache e residui di esecuzione.
__pycache__/
*.pyc
.pytest_cache/
.ruff_cache/
.mypy_cache/
_infra/metodo/log/
# Permessi locali di Claude Code.
.claude/settings.local.json
"""

# N.35: rimandi a cose che esistono solo nel banco di lavoro del pilota: nella copia il testo cambia (il sorgente no).
# Percorso della copia → [(testo del banco, testo pubblico)]. I percorsi sono scritti a pezzi: il controllo dei
# riferimenti (N.3) non deve vederli come file citati. Le copie delle skill (.claude/skills) ricevono lo stesso testo.
_D = "_docs/"
_SKILL_COLLAB = [(" (`" + _D + "proposte/METODO-YAOKI-R04-PROPOSTA-11_10_2026.md`)", "")]
# N.35 (secondo giro): il disegno del personaggio resta nel banco di lavoro (SKIP_FILES), quindi l'immagine del README non
# si esporta; il README parla di chi usa la copia, non dei «documenti di tutti i progetti» del banco di lavoro.
_IMG = '<img src="_infra/metodo/stile/personaggio-felice.svg" alt="" width="40" height="40"> '
RISCRITTURE = {
    "README.md": [
        ("# " + _IMG, "# "),
        ("e i documenti di tutti i progetti", "e i documenti dei tuoi progetti"),
        ("--lista " + _D + "ACCETTAZIONE-METODO-R01-11_10_2026.md", "--lista " + _D + "ACCETTAZIONE-PROGETTO-R01.md"),
    ],
    # N.54: le stesse riscritture pubbliche per il README inglese, che nella copia diventa `README.md`.
    "README.en.md": [
        ("# " + _IMG, "# "),
        ("and the documents of all the projects", "and the documents of your projects"),
        ("--lista " + _D + "ACCETTAZIONE-METODO-R01-11_10_2026.md", "--lista " + _D + "ACCETTAZIONE-PROGETTO-R01.md"),
    ],
    "AGENTS.md": [
        # N.35: il nome del pilota non sta nel nucleo pubblico: si legge dalle impostazioni del repository
        (re.compile(r"Pilota: qui \w+\."), "Pilota: il nome in `pilota` di `.metodo/impostazioni.json`."),
        ("riassunto in `_backup-claude-memory/sessioni/`", "riassunto nella cartella dei riassunti del progetto"),
        ("Stato del Metodo: `" + _D + "ACCETTAZIONE-METODO-R01-11_10_2026.md`, Piano in `" + _D + "piano/`",
         "Stato del progetto: `" + _D + "ACCETTAZIONE-PROGETTO-R01.md`, Piano generato da `_infra/piano/gen_piano.py`"),
    ],
    # N.34: la versione inglese del nucleo riceve le stesse riscritture pubbliche della versione italiana.
    "AGENTS.en.md": [
        (re.compile(r"Pilot: here \w+\."), "Pilot: the name in `pilota` of `.metodo/impostazioni.json`."),
        ("summary in `_backup-claude-memory/sessioni/`", "summary in the summaries folder of the project"),
        ("State of the Metodo: `" + _D + "ACCETTAZIONE-METODO-R01-11_10_2026.md`, Plan in `" + _D + "piano/`",
         "State of the project: `" + _D + "ACCETTAZIONE-PROGETTO-R01.md`, Plan generated by `_infra/piano/gen_piano.py`"),
    ],
    "CLAUDE.md": [("\n\nIl vecchio CLAUDE.md globale (SCA R03, 178 righe) è archiviato intero in `" + _D
                   + "archive/R03-12_10_2026/CLAUDE.md`; ogni sua riga ha un posto in un file vivo "
                   "(`sh _infra/metodo/lancia.sh _infra/metodo/controlla_mappa.py`).", "")],
    "CLAUDE.en.md": [("\n\nThe old global CLAUDE.md (SCA R03, 178 lines) is archived whole in `" + _D
                      + "archive/R03-12_10_2026/CLAUDE.md`; each of its lines has a place in a living file "
                      "(`sh _infra/metodo/lancia.sh _infra/metodo/controlla_mappa.py`).", "")],
    "_infra/metodo/misura_contesto.json": [(_D + "ACCETTAZIONE-METODO-R01-11_10_2026.md", _D + "ACCETTAZIONE-PROGETTO-R01.md")],
    # R.4: il comando /myaoki nomina la lista della radice: nella copia è quella del progetto, in qualsiasi lingua sia scritto.
    ".claude/commands/myaoki.md": [(_D + "ACCETTAZIONE-METODO-R01-11_10_2026.md", _D + "ACCETTAZIONE-PROGETTO-R01.md")],
    "_infra/metodo/comandi/myaoki.en.md": [(_D + "ACCETTAZIONE-METODO-R01-11_10_2026.md", _D + "ACCETTAZIONE-PROGETTO-R01.md")],
    "_docs/metodo/collaborazione-ia/SKILL.md": _SKILL_COLLAB,
    ".claude/skills/collaborazione-ia/SKILL.md": _SKILL_COLLAB,
    # N.56: la stessa riscrittura sulla versione inglese, così le due versioni hanno gli stessi pezzi di codice in linea.
    "_docs/metodo/collaborazione-ia/SKILL.en.md": _SKILL_COLLAB,
}


def contenuto(rel: str, origine: Path) -> bytes:
    """Il file da copiare: i byte del sorgente, con le riscritture della tabella se il percorso ci sta."""
    data = origine.read_bytes()
    if rel not in RISCRITTURE:
        return data
    crlf = b"\r\n" in data
    testo = data.decode("utf-8").replace("\r\n", "\n")
    for vecchio, nuovo in RISCRITTURE[rel]:
        if isinstance(vecchio, re.Pattern):  # N.35: un testo che dipende dal pilota si trova per forma, non per nome
            testo = vecchio.sub(nuovo, testo)
            continue
        if vecchio not in testo:
            if not LIST_SOURCE.is_file():  # esportando da una copia il testo è già quello pubblico
                continue
            raise SystemExit(testi.messaggio("script.esporta_metodo.rewrite_missing", ROOT,
                                             file=rel, vecchio=vecchio[:60]))
        testo = testo.replace(vecchio, nuovo)
    if crlf:
        testo = testo.replace("\n", "\r\n")
    return testo.encode("utf-8")
LIST_SOURCE = ROOT / "_docs" / "ACCETTAZIONE-METODO-R01-11_10_2026.md"
# La lista vuota nasce solo nella copia: cartella e nome tenuti separati perché il controllo N.3
# (controlla_riferimenti.py) segnala ogni `_docs/….md` scritto che non esiste nel repository.
LIST_DIR = "_docs"
LIST_NAME = "ACCETTAZIONE-PROGETTO-R01.md"
TABLE_HEADER = "| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |"
TABLE_SEPARATOR = "|---|---|---|---|---|---|---|---|"


def group(rel: str) -> str:
    """Cartella di primo livello di un percorso relativo (o «(radice)» per i file di radice)."""
    parts = rel.split("/")
    return parts[0] if len(parts) > 1 else testi.messaggio("script.esporta_metodo.group_root", ROOT)


def is_inside(path: Path, root: Path) -> bool:
    """True se path è root o sta dentro root."""
    try:
        path.relative_to(root)
    except ValueError:
        return False
    return True


def nel_sorgente(rel: str) -> str:
    """R.5: il nome che il file ha in ROOT: esportando da una copia, ciò che nel banco è `.en.md` lì è `.it.md`."""
    if originali.scambiata(ROOT) and rel.endswith(".en.md"):
        return originali.nome(originali.principale_di(rel), "it", ROOT)
    return rel


def scambia(dest: Path) -> None:
    """R.5: nella copia l'inglese prende il nome principale e l'italiano diventa `.it.md`."""
    for inglese in sorted(dest.rglob("*.en.md")):
        principale = originali.principale_di(inglese.relative_to(dest).as_posix())
        italiano = dest / originali.gemello(principale, "it")
        italiano.parent.mkdir(parents=True, exist_ok=True)
        (dest / principale).replace(italiano)
        (dest / principale).parent.mkdir(parents=True, exist_ok=True)
        inglese.replace(dest / principale)
    for nome, coppie in LINK_README.items():
        f = dest / nome
        for vecchio, nuovo in coppie:
            f.write_bytes(f.read_bytes().replace(vecchio.encode(), nuovo.encode()))


def scrivi(target: Path, source: Path, data: bytes) -> None:
    """Scrive il file e tiene il permesso di esecuzione dell'originale: senza, Linux e Mac ignorano in silenzio gli hook della copia (R.1)."""
    target.write_bytes(data)
    target.chmod(target.stat().st_mode | (source.stat().st_mode & 0o111))


def copy_file(dest: Path, rel: str, nome: str | None = None, riscrittura: str | None = None) -> None:
    """Copia un file dell'elenco ammesso, byte per byte, con il nome pubblico (N.56: il README inglese è `README.md`)."""
    target = dest / (nome or rel)
    target.parent.mkdir(parents=True, exist_ok=True)
    scrivi(target, ROOT / rel, contenuto(riscrittura or rel, ROOT / rel))


def copy_dir(dest: Path, rel: str, counts: dict) -> None:
    """Copia una cartella dell'elenco ammesso, saltando SKIP_DIRS; conta i file per cartella."""
    for dirpath, dirnames, filenames in os.walk(ROOT / rel):
        dirnames[:] = sorted(d for d in dirnames if not saltare_cartella(d))
        here = Path(dirpath).relative_to(ROOT)
        (dest / here).mkdir(parents=True, exist_ok=True)
        for name in sorted(filenames):
            if (here / name).as_posix() in SKIP_FILES or name.endswith((".pyc", ".pyo")):
                continue
            scrivi(dest / here / name, ROOT / here / name, contenuto((here / name).as_posix(), ROOT / here / name))
            rel_file = (here / name).as_posix()
            counts[group(rel_file)] = counts.get(group(rel_file), 0) + 1


def empty_list() -> str:
    """La lista ACCETTAZIONE vuota: intestazione della lista del Metodo + tabella senza punti."""
    # N.35: nella cartella esportata la lista del banco di lavoro non c'è: l'intestazione si legge dalla lista vuota di lì
    source = LIST_SOURCE if LIST_SOURCE.is_file() else ROOT / LIST_DIR / LIST_NAME
    lines = source.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    stati = next(line for line in lines if line.startswith("> Stati:"))
    stati = re.sub(r"\(solo \w+\)", "(pilot only)", stati)  # R.5: le parole di spiegazione in inglese; gli stati e le etichette sono il formato
    prove = next(line for line in lines if line.startswith("> Prove:"))
    prove = re.sub(r"(ia:<modello> · )\w+:gg/mm", r"\g<1><pilot>:gg/mm", prove)  # N.35: la firma del pilota non è un nome scritto
    prove = prove.replace("(configurazione/operazioni)", "(configuration/operations)").replace("(vedi `", "(see `")
    return "\n".join(["# ACCETTAZIONE PROGETTO R01", "", stati, prove, "", "## Points", "", TABLE_HEADER, TABLE_SEPARATOR, ""])


def export(dest: Path) -> dict:
    """Crea la copia pubblicabile in dest; ritorna il numero di file copiati per cartella."""
    dest.mkdir(parents=True, exist_ok=True)
    counts = {}
    for rel in FILES:
        rel = nel_sorgente(rel)
        copy_file(dest, rel)
        counts[group(rel)] = counts.get(group(rel), 0) + 1
    for lingua, sorgente in readme().items():
        rel = sorgente.relative_to(ROOT).as_posix()
        copy_file(dest, rel, nome=RINOMINA[lingua], riscrittura=README[lingua])
        counts[group(rel)] = counts.get(group(rel), 0) + 1
    for rel in DIRS:
        if (ROOT / rel).is_dir():
            copy_dir(dest, rel, counts)
    for rel, testi_modello in MODELLI.items():
        if (dest / rel).exists():
            continue
        for lingua, (titolo, scopo) in testi_modello.items():
            target = dest / originali.nome(rel, lingua, ROOT)
            target.parent.mkdir(parents=True, exist_ok=True)
            marca, fine = MARCHE[lingua]
            target.write_text(f"# {titolo}\n\n> {marca}: {scopo} {fine}\n", encoding="utf-8", newline="\n")
            counts[group(rel)] = counts.get(group(rel), 0) + 1
    (dest / ".gitignore").write_text(GITIGNORE_COPIA, encoding="utf-8", newline="\n")
    radice = testi.messaggio("script.esporta_metodo.group_root", ROOT)
    counts[radice] = counts.get(radice, 0) + 1
    list_path = dest / LIST_DIR / LIST_NAME
    list_path.parent.mkdir(parents=True, exist_ok=True)
    list_path.write_text(empty_list(), encoding="utf-8", newline="\n")
    list_rel = f"{LIST_DIR}/{LIST_NAME}"
    counts[group(list_rel)] = counts.get(group(list_rel), 0) + 1
    if not originali.scambiata(ROOT):
        scambia(dest)
        json_inglesi.scambia(dest, ROOT)  # R.5 tappa 3a: dopo i documenti, da cui il registro prende titoli e sezioni
    for modulo in gen_skill.modules(dest):  # R.5: le skill della copia in inglese, dai moduli che porta
        skill = dest / gen_skill.SKILLS / modulo / "SKILL.md"
        skill.parent.mkdir(parents=True, exist_ok=True)
        skill.write_text(gen_skill.render(modulo, dest, "en"), encoding="utf-8", newline="\n")
    return counts


def main(argv: list[str]) -> int:
    """Legge --dest, controlla che stia fuori dal repository, esporta e riporta i conteggi."""
    sys.stdout.reconfigure(encoding="utf-8")
    if "--dest" not in argv or argv.index("--dest") + 1 >= len(argv):
        print(testi.messaggio("script.esporta_metodo.usage", ROOT), file=sys.stderr)
        return 2
    dest = Path(argv[argv.index("--dest") + 1]).resolve()
    if is_inside(dest, ROOT):
        print(testi.messaggio("script.esporta_metodo.dest_inside", ROOT, radice=ROOT),
              file=sys.stderr)
        return 2
    counts = export(dest)
    print(testi.messaggio("script.esporta_metodo.exported", ROOT, dest=dest))
    for name in sorted(counts):
        print(testi.messaggio("script.esporta_metodo.folder_count", ROOT, name=name, count=counts[name]))
    print(testi.messaggio("script.esporta_metodo.total", ROOT, total=sum(counts.values())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
