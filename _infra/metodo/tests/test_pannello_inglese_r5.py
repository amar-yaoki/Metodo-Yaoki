"""R.5: il pannello in inglese anche dove `test_pannello_lingua_n30.py` non guarda: istruzioni, uso, comandi, skill, scelte e
suggerimento dell'allineamento. Il progetto è finto; istruzioni, comandi e skill sono quelli veri del Metodo, solo letti.
I valori salvati in `.metodo/impostazioni.json` non cambiano: cambia solo ciò che si legge.
"""
import html
import json
import re

import pytest
from test_pannello_lingua_n30 import CUSTOM, HERE, form, get, make_repo, post

import controlla_inglese
import controlla_traduzione
import impostazioni
import myaoki
import originali
import pannello

ROOT = HERE.parents[1]
SKILLS = sorted(p.parent.name for p in (ROOT / ".claude" / "skills").glob("*/SKILL.md"))
# The words the pilot read in the English page on 23/12.
SEGNALATE = re.compile(r"\b(Risparmio|dettagliat[ae]|severa|locale)\b")


@pytest.fixture()
def avvia(tmp_path, monkeypatch):
    """Il pannello su un progetto finto, con i file veri del Metodo (sola lettura)."""
    avviati = []

    def make(lingua: str = "en", **over):
        monkeypatch.setattr(pannello, "CACHE_DIR", tmp_path / "cache")
        repo = make_repo(tmp_path, {**CUSTOM, "lingua": lingua, **over})
        p = pannello.Pannello(repo, port=0).start()
        avviati.append(p)
        return repo, p

    yield make
    for p in avviati:
        p.stop()


def scheda_metodo(page: str) -> str:
    """La quarta scheda, «Il Metodo»."""
    return html.unescape(page.split('<section id="metodo"', 1)[1].split("</section>", 1)[0])


def visibile(page: str) -> str:
    """Il testo che si legge nella pagina: senza stile, disegni, etichette e attributi."""
    page = re.sub(r"<(style|svg)\b.*?</\1>", "", page, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", "\n", page))


def italiane(testo: str) -> list[str]:
    """Le righe italiane, con la soglia stretta dei messaggi (basta una parola; «per month» è inglese)."""
    return [r.strip() for r in testo.splitlines() if controlla_inglese.messaggio_italiano(r.replace("per month", ""))]


def test_the_fourth_tab_is_english(avvia):
    _, p = avvia()
    scheda = scheda_metodo(get(p.url())[1])
    assert "Usage (from the root" in scheda and "Start and align a project" in scheda
    assert "Uso (dalla radice" not in scheda
    assert controlla_traduzione.righe_italiane(re.sub(r"<[^>]+>", "", scheda)) == []


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_every_skill_and_the_command_speak_the_language_of_the_settings(avvia, lingua):
    _, p = avvia(lingua)
    scheda = scheda_metodo(get(p.url())[1])
    assert SKILLS
    for nome in SKILLS:
        atteso = pannello.description(originali.percorso(ROOT, f"_docs/metodo/{nome}/SKILL.md", lingua))
        assert atteso and f"<code>{nome}</code> — {atteso}" in scheda, nome
    atteso = pannello.description(originali.percorso(ROOT, ".claude/commands/myaoki.md", lingua))
    assert atteso and f"<code>/myaoki</code> — {atteso}" in scheda


def test_a_skill_without_the_english_file_keeps_its_own_description(tmp_path):
    f = tmp_path / ".claude" / "skills" / "mia" / "SKILL.md"
    f.parent.mkdir(parents=True)
    f.write_text("---\ndescription: solo questa\n---\n", encoding="utf-8")
    assert "solo questa" in pannello.skills_html(tmp_path, "en")


@pytest.mark.parametrize("over", [{}, {"risposte": "dettagliate", "modalita": "severa", "prova_deploy": "locale"}])
def test_no_italian_word_in_the_whole_english_page(avvia, over):
    _, p = avvia(**over)
    page = get(p.url())[1]
    testo = visibile(page.split('<section id="metodo"', 1)[0])
    assert SEGNALATE.findall(testo) == []
    assert italiane(testo) == []
    assert ">Mode</label>" in page and ">mode</label>" not in page


def test_the_choices_are_read_in_english_and_saved_as_always(avvia):
    repo, p = avvia()
    page = get(p.url())[1]
    for valore, parola in (("dettagliate", "detailed"), ("severa", "strict"), ("locale", "local")):
        assert re.search(rf'<option value="{valore}"[^>]*>{parola}</option>', page), valore
    code, _ = post(p.url().replace("/?", "/imposta?"), form(risposte="dettagliate", modalita="severa"))
    salvate = json.loads((repo / impostazioni.FILE).read_text(encoding="utf-8"))
    assert code == 200 and (salvate["risposte"], salvate["modalita"]) == ("dettagliate", "severa")


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_the_preview_of_the_alignment_says_which_button_writes(avvia, monkeypatch, lingua):
    _, p = avvia(lingua)
    monkeypatch.setattr(pannello.myaoki, "report", lambda folder: {
        "lingua": lingua, "metodo": "presente", "tipo": "progetto", "copie": [{"file": "AGENTS.md", "stato": "vecchia"}]})
    monkeypatch.setattr(pannello.myaoki, "show_hook_todo", lambda info, repo: None)
    _, page = post(p.url().replace("/?", "/allinea?"), {"azione": "anteprima"})
    assert pannello.t("alignment_confirm_hint", lingua) in html.unescape(page)


def test_a_report_card_that_cannot_be_saved_says_so_in_english(avvia, monkeypatch):
    _, p = avvia()

    def pieno(testo, secondi):
        raise OSError("disk full")

    monkeypatch.setattr(myaoki, "pagella", lambda folder, avanzamento: {})
    monkeypatch.setattr(myaoki, "show_pagella", lambda info: 0)
    monkeypatch.setattr(p, "save_pagella", pieno)
    p._job = {"fase": "", "inizio": 0.0, "fine": None, "errore": ""}
    p._run_pagella()
    assert "disk full" in p.job()["errore"] and "non riesco" not in p.job()["errore"]
