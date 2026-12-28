"""N.48 (lista METODO), seconda parte (il pilota 21/11): le voci delle impostazioni stanno in due sezioni, «Base» sempre
aperta (pilota, progetto, lingua, risposte, metafore, personaggi) e «Avanzate» chiusa di base (le altre), con
l'etichetta «critica» sulle 4 voci critiche; niente colori diversi tra le sezioni (accessibilità: mai solo il colore)."""
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import impostazioni  # noqa: E402
import pannello  # noqa: E402

MODELLO = HERE / "pannello.html"
STILE = HERE / "stile" / "pannello.css"
BASE = ("pilota", "progetto", "lingua", "risposte", "metafore", "personaggi")
VALORI = {**impostazioni.defaults(), "aree": {"qualita": True, "sicurezza": False}}


def nomi(blocco: str) -> list[str]:
    """I nomi dei campi di un pezzo di modulo, nell'ordine in cui compaiono."""
    return re.findall(r'<(?:select|input) class="y-input"[^>]*name="([^"]+)"', blocco)


def campo(blocco: str, nome: str) -> str:
    """Il riquadro `y-field` del campo `nome`."""
    pezzi = blocco.split('<div class="y-field">')
    return next(p for p in pezzi if f'name="{nome}"' in p)


def test_base_ha_le_sei_voci_nell_ordine_deciso():
    """La sezione Base mostra pilota, progetto, lingua, risposte, metafore, personaggi, in quest'ordine."""
    assert nomi(pannello.fields_html(VALORI, "it", sezione="base")) == list(BASE)


def test_avanzate_ha_tutte_le_altre_voci_e_le_aree():
    """La sezione Avanzate ha ogni altra voce (una sola volta) e un campo per area; nessuna voce manca o si ripete."""
    avanzate = nomi(pannello.fields_html(VALORI, "it", sezione="avanzate"))
    attese = [k for k in impostazioni.DEFAULTS if k not in BASE and k != "aree"] + ["aree.qualita", "aree.sicurezza"]
    assert avanzate == attese
    assert nomi(pannello.fields_html(VALORI, "it")) == list(BASE) + attese  # senza sezione: tutte, Base prima


def test_il_modello_ha_base_aperta_e_avanzate_chiusa_dentro_il_modulo():
    """Base è un titolo con la griglia sempre visibile; Avanzate è una fisarmonica chiusa, prima del pulsante Salva."""
    modello = MODELLO.read_text(encoding="utf-8")
    form = modello.split('<form method="post" action="/imposta?t={{token}}">\n    <input type="hidden" name="azione" value="imposta">', 1)[1]
    form = form.split("</form>", 1)[0]
    assert re.search(r'<h3[^>]*>\{\{section_base\}\}</h3>\s*<div class="y-campi">\s*\{\{campi\}\}\s*</div>', form)
    m = re.search(r'<details class="y-details y-avanzate"(?P<attr>[^>]*)>\s*<summary>\{\{section_advanced\}\}</summary>'
                  r'\s*<div class="y-campi">\s*\{\{campi_avanzate\}\}\s*</div>'
                  r'\s*<p class="y-muted">\{\{census_note\}\}</p>\s*<button[^>]*form="censimento"[^>]*>\{\{census_button\}\}</button>'  # K.3
                  r'\s*</details>\s*<button', form)
    assert m and "open" not in m.group("attr")


@pytest.mark.parametrize("lingua,parola", [("it", "critica"), ("en", "critical")])
def test_le_quattro_voci_critiche_hanno_l_etichetta(lingua, parola):
    """Prova del deploy, giro veloce, tetto di spesa e ogni area hanno l'etichetta «critica» (a parole); le altre no."""
    assert pannello.t("tag_critical", lingua) == parola
    tutte = pannello.fields_html(VALORI, lingua)
    critici = {"prova_deploy", "giro_veloce", "tetto_spesa_eur_mese", "aree.qualita", "aree.sicurezza"}
    for nome in nomi(tutte):
        riquadro = campo(tutte, nome)
        ha = f'<span class="y-tag-critica">{parola}</span>' in riquadro
        assert ha == (nome in critici), nome


def test_le_sezioni_non_hanno_colori_diversi():
    """Lo stile non dà alla sezione Avanzate né all'etichetta un colore o uno sfondo propri: si distinguono a parole."""
    css = STILE.read_text(encoding="utf-8")
    for regola in re.findall(r"\.y-(?:avanzate|tag-critica)[^{]*\{([^}]*)\}", css):
        assert not re.search(r"(?<![-\w])(?:color|background(?:-color)?)\s*:", regola), regola


def test_i_titoli_delle_sezioni_sono_tradotti():
    """I titoli delle due sezioni esistono in IT/EN nel dizionario unico."""
    for lingua, base, avanzate in (("it", "Base", "Avanzate"), ("en", "Basic", "Advanced")):
        assert pannello.t("section_base", lingua) == base
        assert pannello.t("section_advanced", lingua) == avanzate
