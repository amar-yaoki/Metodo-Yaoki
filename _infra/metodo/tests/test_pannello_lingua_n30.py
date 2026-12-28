"""N.30 (lista METODO): il pannello del Metodo in italiano e in inglese.

Il pannello è una pagina locale (`pannello.py` + `pannello.html`). Con `lingua` `it` nelle impostazioni del progetto
resta **identico byte per byte** a prima di questo punto; con `lingua` `en` mostra i testi inglesi di
`pannello_testi.json` e nessuno di quelli italiani del dizionario, comprese la pagina di stato (/stato) e la 403.
Lingua sconosciuta o impostazioni non valide → italiano, senza errore. `impostazioni.summary_easy()` senza lingua dà le
righe di sempre, con `"en"` le righe inglesi. Istruzioni, comandi, skill e scelte in inglese: `test_pannello_inglese_r5.py`.
"""
import hashlib
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import impostazioni  # noqa: E402
import myaoki  # noqa: E402
import pannello  # noqa: E402

TESTI = HERE / "stile" / "testi.json"  # N.32: il dizionario unico del Metodo
MODELLO = HERE / "pannello.html"
SCRITTO = HERE / "pannello.py"

CUSTOM = {"pilota": "Anna Prova", "progetto": "Prova", "metafore": False, "personaggi": True, "giro_veloce": True, "risposte": "easy",
          "modalita": "standard", "aree": {"ui": True}, "manuale": "", "lingua": "it", "tetto_spesa_eur_mese": 10,
          "consigli_risparmio": True, "ia_economica": True}

# La pagina con lingua «it», misurata il 28/10/2026 sul ramo di N.33 (il personaggio nel pannello e la sua favicon cambiano la
# pagina per scelta): prima di N.33 era 18340 byte, sha256 6461117eb9416befe27c1e1262016320a9a75bd520baf7d816ef876058fef239.
# Prima di contarla si tolgono le tre cose che cambiano a ogni avvio (indirizzo con la porta, segreto, cartella
# temporanea del test): il resto deve restare identico byte per byte.
# N.17 passo 3 (15/12/2026): comando del giro pulito nella forma nuova, 35224 -> 35296 byte, prima 045a5697.2221e3d.
PAGINA_IT = "ef0f18f4e0f8c4e84d21fbdfd358ff7791fbafca618ebd812157f3fcf62d4ec8"  # N.61 (23/12/2026): il blocco «Disinstallare» e le righe di aiuto di --disinstalla e --rimetti, 35296 → 36416 byte, prima e0056812…174218fb; N.53 (27/11/2026): la voce «Progetto grande» nelle Avanzate, 34649 → 35224 byte, prima cadff836…2221e3d; K.3 (26/11/2026): nelle Avanzate la nota e il pulsante del censimento e il modulo /censimento, 34262 → 34649 byte, prima eba871f0…a217cd4c; N.35 secondo giro (25/11/2026): gli id del personaggio dal vecchio nome a «personaggio-», 34227 → 34262 byte (uguale a prima se si rimette il vecchio nome degli id), prima a4bac40a…da4df85; N.35 (24/11/2026): parole neutre nel testo della voce `personaggi` e nel CSS, 34209 → 34227 byte, prima 4573a8e1…e49287; N.48 (21/11/2026): sezioni Base e Avanzate, etichetta «critica»; prima 33344 byte, bc348043…dc091c (3 riquadri, stile in pannello.css); prima N.47 32691 byte; N.47: una (i) per voce; prima N.46 27617 byte, ab514891…3bb2f9; G.40 26288 byte
PAGINA_IT_BYTE = 36416

DINAMICHE = {"lang", "nome", "cartella", "esito", "righe", "campi", "pagella", "token", "stile", "scheda_pagella",
             "istruzioni", "uso", "manuale", "comandi", "skill", "indirizzo", "marchio", "lingue",
             "campi_avanzate"}  # N.46: marchio e lingue; N.48: campi_avanzate


def dizionario() -> dict:
    """Le voci del pannello (`panel.`) del dizionario unico, con la chiave corta."""
    tutte = json.loads(TESTI.read_text(encoding="utf-8"))
    return {chiave.split(".", 1)[1]: voce for chiave, voce in tutte.items() if chiave.startswith("panel.")}


