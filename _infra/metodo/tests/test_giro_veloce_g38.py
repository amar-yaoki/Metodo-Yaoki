"""G.38 (lista METODO): giro veloce prima di «provato».

Criterio: la voce `giro_veloce` (sì/no) delle impostazioni, predefinita sì, ha l'etichetta «Giro veloce per il codice» /
«Fast run for code» nel pannello (IT/EN); la regola sta nel nucleo (AGENTS.md, riga approvata dal pilota) e nelle
skill `lavoro` e `operazioni`.
"""
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "piano"))
import impostazioni  # noqa: E402
import pannello  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

FRASE_NUCLEO = ("Giro veloce (attivo di default, si spegne nel pannello): prima di «provato» la sessione lancia in locale "
               "tutta la suite e2e; il giro completo una sola volta, sul commit da unire. "
               "Prima del deploy serve la prova sul commit esatto: la CI verde (rapporto_ci.py), o il giro locale pulito se la CI manca.")  # G.40, il pilota 08/11


def test_giro_veloce_e_una_voce_si_no_predefinita_si():
    """`giro_veloce` vale sì di default, accetta solo sì/no e si legge da `chiave=valore`."""
    assert impostazioni.DEFAULTS["giro_veloce"] is True
    assert impostazioni.validate({})["giro_veloce"] is True
    assert impostazioni.validate({"giro_veloce": False})["giro_veloce"] is False
    with pytest.raises(impostazioni.ImpostazioniError):
        impostazioni.validate({"giro_veloce": "sì"})
    assert impostazioni.parse_assignment("giro_veloce=no") == ("giro_veloce", False)


@pytest.mark.parametrize("lingua,etichetta", [("it", "Giro veloce per il codice"), ("en", "Fast run for code")])
def test_il_pannello_mostra_la_voce_con_l_etichetta(lingua, etichetta):
    """Il pannello ha l'etichetta della voce in italiano e in inglese; il riassunto la mostra."""
    assert pannello.LABELS["giro_veloce"] == "label_fast_run"
    assert pannello.t("label_fast_run", lingua) == etichetta
    righe = dict(impostazioni.summary_easy(impostazioni.defaults(), lingua))
    assert righe[etichetta] in ("sì", "yes")


def test_la_frase_esatta_e_in_coda_alla_riga_ordine_fisso():
    """La frase approvata dal pilota chiude la riga «Ordine fisso» di AGENTS.md (il nucleo resta a 50 righe)."""
    righe = originali.percorso(ROOT, "AGENTS.md", "it").read_text(encoding="utf-8").splitlines()
    ordine = next(r for r in righe if r.startswith("- Ordine fisso:"))
    assert ordine.endswith(" " + FRASE_NUCLEO)
    assert len(righe) <= 50


def test_la_regola_e_nelle_skill_lavoro_e_operazioni():
    """Le skill `lavoro` e `operazioni` nominano la regola (G.38)."""
    lavoro = originali.percorso(ROOT, "_docs/metodo/lavoro/SKILL.md", "it").read_text(encoding="utf-8")
    operazioni = originali.percorso(ROOT, "_docs/metodo/operazioni/SKILL.md", "it").read_text(encoding="utf-8")
    assert "G.38" in lavoro and "suite e2e" in lavoro and "giro_veloce" in lavoro
    assert "un giro completo per ramo, sul commit da unire (G.38), non uno per prova" in operazioni
