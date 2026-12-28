"""G.37 (lista METODO): il giro leggero (G.26) spiegato nel pannello accanto al giro veloce (G.38).

Criterio: il pannello spiega in IT/EN il giro leggero: cosa fa, quando scatta e perché il deploy lo rifiuta.
"""
import html
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "piano"))
import impostazioni  # noqa: E402
import pannello  # noqa: E402

PAROLE = {"it": ("leggero", "documenti", "completo", "deploy"), "en": ("light", "documents", "full", "deploy")}


def test_le_chiavi_esistono_in_italiano_e_inglese():
    """La chiave di aiuto sta nel dizionario unico, in IT e EN, con testi diversi."""
    assert pannello.t("help_light_run", "it") != pannello.t("help_light_run", "en")


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_il_testo_dice_cosa_fa_quando_scatta_e_perche_il_deploy_lo_rifiuta(lingua):
    """Il testo nomina il giro leggero, i documenti, il giro completo e il deploy."""
    testo = pannello.t("help_light_run", lingua).lower()
    for parola in PAROLE[lingua]:
        assert parola in testo


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_la_pagina_mostra_il_testo_accanto_alla_voce_del_giro_veloce(lingua):
    """Nel campo del giro veloce l'aiuto segue l'etichetta; gli altri campi non lo hanno."""
    values = impostazioni.defaults()
    html_fields = pannello.fields_html(values, lingua)
    aiuto = html.escape(pannello.t("help_light_run", lingua))
    assert html_fields.count(aiuto) == 1
    etichetta = pannello.t("label_fast_run", lingua)
    assert html_fields.index(etichetta) < html_fields.index(aiuto)
    campo = pannello.field_html("giro_veloce", values, lingua)
    assert aiuto in campo
    assert aiuto not in pannello.field_html("lingua", values, lingua)