def make_repo(tmp_path: Path, valori: dict) -> Path:
    """Un progetto finto con le impostazioni date (niente di vero viene toccato)."""
    repo = tmp_path / "prog"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".metodo").mkdir()
    (repo / ".metodo" / "impostazioni.json").write_text(
        json.dumps(valori, ensure_ascii=False), encoding="utf-8", newline="\n")
    return repo


def make_metodo(tmp_path: Path) -> Path:
    """Un Metodo finto: impostazioni, comandi e skill vuoti (niente file veri nella pagina)."""
    root = tmp_path / "metodo"
    for d in (".metodo", ".claude/commands", ".claude/skills"):
        (root / d).mkdir(parents=True, exist_ok=True)
    (root / ".metodo" / "impostazioni.json").write_text(
        json.dumps({"progetto": "Metodo Yaoki", "manuale": ""}), encoding="utf-8", newline="\n")
    return root


@pytest.fixture()
def avvia(tmp_path, monkeypatch):
    """Avvia un pannello su 127.0.0.1: `avvia("en")` o `avvia("it", {"progetto": "Altro"})`."""
    avviati = []

    def make(lingua: str = "it", over: dict | None = None):
        """Un pannello nuovo, con il Metodo finto e la cache della pagella dentro il test."""
        monkeypatch.setattr(pannello, "METODO", make_metodo(tmp_path))
        monkeypatch.setattr(pannello, "CACHE_DIR", tmp_path / "cache")
        valori = dict(CUSTOM, lingua=lingua)
        valori.update(over or {})
        repo = make_repo(tmp_path, valori)
        p = pannello.Pannello(repo, port=0).start()
        avviati.append(p)
        return repo, p

    yield make
    for p in avviati:
        p.stop()


def get(url: str) -> tuple[int, str]:
    """GET con urllib; 403 e 404 tornano come codice, non come eccezione."""
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def post(url: str, fields: dict) -> tuple[int, str]:
    """POST di un modulo con urllib."""
    body = urllib.parse.urlencode(fields, doseq=True).encode("utf-8")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, method="POST"), timeout=120) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def normalizza(page: str, p, base: Path) -> str:
    """La pagina senza le tre cose che cambiano a ogni avvio: indirizzo (porta), segreto, cartella temporanea."""
    return page.replace(p.base, "<indirizzo>").replace(p.secret, "<segreto>").replace(base.as_posix(), "<tmp>")


def senza_italiano(page: str) -> list[str]:
    """Le chiavi del dizionario il cui testo italiano compare ancora in una pagina inglese (fuori dai blocchi dei comandi)."""
    testo = re.sub(r'<pre class="y-pre">.*?</pre>', "", page, flags=re.DOTALL)
    testo = re.sub(r'(value|name|for)="[^"]*"', "", testo)
    trovate = []
    for chiave, voce in dizionario().items():
        if voce["it"] == voce["en"] or "{" in voce["it"] or voce["it"] in voce["en"]:
            continue
        if voce["it"] in testo:
            trovate.append(chiave)
    return trovate


def form(**over) -> dict:
    """I campi che manda la pagina (sì/no per i booleani, un campo per area)."""
    out = {"azione": "imposta"}
    for key, value in dict(CUSTOM, lingua="en").items():
        if isinstance(value, bool):
            out[key] = "sì" if value else "no"
        elif isinstance(value, dict):
            out.update({f"aree.{a}": ("sì" if b else "no") for a, b in value.items()})
        else:
            out[key] = str(value)
    out.update(over)
    return out


# ---------- 1. con «it» la pagina è identica a prima ----------

def test_la_pagina_in_italiano_e_identica_a_prima(avvia, tmp_path):
    if not (HERE / "stile/personaggio.svg").exists():
        pytest.skip("solo nel banco di lavoro: stile/personaggio.svg")
    """La pagina con lingua «it» è la stessa di prima del punto, byte per byte (a meno di porta, segreto, cartella)."""
    repo, p = avvia("it")
    code, page = get(p.url())
    assert code == 200
    pulita = normalizza(page, p, tmp_path)
    byte = pulita.encode("utf-8")
    assert len(byte) == PAGINA_IT_BYTE, f"pagina it misurata: {len(byte)} byte, sha256 {hashlib.sha256(byte).hexdigest()}"
    assert hashlib.sha256(byte).hexdigest() == PAGINA_IT, (
        f"pagina it misurata: {len(byte)} byte, sha256 {hashlib.sha256(byte).hexdigest()}")


