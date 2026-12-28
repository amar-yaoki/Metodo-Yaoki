"""Impostazioni del Metodo di un progetto (Metodo Yaoki R04, punto N.14).

Ogni repository ha `.metodo/impostazioni.json`; ogni sessione, IA e script lo rilegge all'apertura. Il file contiene
solo scelte del pilota (mai segreti, mai stati dei lavori). Una voce mancante vale il valore predefinito di DEFAULTS.

NON SI POSSONO ALLENTARE (nucleo AGENTS.md §4, valgono sempre, qualunque cosa dica il file):
  · produzione: un solo comando di deploy, con la prova verde per quel commit e l'ok del pilota;
  · «verificato»: lo dichiara solo il pilota, mai una IA;
  · segreti: mai in repository, log, chat, documenti;
  · dati personali: mai tracciare persone senza consenso.
Una voce che prova ad allentarli (es. `verificato_da_ia`, `deploy_senza_prova`) è un errore, non un'impostazione.

Le voci: pilota, progetto, metafore (sì/no), personaggi (sì/no: il personaggio nel pannello), giro_veloce (sì/no: G.38, suite e2e locale prima di «provato»), prova_deploy (ci|locale: G.40, la CI verde sul commit esatto vale come prova del deploy), risposte (easy|dettagliate),
modalita (standard|severa: come le IA rispondono al pilota), aree (area → sì/no; escludere un'area
esclude le sue fasi dalla Rotta), manuale (percorso o link), lingua (it|en), tetto_spesa_eur_mese (≥ 0) con
consigli_risparmio (righe «Risparmio:»), ia_economica (punti meccanici a un'IA economica),
grande (sì/no: N.53, un progetto grande ha il Manuale tecnico, regola documentazione:2).

Uso:
    sh _infra/metodo/lancia.sh _infra/metodo/impostazioni.py [<repository>]    stampa le impostazioni in parole semplici (codice 1 se il file non è valido)
"""
import json
import sys
from pathlib import Path

FILE = Path(".metodo") / "impostazioni.json"
DEFAULTS = {
    "pilota": "", "progetto": "", "metafore": True, "personaggi": True, "giro_veloce": True, "prova_deploy": "ci", "risposte": "easy", "modalita": "standard",
    "aree": {}, "manuale": "", "lingua": "en", "tetto_spesa_eur_mese": 0, "consigli_risparmio": True,
    "ia_economica": True, "grande": False,
}
CHOICES = {"prova_deploy": ("ci", "locale"), "risposte": ("easy", "dettagliate"), "lingua": ("it", "en"), "modalita": ("standard", "severa")}
BOOLS = ("metafore", "personaggi", "giro_veloce", "consigli_risparmio", "ia_economica", "grande")
TEXTS = ("pilota", "progetto", "manuale")
NOT_LOOSENABLE = ("verificato_da_ia", "deploy_senza_prova", "segreti_nel_repo", "dati_personali_liberi")
ALONE = (ImportError, OSError, AttributeError, KeyError, ValueError)  # R.5: no dictionary next to the copy, or an older one


def _msg(key: str, **fields) -> str:
    """R.5: a line of the single dictionary; without testi.py next to the script the key with its data."""
    try:
        import testi
        return testi.messaggio(key, **fields)
    except ALONE:
        return f"{key}: {fields}"


def fixed_line(lingua: str) -> str:
    """What the settings can never loosen, in the language of the summary."""
    try:
        import testi
        return testi.t("script.impostazioni.fixed_line", lingua)
    except ALONE:
        return ", ".join(NOT_LOOSENABLE)


class ImpostazioniError(ValueError):
    """Impostazioni non valide: il messaggio dice il nome della voce."""


def defaults() -> dict:
    """A copy of the declared default values."""
    return json.loads(json.dumps(DEFAULTS))


def path_of(repo: Path) -> Path:
    """Where the settings file of a repository lives."""
    return Path(repo) / FILE


def exists(repo: Path) -> bool:
    """True when the repository has a settings file."""
    return path_of(repo).is_file()


