"""N.48 (lista METODO): nella scheda Impostazioni le voci stanno in riquadri su 3 colonne da computer, 2 da tablet e 1
da telefono, senza scorrimento orizzontale; la (i) apre il riquadro della spiegazione senza spostare i campi.
Qui si controllano la struttura della pagina e le regole dello stile; la larghezza vera si guarda nel browser."""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import pannello  # noqa: E402

MODELLO = HERE / "pannello.html"
STILE = HERE / "stile" / "pannello.css"  # le classi del solo pannello (fuori dal Piano, tetto M.8)


def test_i_campi_stanno_in_un_contenitore_a_griglia():
    """Nel modulo delle impostazioni tutti i campi stanno dentro un solo contenitore `y-campi`."""
    modello = MODELLO.read_text(encoding="utf-8")
    assert re.search(r'<div class="y-campi">\s*\{\{campi\}\}\s*</div>', modello)


def test_tre_colonne_da_computer_due_da_tablet_una_da_telefono():
    """Lo stile dà 3 colonne di base, 2 sotto i 1024 px e 1 sotto i 640 px."""
    css = STILE.read_text(encoding="utf-8")
    assert re.search(r"\.y-campi\s*\{[^}]*display:\s*grid[^}]*grid-template-columns:\s*repeat\(3,", css)
    assert re.search(r"@media\s*\(max-width:\s*1024px\)\s*\{\s*\.y-campi\s*\{\s*grid-template-columns:\s*repeat\(2,", css)
    assert re.search(r"@media\s*\(max-width:\s*640px\)\s*\{\s*\.y-campi\s*\{\s*grid-template-columns:\s*1fr", css)


def test_ogni_campo_e_un_riquadro():
    """Dentro la griglia ogni voce ha il suo riquadro (bordo e spazio interno)."""
    css = STILE.read_text(encoding="utf-8")
    assert re.search(r"\.y-campi\s*>\s*\.y-field\s*\{[^}]*border:[^}]*padding:", css)


def test_le_colonne_non_allargano_la_pagina():
    """Una colonna non si allarga oltre lo spazio (minmax 0): niente scorrimento orizzontale con testi lunghi."""
    css = STILE.read_text(encoding="utf-8")
    assert "repeat(3, minmax(0, 1fr))" in css and "repeat(2, minmax(0, 1fr))" in css
