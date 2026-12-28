"""N.34: controllo delle versioni inglesi del Metodo (stesse regole, stessi numeri).

L'italiano e' l'originale; l'inglese e' una versione fedele. Questo script confronta ogni coppia
(`AGENTS.md` con `AGENTS.en.md`, ogni `_docs/metodo/<modulo>/SKILL.md` con `SKILL.en.md` accanto; nella copia pubblica i nomi
sono scambiati: li dice `originali.py`, R.5) e
segnala una coppia che non corrisponde quando cambiano:
  · il numero e il livello dei titoli `#`;
  · l'insieme e l'ordine delle sigle dei punti (es. `G.25`, `N.14`);
  · i numeri delle regole («Regola 3» ↔ «Rule 3»);
  · i pezzi di codice tra apici inversi, compresi i blocchi recintati (```);
  · oppure quando il file inglese legge ancora come italiano: nel complesso, in un titolo uguale all'originale italiano,
    o in una riga (anche dentro un blocco di codice: commenti, etichette degli alberi) con più parole italiane che inglesi (R.3).
Nei blocchi recintati i commenti (dopo `//`, `#`, `<-` o `←`) non contano e una riga può essere tradotta solo se l'originale
italiano ha parole italiane; ogni altra riga, e il numero di righe, devono essere uguali.
Solo libreria standard. Nessun file si scrive: il controllo legge e stampa.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_traduzione.py                 tutte le coppie del repository
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_traduzione.py --coppia <it> <en>   una coppia sola
Uscita 0 se tutto corrisponde, 1 se c'e' almeno un problema.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import originali  # noqa: E402
import testi  # noqa: E402

ROOT = originali.ROOT

# Le stesse parole funzione del test di contratto (_infra/metodo/tests/test_metodo_it_en_n34.py).
IT = re.compile(r"\b(della|delle|degli|che|non|per|una|il|gli|sono|questo|nella|manca|regola|progetto)\b", re.I)
EN = re.compile(r"\b(the|and|of|is|are|this|with|for|missing|rule|project)\b", re.I)
SIGLA = re.compile(r"\b([A-Z])\.(\d+)\b")
TITOLO = re.compile(r"^(#{1,6})\s+(.*)$", re.M)
REGOLA_IT = re.compile(r"\bRegola\s+(\d+)")
REGOLA_EN = re.compile(r"\bRule\s+(\d+)")
CODICE = re.compile(r"`([^`\n]+)`")


def italiano(testo: str) -> bool:
    """True quando un testo legge come italiano: le parole funzione italiane superano le inglesi."""
    return len(IT.findall(testo)) > len(EN.findall(testo))


COMMENTO = re.compile(r"\s*(?://|#|<-|←).*$")


# R.5: parole italiane di diagrammi e docblock che l'elenco del contratto N.34 non ha (nessuna è anche una parola inglese).
IT_ALTRE = re.compile(r"\b(come|nel|dati|puri|righe|ogni|nuovo|senza|dal|gli|se|principi|principio|restituiti|contesto|fondamento|scrivi|preservi|zona|unica)\b", re.I)
# R.5: parole dei modelli e degli esempi dentro i blocchi (ADR, KERNEL.md, lista, test) e dei workflow: anche una sola dice che la
# riga è italiana. Le usa anche `controlla_inglese.py`, che le aggiunge a quelle ricavate dalle due lingue della copia.
IT_BLOCCHI = re.compile(r"\b(stato|fonte|decisore|redatto|scartate|conseguenze|controllo|unici|montato|blocco|stabili|possiede|perché|cosa|tutti"
                        r"|individuali|matematiche|filtro|immagini|salvare|lieve|intervallo|moduli|applicati)\b", re.I)
# R.5: righe di prosa dentro un blocco (riquadri, alberi, docblock, elenchi con freccia): si possono tradurre.
PROSA = re.compile(r"[│└├┌┐┘]|^\s*\*|^\s*-\s.*→")


def senza_commenti(blocco: str) -> str:
    """R.3: the block without the comments after `//`, `#` or `<-` (the structure that must be the same in both languages)."""
    return "\n".join(COMMENTO.sub("", riga).rstrip() for riga in blocco.splitlines())


def blocchi_diversi(blocchi_it: list[str], blocchi_en: list[str]) -> str | None:
    """R.3: the first difference between the fenced blocks of the two languages, or None (see the module docstring)."""
    if len(blocchi_it) != len(blocchi_en):
        return testi.messaggio("script.controlla_traduzione.block_count", ROOT,
                               n_it=len(blocchi_it), n_en=len(blocchi_en))
    for n, (b_it, b_en) in enumerate(zip(blocchi_it, blocchi_en), 1):
        righe_it, righe_en = senza_commenti(b_it).splitlines(), senza_commenti(b_en).splitlines()
        if len(righe_it) != len(righe_en):
            return testi.messaggio("script.controlla_traduzione.block_lines_count", ROOT,
                                   n=n, n_it=len(righe_it), n_en=len(righe_en))
        for r_it, r_en in zip(righe_it, righe_en):
            if r_it != r_en and not (IT.search(r_it) or IT_ALTRE.search(r_it) or IT_BLOCCHI.search(r_it) or PROSA.search(r_it)):
                return testi.messaggio("script.controlla_traduzione.block_line_diff", ROOT,
                                       n=n, riga_it=r_it, riga_en=r_en)
    return None


def righe_italiane(testo: str) -> list[str]:
    """R.3: the lines with at least 2 Italian function words and more than the English ones (translated text has none)."""
    out = []
    for riga in testo.splitlines():
        if riga.startswith("name:"):  # il nome di una skill è un identificatore
            continue
        prosa = CODICE.sub("", riga)  # il codice in linea (nomi, sezioni lette dagli script) non è testo da tradurre
        italiane = len(IT.findall(prosa)) + len(IT_ALTRE.findall(prosa))
        if italiane >= 2 and italiane > len(EN.findall(prosa)):
            out.append(riga.strip())
    return out


def separa(testo: str) -> tuple[str, list[str]]:
    """(il testo fuori dai blocchi recintati, il contenuto dei blocchi recintati in ordine)."""
    fuori: list[str] = []
    dentro: list[str] = []
    blocco: list[str] = []
    recinto = False
    for riga in testo.splitlines():
        if riga.startswith("```"):
            if recinto:
                dentro.append("\n".join(blocco))
                blocco = []
            recinto = not recinto
            continue
        (blocco if recinto else fuori).append(riga)
    if blocco:  # recinto non chiuso: le righe restano nel testo, non si perdono
        fuori.extend(blocco)
    return "\n".join(fuori), dentro


def _primo_diverso(a: list, b: list, cosa: str) -> str:
    """The line saying where two ordered lists part company (empty when they are equal)."""
    for n, (x, y) in enumerate(zip(a, b), 1):
        if x != y:
            return testi.messaggio("script.controlla_traduzione.list_first_diff", ROOT,
                                   cosa=cosa, n=n, x=x, y=y)
    return testi.messaggio("script.controlla_traduzione.list_length_diff", ROOT,
                           cosa=cosa, n_a=len(a), n_b=len(b))


def confronta(testo_it: str, testo_en: str) -> list[str]:
    """The problems that make the pair not match (empty = the pair corresponds)."""
    fuori_it, blocchi_it = separa(testo_it)
    fuori_en, blocchi_en = separa(testo_en)
    problemi = []

    titoli_it = [(len(m.group(1)), m.group(2)) for m in TITOLO.finditer(fuori_it)]
    titoli_en = [(len(m.group(1)), m.group(2)) for m in TITOLO.finditer(fuori_en)]
    if len(titoli_it) != len(titoli_en):
        problemi.append(testi.messaggio("script.controlla_traduzione.titles_count", ROOT,
                                        n_it=len(titoli_it), n_en=len(titoli_en)))
    else:
        for n, ((liv_it, _), (liv_en, _)) in enumerate(zip(titoli_it, titoli_en), 1):
            if liv_it != liv_en:
                problemi.append(testi.messaggio("script.controlla_traduzione.title_level", ROOT,
                                                n=n, liv_it=liv_it, liv_en=liv_en))

    sigle_it = [f"{a}.{b}" for a, b in SIGLA.findall(fuori_it)]
    sigle_en = [f"{a}.{b}" for a, b in SIGLA.findall(fuori_en)]
    if sigle_it != sigle_en:
        problemi.append(_primo_diverso(sigle_it, sigle_en,
                                       testi.messaggio("script.controlla_traduzione.label_ids", ROOT)))

    regole_it = REGOLA_IT.findall(fuori_it)
    regole_en = REGOLA_EN.findall(fuori_en)
    if regole_it != regole_en:
        problemi.append(_primo_diverso(regole_it, regole_en,
                                       testi.messaggio("script.controlla_traduzione.label_rule_numbers", ROOT)))

    codice_it = CODICE.findall(fuori_it)
    codice_en = CODICE.findall(fuori_en)
    if codice_it != codice_en:
        problemi.append(_primo_diverso(codice_it, codice_en,
                                       testi.messaggio("script.controlla_traduzione.label_inline_code", ROOT)))

    diverso = blocchi_diversi(blocchi_it, blocchi_en)
    if diverso:
        problemi.append(diverso)

    if italiano(fuori_en):
        problemi.append(testi.messaggio("script.controlla_traduzione.english_still_italian", ROOT))
    if len(titoli_it) == len(titoli_en):
        for (_, t_it), (_, t_en) in zip(titoli_it, titoli_en):
            if t_it == t_en and IT.search(t_en):
                problemi.append(testi.messaggio("script.controlla_traduzione.title_untranslated", ROOT, titolo=t_en))
    for riga in righe_italiane(fuori_en + "\n" + "\n".join(blocchi_en)):
        problemi.append(testi.messaggio("script.controlla_traduzione.italian_line", ROOT, riga=riga[:80]))
    return problemi


def coppie(radice: Path) -> list[tuple[Path, Path]]:
    """Ogni coppia del repository: il nucleo e i moduli, con la versione inglese accanto."""
    out = []
    moduli = sorted((radice / "_docs" / "metodo").glob("*/SKILL.md"))
    for principale in [radice / "AGENTS.md", *moduli]:
        if principale.is_file():  # R.5: `originali` says which of the two files is Italian
            rel = principale.relative_to(radice).as_posix()
            out.append((originali.percorso(radice, rel, "it"), originali.percorso(radice, rel, "en")))
    return out


def controlla(pairs: list[tuple[Path, Path]], mostra_nome) -> int:
    """Check each pair and print one line per problem; the ESITO line and the exit code."""
    problemi = 0
    for originale, inglese in pairs:
        nome = mostra_nome(originale)
        if not inglese.is_file():
            print(testi.messaggio("script.controlla_traduzione.missing_english", ROOT,
                                  nome=nome, file=inglese.name))
            problemi += 1
            continue
        trovati = confronta(originale.read_text(encoding="utf-8"), inglese.read_text(encoding="utf-8"))
        for p in trovati:
            print(testi.messaggio("script.controlla_traduzione.problem_line", ROOT, nome=nome, problema=p))
        problemi += len(trovati)
    if len(pairs) == 1 and problemi == 0:
        print(testi.messaggio("script.controlla_traduzione.esito_pair_ok", ROOT))
    else:
        print(testi.messaggio("script.controlla_traduzione.esito_summary", ROOT,
                              coppie=len(pairs), problemi=problemi))
    return 0 if problemi == 0 else 1


def main(argv: list[str]) -> int:
    """All pairs of the repository, or the one pair asked with --coppia."""
    sys.stdout.reconfigure(encoding="utf-8")
    if argv[:1] == ["--coppia"]:
        if len(argv) != 3:
            print(testi.messaggio("script.controlla_traduzione.usage_pair", ROOT))
            return 1
        originale, inglese = Path(argv[1]), Path(argv[2])
        mancanti = [str(p) for p in (originale, inglese) if not p.is_file()]
        if mancanti:
            print(testi.messaggio("script.controlla_traduzione.missing_files", ROOT, file=", ".join(mancanti)))
            print(testi.messaggio("script.controlla_traduzione.esito_one_problem", ROOT))
            return 1
        return controlla([(originale, inglese)], lambda p: p.name)
    if argv:
        print(testi.messaggio("script.controlla_traduzione.usage", ROOT))
        return 1
    return controlla(coppie(ROOT), lambda p: p.relative_to(ROOT).as_posix())


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
