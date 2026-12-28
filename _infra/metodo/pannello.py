"""Pannello del Metodo (Metodo Yaoki R04, punto N.16).

Le tre cose che `myaoki.py` fa da riga di comando — impostazioni, pagella, allineamento — in una pagina locale, per il
pilota che non è un programmatore. Il pannello NON riscrive la logica: chiama le funzioni che ci sono già
(`myaoki.apply_settings`, `myaoki.pagella`, `myaoki.show_pagella`, `myaoki.report`, `myaoki.allinea`) e mostra il loro
testo così com'è.

Sicurezza (obbligatoria, N.16):
  · il server ascolta solo su `127.0.0.1`, su una porta libera scelta dal sistema;
  · all'avvio un segreto casuale (`secrets.token_urlsafe`) finisce nell'indirizzo aperto nel browser; ogni richiesta senza
    quel segreto è rifiutata con 403 (confronto con `secrets.compare_digest`), comprese tutte le scritture (POST);
  · nessun comando di shell e nessun dato della pagina passato a una shell; nessun commit; nessuna richiesta verso
    internet: la pagina non carica niente da fuori e il server risponde solo a questo computer;
  · si ferma con Ctrl+C nella finestra del terminale.

Negli errori (403/404) e nello stile: `_infra/metodo/stile/yaoki.css`, lo stile del Metodo, messo dentro la pagina.

N.16 giro 2, quarta scheda «Il Metodo»: istruzioni (la docstring di `myaoki.py` fino a «Uso» e il blocco «Uso»), il link al
manuale (`/manuale`, servito solo se è un file dentro la radice del Metodo) e l'elenco dei comandi e delle skill di
`.claude/`; tutto letto dai file del Metodo a ogni apertura, mai scritto a mano nella pagina.

N.27: la pagella non si rifà a ogni apertura. La scheda mostra l'ultima salvata con data, ora e durata (un file JSON nella
cartella temporanea di sistema, `<temporanea>/metodo-yaoki/pagella-<nome-progetto>.json`: fuori dal repository del progetto e
dal Metodo, così nessuno dei due si tocca) e il pulsante «Ricalcola»; il ricalcolo gira in un thread e una pagina di stato
(/stato) dice la fase vera (i nomi di `PAGELLA_STEPS` in `myaoki.py`, dati da `pagella(avanzamento=...)`) e da quanto tempo,
aggiornandosi da sola ogni secondo; finita, porta alla scheda «Pagella» con il risultato e la sua data. Una pagella alla
volta: un secondo clic non ne avvia un'altra.

N.30: i testi del pannello stanno in `pannello_testi.json` (chiavi in inglese, ogni voce con `it` e `en`) e si scelgono
con la voce `lingua` delle impostazioni del progetto (`it` | `en`); con `it`, lingua sconosciuta o impostazioni non valide
la pagina è quella di sempre. R.5: anche istruzioni e uso (`myaoki.HELP_EN`), descrizioni di comandi e skill (i documenti
inglesi, trovati da `originali.py`) e le scelte delle impostazioni si leggono nella lingua; i valori salvati non cambiano.

N.33: il personaggio (disegnato solo se il file `stile/personaggio.svg` c'è) sta nel pannello accanto ai messaggi — felice all'accoglienza, a impostazioni
salvate e allineamento scritto; pensa nella pagella in corso; sorpresa a pagella mai calcolata; si scusa negli errori
gentili (impostazioni non valide, pagella fermata, 403/404). Lo sprite `stile/personaggio.svg` sta dentro la pagina, il
disegno è decorativo (`aria-hidden`) e la parola resta sempre accanto; niente personaggio dentro il testo della pagella,
dell'allineamento o le liste. La versione felice (`stile/personaggio-felice.svg`) è la favicon, dentro l'indirizzo; la voce
`personaggi` (sì/no) lo spegne (l'icona della scheda resta).

Solo libreria standard: `http.server`, `webbrowser`, `json`, `secrets`, `mimetypes`, `re`, `tempfile`, `threading`, `time`.

Uso (lo lancia `myaoki.py --pannello`):
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --pannello
"""
import html
import io
import json
import mimetypes
import re
import secrets
import sys
import tempfile
import threading
import time
import webbrowser
from contextlib import redirect_stdout
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

import disinstalla
import impostazioni
import myaoki
import originali
import pezzi_comuni
import testi as testi_metodo  # N.32: il dizionario unico IT/EN del Metodo

HOST = "127.0.0.1"
PAGE = Path(__file__).with_name("pannello.html")
STILE = Path(__file__).with_name("stile") / "yaoki.css"
STILE_PANNELLO = Path(__file__).with_name("stile") / "pannello.css"  # N.46–N.48: the classes of the panel only
PERSONAGGIO = Path(__file__).with_name("stile") / "personaggio.svg"  # N.33: lo sprite con le quattro espressioni
ICONA = Path(__file__).with_name("stile") / "personaggio-felice.svg"  # N.33: la versione felice, favicon e README
METODO = Path(__file__).resolve().parents[2]  # la radice del Metodo: due cartelle sopra questo file
MAX_BODY = 64 * 1024  # a form of this page is small: more than this is not the pilot
# N.32: i testi del pannello sono le voci `panel.` del dizionario unico del Metodo (`stile/testi.json`).


def cache_dir() -> Path:
    """Where the panel keeps the last report card of each project: the system temporary folder, never a repository."""
    return Path(tempfile.gettempdir()) / "metodo-yaoki"


CACHE_DIR = cache_dir()

