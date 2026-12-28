"""Le tre porte del Metodo nel README (Metodo Yaoki R04, punti N.50 e N.54).

Il Metodo esportato si presenta in tre strati — Inizio, Squadra, Avanzato — e ognuno ha la sua porta nel README.
La mappa è la sola fonte (`_docs/metodo/strati.json`): qui si legge e si scrive il blocco fra `<!-- strati:inizio -->`
e `<!-- strati:fine -->`, in italiano (`README.md`) e in inglese (`README.en.md`); nella copia esportata l'italiano è
`README.it.md` e l'inglese `README.md` (N.56). Il resto dei README non si tocca.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/gen_strati.py --controlla        esce con 1 se un README non è aggiornato (predefinito)
    sh _infra/metodo/lancia.sh _infra/metodo/gen_strati.py --scrivi           scrive il blocco in tutti e due i README
    sh _infra/metodo/lancia.sh _infra/metodo/gen_strati.py --readme <file> --lingua it|en    usa un solo file
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import originali  # noqa: E402
import testi  # noqa: E402
from esporta_metodo import readme  # noqa: E402  N.56: il solo posto che dice dove sta il README di ogni lingua
from pannello import description  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OPZIONE_SCRIVI = "--scrivi"
STRATI = Path("_docs") / "metodo" / "strati.json"
METODO = Path("_docs") / "metodo"
INIZIO, FINE = "<!-- strati:inizio -->", "<!-- strati:fine -->"
# N.56: dove sta il README di ogni lingua nella radice (banco di lavoro o copia esportata), letto da `esporta_metodo`.
# N.50: la riga della porta che dice dov'è il Piano (Inizio) e il Piano dei Piani con i costi (Avanzato), nelle due lingue.
NOTE = {
    "it": {
        "inizio": "Il Piano (lo stato dei lavori) si apre con `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py --lista <lista ACCETTAZIONE>`.",
        "avanzato": "Il Piano dei Piani (tutti i progetti, con i costi) si fa con `sh _infra/metodo/lancia.sh _infra/piano/gen_piani.py`.",
    },
    "en": {
        "inizio": "The Plan (the state of the work) opens with `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py --lista <ACCEPTANCE list>`.",
        "avanzato": "The Plan of Plans (all projects, with their costs) is built with `sh _infra/metodo/lancia.sh _infra/piano/gen_piani.py`.",
    },
}


def strati(root: Path = ROOT) -> list[dict]:
    """I tre strati letti dalla sola fonte `_docs/metodo/strati.json`."""
    return json.loads((root / STRATI).read_text(encoding="utf-8"))["strati"]


def sezione(strato: dict, root: Path = ROOT, lingua: str = "it") -> str:
    """Una porta nella lingua: `## <titolo>`, la riga «per chi», le skill con la loro description e la nota dello strato."""
    righe = [f"## {strato['titolo'][lingua]}", strato["per_chi"][lingua], ""]
    for nome in strato["skill"]:
        file = Path(originali.nome((METODO / nome / "SKILL.md").as_posix(), lingua, root))
        titolo = description(root / file).strip('"')  # alcune description sono fra virgolette
        righe.append(f"- [{nome}]({file.as_posix()}) — {titolo}")
    nota = NOTE[lingua].get(strato["id"])
    if nota:
        righe.extend(["", nota])
    return "\n".join(righe)


def blocco(root: Path = ROOT, lingua: str = "it") -> str:
    """Il testo delle tre porte nella lingua, generato dalla mappa (inizia con una riga vuota: le porte sono sezioni)."""
    return "\n" + "\n\n".join(sezione(s, root, lingua) for s in strati(root)) + "\n"


def con_blocco(testo: str, nuovo: str) -> str:
    """Il testo del README con il blocco fra i due segni sostituito; i segni restano."""
    prima, resto = testo.split(INIZIO, 1)
    _, dopo = resto.split(FINE, 1)
    return f"{prima}{INIZIO}\n{nuovo.strip()}\n{FINE}{dopo}"


def main(argv: list[str]) -> int:
    """Controlla (predefinito) o scrive le porte nei README, e lo dice in parole semplici."""
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=testi.messaggio("script.gen_strati.description", ROOT))
    modo = parser.add_mutually_exclusive_group()
    modo.add_argument(OPZIONE_SCRIVI, action="store_true", help=testi.messaggio("script.gen_strati.help_write", ROOT))
    modo.add_argument("--controlla", action="store_true", help=testi.messaggio("script.gen_strati.help_check", ROOT))
    parser.add_argument("--readme", type=Path, help=testi.messaggio("script.gen_strati.help_readme", ROOT))
    parser.add_argument("--lingua", choices=("it", "en"), default="it", help=testi.messaggio("script.gen_strati.help_language", ROOT))
    args = parser.parse_args(argv)
    files = [(args.readme, args.lingua)] if args.readme else [(p, lingua) for lingua, p in readme().items()]
    vecchi = []
    for path, lingua in files:
        testo = path.read_text(encoding="utf-8")
        nuovo = con_blocco(testo, blocco(ROOT, lingua))
        if args.scrivi:
            linea = "\r\n" if b"\r\n" in path.read_bytes() else "\n"
            path.write_text(nuovo, encoding="utf-8", newline=linea)
            print(testi.messaggio("script.gen_strati.doors_written", ROOT, path=path))
        elif nuovo != testo:
            vecchi.append(path)
            print(testi.messaggio("script.gen_strati.doors_old", ROOT, path=path))
        else:
            print(testi.messaggio("script.gen_strati.doors_updated", ROOT, path=path))
    return 1 if vecchi else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