def validate(values: dict) -> dict:
    """Defaults + values, checked; raises ImpostazioniError naming the entry that is wrong."""
    if not isinstance(values, dict):
        raise ImpostazioniError(_msg("script.impostazioni.not_object"))
    for key in values:
        if key in NOT_LOOSENABLE:
            raise ImpostazioniError(_msg("script.impostazioni.not_loosenable", name=key))
        if key not in DEFAULTS:
            raise ImpostazioniError(_msg("script.impostazioni.unknown", name=key, names=", ".join(DEFAULTS)))
    out = {**defaults(), **values}
    for key in BOOLS:
        if not isinstance(out[key], bool):
            raise ImpostazioniError(_msg("script.impostazioni.not_bool", name=key))
    for key in TEXTS:
        if not isinstance(out[key], str):
            raise ImpostazioniError(_msg("script.impostazioni.not_text", name=key))
    for key, allowed in CHOICES.items():
        if out[key] not in allowed:
            raise ImpostazioniError(_msg("script.impostazioni.not_choice", name=key, first=allowed[0], second=allowed[1], given=repr(out[key])))
    if not isinstance(out["aree"], dict) or not all(isinstance(v, bool) for v in out["aree"].values()):
        raise ImpostazioniError(_msg("script.impostazioni.bad_areas"))
    cap = out["tetto_spesa_eur_mese"]
    if isinstance(cap, bool) or not isinstance(cap, (int, float)) or cap < 0:
        raise ImpostazioniError(_msg("script.impostazioni.bad_cap"))
    return out