LABELS = {"pilota": "label_pilot", "progetto": "label_project", "metafore": "label_metaphors",
          "personaggi": "label_characters", "giro_veloce": "label_fast_run", "prova_deploy": "label_prova_deploy",
          "risposte": "label_answers", "modalita": "label_modalita", "aree": "label_areas", "manuale": "label_manual",
          "lingua": "label_language", "tetto_spesa_eur_mese": "label_cap", "consigli_risparmio": "label_savings",
          "ia_economica": "label_economical_ia", "grande": "label_big_project"}
# N.47: the explanation of every entry, opened by its (i); the long explanations of G.37 and G.40 live in their (i)
HELP = {"pilota": ("help_pilot",), "progetto": ("help_project",), "metafore": ("help_metaphors",),
        "personaggi": ("help_characters",), "giro_veloce": ("help_fast_run", "help_light_run"),
        "prova_deploy": ("help_prova_deploy",), "risposte": ("help_answers",), "modalita": ("help_modalita",),
        "aree": ("help_area",), "manuale": ("help_manual",), "lingua": ("help_language",),
        "tetto_spesa_eur_mese": ("help_cap",), "consigli_risparmio": ("help_savings",),
        "ia_economica": ("help_economical_ia",), "grande": ("help_big_project",)}
# N.47: a change of one of these entries is saved only after the pilot confirms it (approved by the pilot 21/11)
CRITICHE = ("prova_deploy", "giro_veloce", "aree", "tetto_spesa_eur_mese")
# N.48: the entries of the «Base» section, always open, in this order (il pilota 21/11); the others stay in «Avanzate»
BASE = ("pilota", "progetto", "lingua", "risposte", "metafore", "personaggi")

# N.30: i nomi delle fasi della pagella in inglese, nello stesso ordine di `myaoki.PAGELLA_STEPS` (R.5: tutti e due dal dizionario).
PAGELLA_STEPS_EN = tuple(testi_metodo.t(k, "en") for k in myaoki.PAGELLA_KEYS)


def t(chiave: str, lingua: str = "it") -> str:
    """Il testo della chiave nella lingua chiesta: italiano se la lingua non c'è; chiave assente = errore (N.32)."""
    return testi_metodo.t(chiave if "." in chiave else f"panel.{chiave}", lingua)


def testi(lingua: str = "it") -> dict[str, str]:
    """Tutti i testi del pannello in una lingua: le chiavi sono quelle del modello `pannello.html` (senza `panel.`)."""
    return {chiave.split(".", 1)[1]: testo for chiave, testo in testi_metodo.gruppo("panel", lingua).items()}


def lingua_di(values: dict) -> str:
    """La lingua dei testi: `it` solo se le impostazioni la chiedono, inglese in ogni altro caso (anche non valido, N.49)."""
    return "it" if values.get("lingua") == "it" else "en"  # N.49: English unless the settings ask for Italian


def style_css() -> str:
    """Lo stile del Metodo dal suo file, senza il commento di provenienza: la pagina non nomina altri progetti."""
    text = STILE.read_text(encoding="utf-8")
    head, sep, body = text.partition("*/")
    comune = (body if sep and head.lstrip().startswith("/*") else text).strip() + "\n"
    # N.46–N.48: then the classes of the panel only, from their own file (the Piano does not carry them)
    return comune + STILE_PANNELLO.read_text(encoding="utf-8").partition("*/")[2].strip() + "\n"


def personaggio_disegno() -> str:
    """Lo sprite del personaggio da mettere dentro la pagina (N.33): le quattro espressioni, nascosto (non occupa spazio),
    senza dichiarazione XML, senza commento (il commento del file nomina un altro progetto) e senza indirizzi, così la
    pagina non carica niente da fuori."""
    try:
        testo = PERSONAGGIO.read_text(encoding="utf-8")
    except OSError:
        return ""
    testo = re.sub(r"<!--.*?-->", "", testo, flags=re.S)
    testo = re.sub(r"<\?xml[^>]*\?>\s*", "", testo, count=1)
    testo = testo.replace(' xmlns="http://www.w3.org/2000/svg"', "")
    return testo.replace("<svg ", '<svg style="display:none" ', 1).strip()


def favicon() -> str:
    """La favicon del Metodo (N.33): la versione felice del personaggio dentro l'indirizzo, nessun file da fuori."""
    try:
        svg = ICONA.read_text(encoding="utf-8")
    except OSError:
        return ""
    svg = re.sub(r"<!--.*?-->", "", svg, flags=re.S)  # il commento del file nella favicon non serve
    svg = re.sub(r">\s+<", "><", svg).strip()
    encoded = quote(svg, safe="")
    return f'<link rel="icon" href="data:image/svg+xml,{encoded}">'


def personaggio(espressione: str, values: dict) -> str:
    """Il personaggio in una delle quattro espressioni (`happy`, `think`, `surprised`, `sorry`), decorativo: la parola che
    spiega il messaggio sta fuori dal disegno. Con `personaggi` no non compare (l'icona della scheda resta)."""
    if not values.get("personaggi", True) or not PERSONAGGIO.is_file():  # N.35: senza il file del disegno, nessun personaggio
        return ""
    nome = html.escape(espressione, quote=True)
    return (f'<svg class="y-char" viewBox="0 0 120 120" aria-hidden="true" focusable="false">'
            f'<use href="#personaggio-{nome}"></use></svg>')


def messaggio(espressione: str, testo: str, values: dict) -> str:
    """Un messaggio del pannello con il personaggio accanto (N.33): il disegno fuori dal blocco del testo, la parola dentro."""
    disegno = personaggio(espressione, values)
    if not disegno:
        return testo
    return f'<div class="y-msg">{disegno}\n<div>{testo}</div></div>'