# ---------- 2. con «en» i testi sono inglesi e nessuno è italiano ----------

def test_la_pagina_in_inglese_ha_i_testi_inglesi_e_nessuno_italiano(avvia):
    """Pagina principale: `lang="en"`, i testi inglesi che si vedono sempre, e nessun testo italiano del dizionario."""
    repo, p = avvia("en")
    code, page = get(p.url())
    assert code == 200
    assert '<html lang="en">' in page
    assert senza_italiano(page) == []
    voci = dizionario()
    for chiave in ("panel_title", "header_note", "result", "tabs_label", "tab_settings", "tab_pagella",
                   "tab_alignment", "tab_metodo", "label_project", "label_folder", "settings_note", "button_save",
                   "settings_write_note", "pagella_note", "alignment_note", "button_preview", "button_confirm",
                   "metodo_note", "heading_instructions", "heading_usage", "heading_manual", "heading_commands",
                   "heading_skills", "heading_connectors", "connectors_note", "choose_tab", "pagella_never",
                   "button_calculate", "manual_missing", "commands_empty", "skills_empty"):
        assert voci[chiave]["en"] in page, chiave
    assert voci["footer"]["en"].format(indirizzo=p.base) in page
    assert "Pilot" in page and "Language" in page  # righe di summary_easy in inglese
    assert "{{" not in page


def test_lo_stato_in_inglese(avvia):
    """`/stato` in inglese: fase tradotta, tempo, e la pagina d'errore; i nomi italiani delle fasi non ci sono."""
    repo, p = avvia("en")
    p._job = {"fase": myaoki.PAGELLA_STEPS[1], "inizio": time.monotonic(), "fine": None, "errore": ""}
    code, page = get(f"{p.base}/stato?t={p.secret}")
    assert code == 200 and '<html lang="en">' in page
    assert "Phase 2 of 4" in page and pannello.PAGELLA_STEPS_EN[1] in page
    assert len(pannello.PAGELLA_STEPS_EN) == len(myaoki.PAGELLA_STEPS)
    assert "Time elapsed:" in page and 'http-equiv="refresh"' in page
    assert myaoki.PAGELLA_STEPS[1] not in page
    assert senza_italiano(page) == []
    p._job = {"fase": "", "inizio": time.monotonic(), "fine": time.monotonic(), "errore": "prova andata male"}
    code, page = get(f"{p.base}/stato?t={p.secret}")
    voci = dizionario()
    assert code == 200 and voci["pagella_stopped_title"]["en"] in page
    assert voci["pagella_stopped_note"]["en"] in page and voci["button_retry"]["en"] in page
    assert voci["back_to_pagella"]["en"] in page and "prova andata male" in page
    assert senza_italiano(page) == []


def test_la_pagina_403_e_404_in_inglese(avvia):
    """Le pagine d'errore tradotte restano 403/404 con lo stesso controllo del segreto."""
    repo, p = avvia("en")
    code, page = get(p.base)
    assert code == 403 and '<html lang="en">' in page
    assert dizionario()["forbidden_title"]["en"] in page and dizionario()["forbidden_text"]["en"] in page
    assert senza_italiano(page) == []
    code, page = get(f"{p.base}/nonesiste?t={p.secret}")
    assert code == 404 and dizionario()["notfound_title"]["en"] in page and dizionario()["notfound_text"]["en"] in page
    assert senza_italiano(page) == []


def test_i_messaggi_di_esito_e_la_pagella_salvata_sono_tradotti(avvia):
    """Esito «Impostazioni scritte», errore di un valore, data e durata dell'ultima pagella: in inglese."""
    repo, p = avvia("en")
    code, page = post(p.url().replace("/?", "/imposta?"), form())
    assert code == 200 and "Settings written to .metodo/impostazioni.json" in page
    code, page = post(p.url().replace("/?", "/imposta?"), form(risposte="lunghe"))
    assert code == 400 and "Settings not valid" in page and "risposte" in page
    f = pannello.CACHE_DIR / "pagella-Prova.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"quando": "21/10/2026, 09:15", "secondi": 54.0, "progetto": "Prova",
                             "cartella": "C:/altrove/prog", "testo": "Pagella di Prova"}), encoding="utf-8")
    code, page = get(p.url() + "&scheda=pagella")
    assert code == 200 and "Report card of 21/10/2026, 09:15" in page and "it took 54 seconds" in page
    assert "Recalculate the report card" in page and "Pagella del 21/10/2026" not in page