def load(repo: Path) -> dict:
    """The settings of a repository (defaults when there is no file); ImpostazioniError when the file is wrong."""
    f = path_of(repo)
    if not f.is_file():
        return defaults()
    try:
        values = json.loads(f.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ImpostazioniError(_msg("script.impostazioni.bad_json", file=FILE.as_posix(), error=exc.msg)) from exc
    return validate(values)


def save(repo: Path, values: dict) -> Path:
    """Validate and write the settings file (only the pilot's choices); returns its path."""
    checked = validate(values)
    f = path_of(repo)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(checked, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    return f


def parse_assignment(text: str) -> tuple[str, object]:
    """`chiave=valore` from the command line → (key, typed value); sì/no and numbers are converted."""
    key, sep, raw = text.partition("=")
    if not sep or not key:
        raise ImpostazioniError(_msg("script.impostazioni.bad_assignment", text=text))
    key, raw = key.strip(), raw.strip()
    if key in BOOLS or key in NOT_LOOSENABLE:
        low = raw.lower()
        return key, True if low in ("si", "sì", "true", "1", "yes") else False if low in ("no", "false", "0") else raw
    if key == "tetto_spesa_eur_mese":
        try:
            return key, float(raw) if "." in raw else int(raw)
        except ValueError:
            return key, raw
    return key, raw


# N.30: le parole inglesi del riassunto (stesse voci e stessi valori); una lingua diversa da «en» resta italiana.
EN = {
    "Pilota": "Pilot", "Progetto": "Project", "Metafore": "Metaphors", "Personaggi": "Characters", "Giro veloce per il codice": "Fast run for code", "Prova del deploy": "Deploy proof",
    "CI di GitHub": "GitHub CI", "giro locale": "local run", "locale": "local",
    "Risposte": "Answers", "Modalità": "Mode",
    "Aree e fasi": "Areas and phases", "Manuale": "Manual", "Lingua": "Language", "Tetto di spesa": "Spending cap",
    "IA economica": "Cheaper AI", "da impostare": "to be set", "sì": "yes", "no": "no", "brevi (Easy)": "short (Easy)",
    "dettagliate": "detailed", "tutte incluse": "all included", "incluse:": "included:", "nessuna": "none",
    "escluse:": "excluded:", "italiano": "Italian", "inglese": "English", "nessun tetto": "no cap",
    "€ al mese": "€ per month", "consigli «Risparmio:»": "saving hints",
    "(per i punti meccanici)": "(for mechanical points)", "Progetto grande": "Large project",
    "(con il Manuale tecnico)": "(with the technical manual)", "severa": "strict",
}


# N.46: the area keys stay as they are in the file (`qualita`), the pilot reads the name in his language
AREE = {"qualita": ("qualità", "quality"), "codice": ("qualità del codice", "code quality"), "sicurezza": ("sicurezza", "security"),
        "ux": ("UX", "UX"), "seo": ("SEO", "SEO"), "test": ("test", "tests"), "documentazione": ("documentazione", "documentation"),
        "operazioni": ("operazioni", "operations"), "processo": ("processo", "process")}


def nome_area(area: str, lingua: str = "it") -> str:
    """The name of an area in the language (`en` English, anything else Italian); an unknown area keeps its key."""
    if area not in AREE:
        return area
    return AREE[area][1] if lingua == "en" else AREE[area][0]


def parola(testo: str, lingua: str = "it") -> str:
    """A word of the summary in the language: English from `EN` when `lingua` is `en`, the Italian word otherwise."""
    return EN.get(testo, testo) if lingua == "en" else testo


def summary_easy(values: dict, lingua: str = "it") -> list[tuple[str, str]]:
    """The entries as (label, plain words) rows; `lingua="en"` gives the English words, any other value the Italian ones."""

    def tr(testo: str) -> str:
        """The English word when the language is English, the Italian one otherwise."""
        return parola(testo, lingua)

    yes = lambda b: tr("sì") if b else tr("no")  # noqa: E731
    on = [nome_area(a, lingua) for a, v in values["aree"].items() if v]
    off = [nome_area(a, lingua) for a, v in values["aree"].items() if not v]
    if not values["aree"]:
        areas = tr("tutte incluse")
    else:
        areas = tr("incluse:") + f" {', '.join(on) or tr('nessuna')}"
        areas += f" · {tr('escluse:')} {', '.join(off)}" if off else ""
    cap = values["tetto_spesa_eur_mese"]
    spesa = (f"{cap:g} " + tr("€ al mese") if cap else tr("nessun tetto"))
    spesa += f" · {tr('consigli «Risparmio:»')} {yes(values['consigli_risparmio'])}"
    return [
        (tr("Pilota"), values["pilota"] or tr("da impostare")),
        (tr("Progetto"), values["progetto"] or tr("da impostare")),
        (tr("Metafore"), yes(values["metafore"])),
        (tr("Personaggi"), yes(values["personaggi"])),
        (tr("Giro veloce per il codice"), yes(values["giro_veloce"])),
        (tr("Prova del deploy"), tr("CI di GitHub") if values.get("prova_deploy", "ci") == "ci" else tr("giro locale")),
        (tr("Risposte"), tr("brevi (Easy)") if values["risposte"] == "easy" else tr("dettagliate")),
        (tr("Modalità"), tr(values["modalita"])),
        (tr("Aree e fasi"), areas),
        (tr("Manuale"), values["manuale"] or tr("da impostare")),
        (tr("Lingua"), tr("italiano") if values["lingua"] == "it" else tr("inglese")),
        (tr("Tetto di spesa"), spesa),
        (tr("IA economica"), f"{yes(values['ia_economica'])} {tr('(per i punti meccanici)')}"),
        (tr("Progetto grande"), f"{yes(values.get('grande', False))} {tr('(con il Manuale tecnico)')}"),
    ]


def main(argv: list[str]) -> int:
    """Print the settings of a repository in plain words."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    repo = Path(argv[0]) if argv else Path.cwd()
    try:
        values = load(repo)
    except ImpostazioniError as exc:
        print(_msg("script.impostazioni.not_valid", error=exc))
        return 1
    print(_msg("script.impostazioni.title") if exists(repo) else _msg("script.impostazioni.title_no_file"))
    for label, text in summary_easy(values, values["lingua"]):  # N.49: the rows follow the language
        print(f"  {label}: {text}")
    print(fixed_line(values["lingua"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