def marchio(metodo: Path) -> str:
    """N.46: «Metodo Yaoki» e la sua revisione, letta dalla terza riga di `AGENTS.md` del Metodo (mai scritta qui);
    senza il file o senza la revisione resta il nome soltanto."""
    try:
        testo = (metodo / "AGENTS.md").read_text(encoding="utf-8")
    except OSError:
        return "Metodo Yaoki"
    trovata = re.search(r"Metodo Yaoki (R\d+)", testo)
    return f"Metodo Yaoki {trovata.group(1)}" if trovata else "Metodo Yaoki"


def lingue_html(lingua: str) -> str:
    """N.46: i due pulsanti della lingua in testa; quello della lingua attiva è segnato (`aria-pressed`)."""
    return "".join(f'<button class="y-btn y-btn--secondary y-btn--sm" type="submit" name="lingua" value="{codice}" '
                   f'aria-pressed="{"true" if codice == lingua else "false"}">{codice.upper()}</button>'
                   for codice in ("it", "en"))


def instructions(lingua: str = "it") -> tuple[str, str]:
    """(istruzioni, uso) di `myaoki.py`: le prime righe fino a «Uso» e il blocco «Uso», dalla docstring o dal testo inglese."""
    text, titolo = (myaoki.HELP_EN, "Usage") if lingua == "en" else (myaoki.__doc__ or "", "Uso")
    head, sep, uso = text.strip().partition(f"\n{titolo}")
    return head.strip(), (titolo + uso).strip() if sep else ""