# ---------- 3. il dizionario ----------

def test_il_dizionario_ha_italiano_e_inglese_per_ogni_chiave():
    """Chiavi in inglese, ogni voce con `it` e `en` non vuoti, niente chiavi di altro tipo."""
    voci = dizionario()
    assert isinstance(voci, dict) and len(voci) > 40
    for chiave, voce in voci.items():
        assert re.fullmatch(r"[a-z0-9_]+", chiave), chiave
        assert set(voce) == {"it", "en"}, chiave
        assert voce["it"].strip() and voce["en"].strip(), chiave


def test_ogni_chiave_usata_dalla_pagina_e_dal_codice_esiste_nel_dizionario():
    """Le chiavi del modello e quelle chiamate da `pannello.py` sono tutte nel file; nel file non resta niente d'inutile."""
    voci = set(dizionario())
    segnaposto = set(re.findall(r"\{\{(\w+)\}\}", MODELLO.read_text(encoding="utf-8")))
    assert segnaposto <= voci | DINAMICHE, segnaposto - voci - DINAMICHE
    assert not (voci & DINAMICHE), voci & DINAMICHE
    codice = set(re.findall(r"""(?<![\w.])t\(["'](\w+)["']""", SCRITTO.read_text(encoding="utf-8")))
    codice |= set(pannello.LABELS.values())
    codice |= {chiave for chiavi in pannello.HELP.values() for chiave in chiavi}  # N.47: le spiegazioni delle (i)
    assert codice <= voci, codice - voci
    assert voci == codice | (segnaposto & voci), voci - codice - segnaposto


# ---------- 4. lingua sconosciuta → inglese (N.49) ----------

def test_lingua_sconosciuta_o_impostazioni_non_valide_valgono_inglese(avvia):
    """Una lingua che non c'è (o un file non valido) non dà errore: il pannello è in inglese (N.49, prima italiano)."""
    repo, p = avvia("de")
    code, page = get(p.url())
    assert code == 200 and '<html lang="en">' in page
    assert "Settings" in page and "Impostazioni" not in page
    assert pannello.t("tab_settings", "de") == "1. Impostazioni"


# ---------- 5. summary_easy ----------

def valori() -> dict:
    """Le impostazioni finte del test."""
    return dict(CUSTOM)


def test_summary_easy_senza_lingua_da_le_righe_di_sempre():
    """Senza il parametro `lingua` le righe sono quelle di prima, in italiano."""
    assert impostazioni.summary_easy(valori()) == [
        ("Pilota", "Anna Prova"),
        ("Progetto", "Prova"),
        ("Metafore", "no"),
        ("Personaggi", "sì"),
        ("Giro veloce per il codice", "sì"),
        ("Prova del deploy", "CI di GitHub"),
        ("Risposte", "brevi (Easy)"),
        ("Modalità", "standard"),
        ("Aree e fasi", "incluse: ui"),
        ("Manuale", "da impostare"),
        ("Lingua", "italiano"),
        ("Tetto di spesa", "10 € al mese · consigli «Risparmio:» sì"),
        ("IA economica", "sì (per i punti meccanici)"),
        ("Progetto grande", "no (con il Manuale tecnico)"),  # N.53
    ]


def test_summary_easy_con_en_da_le_righe_inglesi():
    """Con `lingua="en"`: stesse voci e valori, etichette e parole inglesi; sempre quattordici righe."""
    righe = dict(impostazioni.summary_easy(valori(), "en"))
    assert len(righe) == 14  # N.53: + Progetto grande · G.40: + Prova del deploy
    assert righe["Pilot"] == "Anna Prova" and righe["Project"] == "Prova"
    assert righe["Metaphors"] == "no" and righe["Answers"] == "short (Easy)"
    assert righe["Mode"] == "standard" and righe["Areas and phases"] == "included: ui"
    assert righe["Manual"] == "to be set" and righe["Language"] == "Italian"  # il valore è la voce, non la lingua dei testi
    assert righe["Spending cap"] == "10 € per month · saving hints yes"
    assert righe["Cheaper AI"] == "yes (for mechanical points)"
