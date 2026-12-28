"""N.26 (lista METODO): i Piani hanno lo stile del Metodo.

Il Piano di un progetto (da una lista finta, con `--lista`) e il Piano dei Piani si generano in `tmp_path`:
dentro c'è il testo di `_infra/metodo/stile/yaoki.css`, c'è la regola del tema scuro, e non c'è nessuna
risorsa esterna (Google Fonts, `@import`, fogli collegati) né un riferimento a un prodotto.
"""
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import gen_piano as g  # noqa: E402
import gen_piani  # noqa: E402

STILE = HERE.parent / "metodo" / "stile" / "yaoki.css"
LISTA = """# ACCETTAZIONE PROVA R01 — 11/10/2026

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| T.1 | un punto | processo | verificato | 11/10 | criterio · pilota:11/10 | | |
| T.2 | un altro punto | processo | da fare | 11/10 | criterio | | |
"""
METODO = """# ACCETTAZIONE METODO R01

## Rotta — ordine di lavoro

- 1. Fase N: N.1

## Fase N

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| N.1 | un punto del Metodo | processo | provato | 22/10 | criterio · test:x.py | | |
"""


def stile() -> str:
    """Il testo di `yaoki.css` senza il commento di provenienza (le pagine non nominano altri progetti)."""
    text = STILE.read_text(encoding="utf-8")
    head, sep, body = text.partition("*/")
    return (body if sep and head.lstrip().startswith("/*") else text).strip()


def esterne(page: str) -> list[str]:
    """Quello che una pagina generata non deve contenere: risorse da fuori e riferimenti a un prodotto.

    L'unico `<link>` ammesso è la favicon dentro l'indirizzo (`rel="icon"` con `href` che comincia con `data:`).
    """
    fuori = [bad for bad in ("fonts.googleapis", "fonts.gstatic", "@import", "url(http",
                             "get" + "y" + "ui", "Get" + "Y" + "ui", "PJ-") if bad in page]
    return fuori + [link for link in re.findall(r"<link[^>]*>", page)
                    if not re.fullmatch(r'<link rel="icon" href="data:[^"]*">', link)]


def test_the_piano_of_a_project_has_the_style_of_the_metodo(tmp_path):
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-11_10_2026.md"
    lista.write_text(LISTA, encoding="utf-8")
    assert g.main(["--lista", str(lista)]) == 0
    page = (tmp_path / "piano" / "PIANO-PROVA.html").read_text(encoding="utf-8")
    assert stile() in page and "prefers-color-scheme: dark" in page
    assert esterne(page) == []
    assert '<script src="PIANO-PROVA.data.js"></script>' in page  # il dato locale resta com'è


def test_the_piano_dei_piani_has_the_style_of_the_metodo(tmp_path):
    (tmp_path / "_docs").mkdir()
    (tmp_path / "_docs" / "ACCETTAZIONE-METODO-R01-11_10_2026.md").write_text(METODO, encoding="utf-8")
    page = gen_piani.render(gen_piani.collect(tmp_path), tmp_path / "_docs" / "piano", "22/10/2026 10:00")
    assert stile() in page and "prefers-color-scheme: dark" in page
    assert esterne(page) == []