def description(f: Path) -> str:
    """La riga «description:» in testa a un file di comando o di skill (vuota se non c'è)."""
    try:
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines()[:20]:
            if line.strip().lower().startswith("description:"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return ""


def description_in(metodo: Path, rel: str, f: Path, lingua: str) -> str:
    """R.5: la descrizione dal documento `rel` nella lingua; se quel documento non c'è, quella di `f`."""
    return description(originali.percorso(metodo, rel, lingua)) or description(f) or t("no_description", lingua)


def commands_html(metodo: Path, lingua: str = "it") -> str:
    """I comandi di Claude della radice del Metodo: `/nome` e la riga `description:`."""
    files = sorted((metodo / ".claude" / "commands").glob("*.md"))
    if not files:
        return f'<li class="y-muted">{t("commands_empty", lingua)}</li>'
    return "\n".join(f'<li><code>/{html.escape(f.stem)}</code> — '
                     f'{html.escape(description_in(metodo, f".claude/commands/{f.name}", f, lingua))}</li>'
                     for f in files)


def skills_html(metodo: Path, lingua: str = "it") -> str:
    """Le skill della radice del Metodo: nome della cartella e riga `description:`."""
    files = sorted((metodo / ".claude" / "skills").glob("*/SKILL.md"))
    if not files:
        return f'<li class="y-muted">{t("skills_empty", lingua)}</li>'
    return "\n".join(f'<li><code>{html.escape(f.parent.name)}</code> — '
                     f'{html.escape(description_in(metodo, f"_docs/metodo/{f.parent.name}/SKILL.md", f, lingua))}</li>'
                     for f in files)


def manual_state(metodo: Path) -> tuple[str, str]:
    """(tipo, voce) del manuale del Metodo: «mancante», «esterno» (https), «rotto» (fuori dalla radice o non c'è) o «file»."""
    f = metodo / impostazioni.FILE
    try:
        manual = impostazioni.load(metodo).get("manuale", "") if f.is_file() else ""
    except impostazioni.ImpostazioniError:
        manual = ""
    if not manual:
        return "mancante", ""
    if re.match(r"^https?://", str(manual)):
        return "esterno", str(manual)
    p = (metodo / str(manual)).resolve()
    if not p.is_file() or not p.is_relative_to(metodo.resolve()):
        return "rotto", str(manual)
    return "file", str(manual)


def manual_html(metodo: Path, token: str, lingua: str = "it") -> str:
    """Il link al manuale del Metodo, o la riga che dice perché il pannello non lo serve."""
    kind, value = manual_state(metodo)
    if kind == "file":
        return f'<a href="/manuale?t={html.escape(token, quote=True)}">{html.escape(value)}</a>'
    if kind == "esterno":
        return (f'<a href="{html.escape(value, quote=True)}" target="_blank" rel="noopener">{html.escape(value)}</a> '
                + t("manual_new_tab", lingua))
    if kind == "rotto":
        return t("manual_broken", lingua).format(percorso=html.escape(value))
    return t("manual_missing", lingua)


def error_page(title: str, text: str, lingua: str = "it", personaggi: bool = True) -> str:
    """A small page with the style of the Metodo (no data from the request); the character sorry when it is on (N.33)."""
    corpo = messaggio("sorry", f"<h1>{html.escape(title)}</h1><p>{html.escape(text)}</p>", {"personaggi": personaggi})
    sprite = personaggio_disegno() if personaggi else ""
    return (f'<!DOCTYPE html><html lang="{lingua}"><head><meta charset="utf-8"><meta name="color-scheme" content="light dark">'
            f"{favicon()}<title>{html.escape(title)}</title><style>\n{style_css()}</style></head><body>{sprite}"
            f'<div class="y-page"><section class="y-card">{corpo}</section></div></body></html>')


def forbidden(lingua: str = "it", personaggi: bool = True) -> str:
    """The page of a request without the secret (never says which secret is right)."""
    return error_page(t("forbidden_title", lingua), t("forbidden_text", lingua), lingua, personaggi)


def forbidden_404(lingua: str = "it", personaggi: bool = True) -> str:
    """The page of an address the panel does not serve."""
    return error_page(t("notfound_title", lingua), t("notfound_text", lingua), lingua, personaggi)


def fill(template: str, values: dict) -> str:
    """Replace the {{placeholders}} of the page with already escaped text."""
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template


def rows_html(rows: list[tuple[str, str]]) -> str:
    """The settings as a list, the same rows `summary_easy` gives the Piano."""
    return "\n".join(f"<li><strong>{html.escape(a)}:</strong> {html.escape(str(b))}</li>" for a, b in rows)


def field_html(key: str, values: dict, lingua: str = "it") -> str:
    """One field of the settings form, with the kind of control that belongs to the entry (sì/no, scelta, testo)."""
    etichetta = LABELS.get(key)
    label = html.escape(t(etichetta, lingua) if etichetta else key)
    name = html.escape(key, quote=True)
    if isinstance(values[key], bool):
        on = " selected" if values[key] else ""
        off = "" if values[key] else " selected"
        control = (f'<select class="y-input" name="{name}"><option value="sì"{on}>{t("yes", lingua)}</option>'
                   f'<option value="no"{off}>{t("no", lingua)}</option></select>')
    elif key in impostazioni.CHOICES:
        options = "".join(f'<option value="{html.escape(c, quote=True)}"'
                          f'{" selected" if values[key] == c else ""}>{html.escape(impostazioni.parola(c, lingua))}</option>'
                          for c in impostazioni.CHOICES[key])
        control = f'<select class="y-input" name="{name}">{options}</select>'
    else:
        control = f'<input class="y-input" type="text" name="{name}" value="{html.escape(str(values[key]), quote=True)}">'
    # G.37 and G.40: the light run and the deploy proof are explained in the (i) of their entry (N.47)
    return label_row(key, name, label, lingua) + f"\n{control}</div>"


def info_html(key: str, label: str, lingua: str = "it") -> str:
    """N.47: the (i) next to the name of an entry; it opens the explanation below it (keyboard and touch, no script).
    `label` is already escaped."""
    testo = "".join(f'<p class="y-muted">{html.escape(t(chiave, lingua))}</p>' for chiave in HELP[key])
    nome = html.escape(t("info_label", lingua), quote=True)
    return (f'<details class="y-info"><summary class="y-info__i" aria-label="{nome}: {label}">i</summary>'
            f'<div class="y-info__pop">{testo}</div></details>')


def label_row(key: str, name: str, label: str, lingua: str = "it") -> str:
    """N.47: the opening of a field: its name and its (i) on one row (`name` and `label` already escaped).
    N.48: a critical entry carries the word «critica» next to its name (never the colour alone)."""
    tag = f'<span class="y-tag-critica">{html.escape(t("tag_critical", lingua))}</span>' if key in CRITICHE else ""
    return (f'<div class="y-field"><div class="y-label-row"><label class="y-label" for="{name}">{label}</label>'
            f'{tag}{info_html(key, label, lingua)}</div>')


def value_text(key: str, value, lingua: str = "it") -> str:
    """N.47: a value of an entry in plain words, for the list «entry: from → to» of a critical change."""
    if isinstance(value, bool):
        return t("yes" if value else "no", lingua)
    if key == "prova_deploy":
        return impostazioni.parola("CI di GitHub" if value == "ci" else "giro locale", lingua)
    if key == "tetto_spesa_eur_mese":
        return (f"{value:g} " + impostazioni.parola("€ al mese", lingua)) if value else impostazioni.parola("nessun tetto", lingua)
    return str(value)


def critical_changes(now: dict, new: dict, lingua: str = "it") -> list[tuple[str, str, str]]:
    """N.47: the critical entries that `new` changes, as (entry, from, to) in plain words; areas one by one."""
    out = []
    for key in CRITICHE:
        if key == "aree":
            for area in dict.fromkeys([*now["aree"], *new["aree"]]):
                da, a = now["aree"].get(area, True), new["aree"].get(area, True)
                if da != a:
                    out.append((f'{t("area", lingua)}: {impostazioni.nome_area(area, lingua)}',
                                value_text(key, da, lingua), value_text(key, a, lingua)))
        elif now[key] != new[key]:
            out.append((t(LABELS[key], lingua), value_text(key, now[key], lingua), value_text(key, new[key], lingua)))
    return out


def confirm_html(changes: list[tuple[str, str, str]], fields: dict, token: str, lingua: str = "it") -> str:
    """N.47: the list of the critical changes and the form that sends the same fields again with `conferma=sì`."""
    righe = "".join(f"<li><strong>{html.escape(voce)}:</strong> {html.escape(da)} → {html.escape(a)}</li>"
                    for voce, da, a in changes)
    nascosti = "".join(f'<input type="hidden" name="{html.escape(k, quote=True)}" value="{html.escape(v, quote=True)}">'
                       for k, v in fields.items() if k != "conferma")
    token = html.escape(token, quote=True)
    return (f'<p>{html.escape(t("confirm_critical", lingua))}</p><ul class="y-list">{righe}</ul>'
            f'<form method="post" action="/imposta?t={token}">{nascosti}'
            f'<input type="hidden" name="conferma" value="sì">'
            f'<button class="y-btn" type="submit">{html.escape(t("button_confirm_critical", lingua))}</button> '
            f'<a class="y-btn y-btn--secondary" href="/?t={token}">{html.escape(t("button_cancel", lingua))}</a></form>')


def fields_html(values: dict, lingua: str = "it", sezione: str | None = None) -> str:
    """Every entry of the settings (one field each) plus one field per area that is already in the file.
    N.48: `sezione` «base» gives only the entries of BASE (in that order), «avanzate» all the others and the areas;
    without it, every field, Base first."""
    altre = [key for key in impostazioni.DEFAULTS if key not in BASE and key != "aree"]
    chiavi = {"base": list(BASE), "avanzate": altre}.get(sezione, [*BASE, *altre])
    out = [field_html(key, values, lingua) for key in chiavi]
    if sezione == "base":
        return "\n".join(out)
    for area, on in values["aree"].items():
        name = html.escape(f"aree.{area}", quote=True)
        yes = " selected" if on else ""
        no = "" if on else " selected"
        label = f'{t("area", lingua)}: {html.escape(impostazioni.nome_area(area, lingua))}'
        out.append(label_row("aree", name, label, lingua) + "\n"
                   f'<select class="y-input" name="{name}"><option value="sì"{yes}>{t("yes", lingua)}</option>'
                   f'<option value="no"{no}>{t("no", lingua)}</option></select></div>')
    return "\n".join(out)


def captured(fn, *args, lingua: str = "it", **kwargs) -> str:
    """The text a command-line function prints, reused as it is (the panel does not rewrite the logic)."""
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = fn(*args, **kwargs)
    text = buf.getvalue()
    return text if code in (None, 0) else text + "\n" + t("exit_code", lingua).format(codice=code)


class Pannello:
    """The panel of one folder: the local server, its secret, and the calls to `myaoki.py`."""

    def __init__(self, folder: Path, port: int = 0):
        self.folder = Path(folder).resolve()
        self.repo = myaoki.find_repo(self.folder)
        self.secret = secrets.token_urlsafe(16)
        self.httpd = ThreadingHTTPServer((HOST, port), _Handler)
        self.httpd.app = self
        self.httpd.daemon_threads = True
        self.thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._job: dict | None = None  # la pagella in corso (o l'ultima): fase in corso, inizio, fine, errore

    @property
    def address(self) -> str:
        """Where the server listens: always 127.0.0.1, never all the network cards."""
        return self.httpd.server_address[0]

    @property
    def port(self) -> int:
        """The port the system gave us (0 asked for a free one)."""
        return self.httpd.server_address[1]

    @property
    def base(self) -> str:
        """The address without the secret."""
        return f"http://{self.address}:{self.port}"

    def url(self) -> str:
        """The address to open in the browser: it carries the secret of this run."""
        return f"{self.base}/?t={self.secret}"

    def allowed(self, query: str) -> bool:
        """True only for a request that carries the secret of this run."""
        return secrets.compare_digest(parse_qs(query).get("t", [""])[0], self.secret)

    def start(self) -> "Pannello":
        """Serve in a thread (tests use this; the pilot goes through `main`)."""
        self.thread = threading.Thread(target=self.httpd.serve_forever, name="pannello", daemon=True)
        self.thread.start()
        return self

    def wait(self) -> None:
        """Block until the server stops (Ctrl+C interrupts this in `main`)."""
        if self.thread is not None:
            self.thread.join()

    def stop(self) -> None:
        """Stop the server and free the port."""
        if self.thread is None:
            self.httpd.server_close()
            return
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=10)

    def settings(self) -> tuple[dict, str]:
        """The settings to show (defaults if the file is wrong) and the message of the file, if it is not valid."""
        try:
            return impostazioni.load(self.repo), ""
        except impostazioni.ImpostazioniError as exc:
            return impostazioni.defaults(), str(exc)

    def lingua(self) -> str:
        """La lingua dei testi del pannello: quella delle impostazioni, inglese se manca o non è valida (N.49)."""
        return lingua_di(self.settings()[0])

    def personaggi(self) -> bool:
        """La voce `personaggi` (N.33): con `no` il pannello non disegna il personaggio; l'icona della scheda resta."""
        return bool(self.settings()[0].get("personaggi", True))

    def render(self, esito: str = "", scheda: str = "", espressione: str = "", conferma: str = "") -> str:
        """The page: the four tabs, the result of the last action, the last report card, the secret of this run in the forms.
        `espressione` is the character next to the result (happy by default, sorry when the settings are refused);
        `conferma` is the ready HTML of a critical change waiting for the pilot (N.47)."""
        values, error = self.settings()
        lingua = lingua_di(values)
        if not espressione:
            espressione = "sorry" if error else "happy"
        shown = ""
        if error:
            shown += messaggio("sorry", f'<p class="errore">{html.escape(t("settings_invalid", lingua).format(errore=error))}</p>',
                               values)
        if conferma:
            shown += messaggio("think", conferma, values)
        elif esito:
            shown += messaggio(espressione, f"<pre class=\"y-pre\">{html.escape(esito)}</pre>", values)
        elif scheda == "pagella":
            shown += messaggio("happy", f'<p class="y-muted">{t("pagella_last_note", lingua)}</p>', values)
        else:
            shown += messaggio("happy", f'<p class="y-muted">{t("choose_tab", lingua)}</p>', values)
        istruzioni, uso = instructions(lingua)
        pagina = fill(PAGE.read_text(encoding="utf-8"), {
            **testi(lingua),
            "lang": lingua,
            "stile": style_css(),
            "token": html.escape(self.secret, quote=True),
            "nome": html.escape(values["progetto"] or self.folder.name),
            "cartella": html.escape(self.folder.as_posix()),
            "righe": rows_html(impostazioni.summary_easy(values, lingua)),
            "marchio": html.escape(marchio(METODO)),
            "lingue": lingue_html(lingua),
            "campi": fields_html(values, lingua, sezione="base"),
            "campi_avanzate": fields_html(values, lingua, sezione="avanzate"),
            "esito": shown,
            "pagella": self.pagella_state(lingua),
            "scheda_pagella": " checked" if scheda == "pagella" else "",
            "istruzioni": html.escape(istruzioni),
            "uso": html.escape(uso),
            "manuale": manual_html(METODO, self.secret, lingua),
            "comandi": commands_html(METODO, lingua),
            "skill": skills_html(METODO, lingua),
            "indirizzo": html.escape(self.base),
            "footer": t("footer", lingua).format(indirizzo=html.escape(self.base)),
        })
        # N.33: il personaggio dentro la pagina, la sua icona e l'intestazione (le tre cose che dipendono dalle impostazioni)
        return (pagina.replace("<!--personaggio:sprite-->", personaggio_disegno() if values.get("personaggi", True) else "")
                .replace("<!--personaggio:head-->", personaggio("happy", values))
                .replace("<!--favicon-->", favicon()))

    def manual(self) -> tuple[int, bytes, str]:
        """The manual of the Metodo as a file: only inside its root, only if it exists (404 otherwise)."""
        kind, value = manual_state(METODO)
        if kind != "file":
            return 404, b"", "text/plain; charset=utf-8"
        p = (METODO / value).resolve()
        return 200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream"

    def save_settings(self, fields: dict) -> tuple[int, str]:
        """Write the settings through `myaoki.apply_settings` (same checks); 400 with the message when a value is wrong."""
        lingua = self.lingua()
        items = [f"{key}={value}" for key, value in fields.items() if key not in ("azione", "conferma")]
        try:
            # N.47: a critical change waits for the pilot's «Conferma»; a wrong value is an error before any question
            changes = critical_changes(self.settings()[0], impostazioni.validate(myaoki.merge_settings(self.repo, items)),
                                       lingua)
            if changes and fields.get("conferma") != "sì":
                return 200, self.render(conferma=confirm_html(changes, fields, self.secret, lingua))
            f = myaoki.apply_settings(self.repo, items)
        except impostazioni.ImpostazioniError as exc:
            return 400, self.render(t("settings_invalid_short", lingua).format(errore=exc), espressione="sorry")
        lingua = self.lingua()  # N.46: the message speaks the language just saved, like the rest of the page
        return 200, self.render(t("settings_saved", lingua).format(file=f.relative_to(self.repo).as_posix()))

    def project_slug(self) -> str:
        """Il nome del progetto di queste impostazioni, ridotto a un nome di file (la cartella se il nome manca)."""
        values, _ = self.settings()
        nome = str(values.get("progetto") or self.folder.name)
        return re.sub(r"[^\w.-]+", "-", nome).strip("-") or "progetto"

    def cache_path(self) -> Path:
        """Il file dell'ultima pagella di questo progetto: `pagella-<nome-progetto>.json` nella cartella temporanea."""
        return CACHE_DIR / f"pagella-{self.project_slug()}.json"

    def last_pagella(self) -> tuple[str, str, float]:
        """(data e ora, testo, durata in secondi) dell'ultima pagella salvata; vuoti se non c'è o se il file non si legge."""
        try:
            saved = json.loads(self.cache_path().read_text(encoding="utf-8"))
            return str(saved["quando"]), str(saved["testo"]), float(saved["secondi"])
        except (OSError, ValueError, KeyError, TypeError):
            return "", "", 0.0

    def save_pagella(self, testo: str, secondi: float) -> str:
        """Salva il testo della pagella con data, ora e durata, fuori dal repository: il progetto non è toccato."""
        quando = datetime.now().strftime("%d/%m/%Y, %H:%M")
        f = self.cache_path()
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"quando": quando, "secondi": round(secondi, 1), "progetto": self.folder.name,
                                 "cartella": self.folder.as_posix(), "testo": testo}, ensure_ascii=False, indent=1),
                     encoding="utf-8", newline="\n")
        return quando

    def pagella_state(self, lingua: str = "it") -> str:
        """La scheda «Pagella»: l'ultima salvata con la sua data e durata (o che manca) e il pulsante per rifarla."""
        quando, testo, secondi = self.last_pagella()
        job = self.job()
        token = html.escape(self.secret, quote=True)
        values = self.settings()[0]
        out = []
        if job is not None and job["fine"] is None:
            out.append(messaggio("think", f'<p class="errore">{t("pagella_running", lingua).format(href=f"/stato?t={token}")}</p>',
                                 values))
        if job is not None and job["errore"]:
            out.append(messaggio("sorry", f'<p class="errore">{t("pagella_stopped", lingua).format(errore=html.escape(job["errore"]))}</p>',
                                 values))
        if quando:
            out.append(messaggio("happy", f'<p class="y-muted">{t("pagella_saved", lingua).format(quando=html.escape(quando), secondi=f"{secondi:.0f}")}</p>',
                                 values))
            out.append(f'<pre class="y-pre">{html.escape(testo)}</pre>')
        else:
            out.append(messaggio("surprised", f'<p>{t("pagella_never", lingua)}</p>', values))
        etichetta = t("button_recalculate", lingua) if quando else t("button_calculate", lingua)
        out.append(f'<form method="post" action="/pagella?t={token}"><input type="hidden" name="azione" value="pagella">'
                   f'<button class="y-btn" type="submit">{etichetta}</button></form>')
        return "\n".join(out)

    def job(self) -> dict | None:
        """Copia dello stato della pagella (in corso o ultima), per la pagina di stato."""
        with self._lock:
            return dict(self._job) if self._job is not None else None

    def start_pagella(self) -> None:
        """Avvia la pagella in un thread, una alla volta: chi clicca due volte non avvia due pagelle."""
        with self._lock:
            if self._job is not None and self._job["fine"] is None:
                return
            self._job = {"fase": "", "inizio": time.monotonic(), "fine": None, "errore": ""}
        threading.Thread(target=self._run_pagella, name="pagella", daemon=True).start()

    def _run_pagella(self) -> None:
        """Il lavoro fuori dalla richiesta: `myaoki.pagella` come `--applica`, poi il salvataggio con la data."""
        in_corso = self.job()
        inizio = in_corso["inizio"] if in_corso is not None else time.monotonic()

        def avanzamento(nome: str) -> None:
            with self._lock:
                if self._job is not None:
                    self._job.update(fase=nome)

        errore = ""
        try:
            testo = captured(myaoki.show_pagella, myaoki.pagella(self.folder, avanzamento=avanzamento),
                             lingua=self.lingua())
        except Exception as exc:  # noqa: BLE001 - un errore della pagella si mostra, non si nasconde
            errore = f"{type(exc).__name__}: {exc}"
        else:
            try:
                self.save_pagella(testo, time.monotonic() - inizio)
            except OSError as exc:
                errore = t("pagella_not_saved", self.lingua()).format(errore=exc)
        with self._lock:
            if self._job is not None:
                self._job.update(fine=time.monotonic(), errore=errore)

    def progress_html(self) -> tuple[int, str]:
        """(codice, pagina o indirizzo) dello stato: la pagina si aggiorna da sola; finita (o senza lavoro) porta al risultato."""
        job = self.job()
        token = html.escape(self.secret, quote=True)
        lingua = self.lingua()
        if job is None or (job["fine"] is not None and not job["errore"]):
            return 303, f"/?t={token}&scheda=pagella"
        if job["errore"]:
            titolo = html.escape(t("pagella_stopped_title", lingua))
            values = self.settings()[0]
            sprite = personaggio_disegno() if values.get("personaggi", True) else ""
            testa = messaggio("sorry", f"<h1>{titolo}</h1>", values)
            return 200, (f'<!DOCTYPE html><html lang="{lingua}"><head><meta charset="utf-8">'
                         '<meta name="viewport" content="width=device-width, initial-scale=1">'
                         '<meta name="color-scheme" content="light dark">'
                         f"{favicon()}<title>{titolo}</title>"
                         f"<style>\n{style_css()}</style></head><body>{sprite}"
                         f'<div class="y-page"><section class="y-card">{testa}'
                         f'<p class="errore">{html.escape(job["errore"])}</p>'
                         f'<p class="y-muted">{t("pagella_stopped_note", lingua)}</p>'
                         f'<form method="post" action="/pagella?t={token}"><input type="hidden" name="azione" value="pagella">'
                         f'<button class="y-btn" type="submit">{t("button_retry", lingua)}</button></form>'
                         f'<p><a href="/?t={token}&scheda=pagella">{t("back_to_pagella", lingua)}</a></p>'
                         "</section></div></body></html>")
        nomi = PAGELLA_STEPS_EN if lingua == "en" else myaoki.PAGELLA_STEPS
        nome = job["fase"] if job["fase"] in myaoki.PAGELLA_STEPS else myaoki.PAGELLA_STEPS[0]
        fase = myaoki.PAGELLA_STEPS.index(nome)
        steps = "\n".join(
            f'<li class="y-step{" y-step--done" if i < fase else " y-step--now" if i == fase else ""}"'
            + (' aria-current="step"' if i == fase else "")
            + f">{html.escape(n)}</li>" for i, n in enumerate(nomi))
        barre = "".join(f'<span class="y-phase{" y-phase--done" if i < fase else " y-phase--now" if i == fase else ""}"></span>'
                        for i in range(len(nomi)))
        secondi = max(0, int(time.monotonic() - job["inizio"]))
        numero, totale = fase + 1, len(nomi)
        values = self.settings()[0]
        sprite = personaggio_disegno() if values.get("personaggi", True) else ""
        testa = messaggio("think", f"<h1>{t('pagella_running_h1', lingua)}</h1>", values)
        return 200, (f'<!DOCTYPE html><html lang="{lingua}"><head><meta charset="utf-8">'
                     '<meta name="viewport" content="width=device-width, initial-scale=1">'
                     '<meta name="color-scheme" content="light dark">'
                     f'<meta http-equiv="refresh" content="1;url=/stato?t={token}">'
                     f"{favicon()}<title>{t('pagella_running_title', lingua)} — {html.escape(self.folder.name)}</title>"
                     f"<style>\n{style_css()}</style></head>"
                     f'<body>{sprite}<div class="y-page"><section class="y-card">'
                     f"{testa}"
                     f'<p>{t("status_phase", lingua).format(numero=numero, totale=totale, nome=html.escape(nomi[fase]))}</p>'
                     f'<div class="y-phasebar" role="img" aria-label="{t("status_phase_label", lingua).format(numero=numero, totale=totale)}">{barre}</div>'
                     f'<ol class="y-steps">\n{steps}\n</ol>'
                     f'<p>{t("status_elapsed", lingua).format(tempo=f"{secondi // 60}:{secondi % 60:02d}")}</p>'
                     f'<p class="y-muted">{t("status_hooks_note", lingua)}</p>'
                     "</section></div></body></html>")

    def censimento(self) -> tuple[int, str]:
        """K.3: redo the census of the common pieces; like the alignment, it waits while the report card runs."""
        lingua = self.lingua()
        job = self.job()
        if job is not None and job["fine"] is None:
            return 200, self.render(t("alignment_wait", lingua))
        return 200, self.render(captured(pezzi_comuni.main_for, self.repo, "--censimento", lingua=lingua))

    def allinea(self, conferma: bool) -> tuple[int, str]:
        """The alignment: preview (writes nothing) or, only after the pilot presses «Conferma», the copies of the Metodo.
        While the report card runs it does not start: the two texts would be captured mixed up."""
        lingua = self.lingua()
        job = self.job()
        if job is not None and job["fine"] is None:
            return 200, self.render(t("alignment_wait", lingua))
        text = captured(myaoki.allinea, myaoki.report(self.folder), self.repo, conferma, lingua=lingua)
        if not conferma and any(testi_metodo.t("cli.align_dry", voce) in text for voce in ("it", "en")):
            text += "\n" + t("alignment_confirm_hint", lingua)
        return 200, self.render(text)

    def disinstalla(self, azione: str, memoria: str) -> tuple[int, str]:
        """N.61: the same uninstall as the command line: preview, «conferma» or «rimetti»; it waits while the report card runs."""
        lingua = self.lingua()
        job = self.job()
        if job is not None and job["fine"] is None:
            return 200, self.render(t("alignment_wait", lingua))
        if azione == "rimetti":
            return 200, self.render(captured(disinstalla.rimetti, self.repo, lingua=lingua))
        return 200, self.render(captured(disinstalla.main, self.repo, self.folder, azione == "conferma", memoria, lingua=lingua))


class _Handler(BaseHTTPRequestHandler):
    """GET the page, POST the three actions; everything needs the secret of this run in the address."""

    server_version = "PannelloMetodo/1.0"
    sys_version = ""

    @property
    def app(self) -> Pannello:
        """The panel this request belongs to."""
        return self.server.app

    def log_message(self, format: str, *args) -> None:  # noqa: A002 - the name is the one of BaseHTTPRequestHandler
        """No log lines: the panel is for one person at the keyboard."""

    def send_page(self, code: int, text: str) -> None:
        """Send one page, in UTF-8, never cached."""
        self.send_raw(code, text.encode("utf-8"), "text/html; charset=utf-8")

    def send_raw(self, code: int, body: bytes, ctype: str) -> None:
        """Send a file (or an empty answer) with its own content type."""
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def send_redirect(self, location: str) -> None:
        """Send the browser (and any client) to the address of the result, with no body and nothing cached."""
        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()

    def do_GET(self) -> None:
        """The page (only /), the state of the report card (/stato) and the manual (/manuale), with the secret."""
        address = urlparse(self.path)
        if not self.app.allowed(address.query):
            self.send_page(403, forbidden(self.app.lingua(), self.app.personaggi()))
            return
        if address.path == "/manuale":
            code, body, ctype = self.app.manual()
            self.send_raw(code, body, ctype)
            return
        if address.path == "/stato":
            code, page = self.app.progress_html()
            if code == 303:
                self.send_redirect(page)
            else:
                self.send_page(code, page)
            return
        if address.path != "/":
            self.send_page(404, forbidden_404(self.app.lingua(), self.app.personaggi()))
            return
        scheda = parse_qs(address.query).get("scheda", [""])[0]
        self.send_page(200, self.app.render(scheda="pagella" if scheda == "pagella" else ""))

    def do_POST(self) -> None:
        """The three actions, with the secret; a POST without it changes nothing."""
        address = urlparse(self.path)
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY:
            self.send_page(413, forbidden_404(self.app.lingua(), self.app.personaggi()))
            return
        # il corpo si legge comunque, anche quando la richiesta sarà rifiutata: chiudere il socket con dati in arrivo
        # fa vedere al browser un errore di connessione invece del 403
        raw = self.rfile.read(length).decode("utf-8", errors="replace") if length else ""
        if not self.app.allowed(address.query):
            self.send_page(403, forbidden(self.app.lingua(), self.app.personaggi()))
            return
        fields = {key: value[0] for key, value in parse_qs(raw, keep_blank_values=True).items()}
        if address.path == "/imposta":
            code, page = self.app.save_settings(fields)
        elif address.path == "/pagella":
            self.app.start_pagella()
            code, page = self.app.progress_html()
        elif address.path == "/allinea":
            code, page = self.app.allinea(fields.get("azione") == "conferma")
        elif address.path == "/disinstalla":
            code, page = self.app.disinstalla(fields.get("azione", ""), fields.get("memoria", ""))
        elif address.path == "/censimento":
            code, page = self.app.censimento()
        else:
            code, page = 404, forbidden_404(self.app.lingua(), self.app.personaggi())
        if code == 303:
            self.send_redirect(page)
        else:
            self.send_page(code, page)


    def do_PUT(self) -> None:
        """Anything that is not GET or POST is not served."""
        self.send_page(405, forbidden_404(self.app.lingua(), self.app.personaggi()))

    do_DELETE = do_PATCH = do_PUT


def main(folder: Path, port: int = 0) -> int:
    """Start the panel on 127.0.0.1, open the browser on the address with the secret, wait for Ctrl+C."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    pannello = Pannello(folder, port=port)
    pannello.start()
    lingua = pannello.lingua()
    print(t("start_local", lingua))
    print(t("start_address", lingua).format(indirizzo=pannello.url()))
    print(t("start_stop", lingua))
    try:
        webbrowser.open(pannello.url())
    except Exception:  # noqa: BLE001 - no browser found: the address is already on screen
        print(t("start_no_browser", lingua))
    try:
        pannello.wait()
    except KeyboardInterrupt:
        print("\n" + t("start_stopped", lingua))
    finally:
        pannello.stop()
    return 0
