"""A.1 (lista METODO): controllo automatico delle regole SEO di base su una pagina pubblica e sul sito.

Pagina: titolo (≤ 60), description (70–160), un solo h1, canonico, lang, OpenGraph, JSON-LD, alt delle
immagini, codice 200, testo presente senza JavaScript. Sito: robots.txt con decisione sui robot delle IA,
sitemap.xml. Esito: elenco dei problemi (vuoto = ✓). È un avviso, non un blocco.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_seo as cs  # noqa: E402

TEXT = "Testo vero della pagina, leggibile senza JavaScript. " * 10
GOOD = f"""<!doctype html><html lang="it"><head>
<title>Scarpe su misura a Milano | Bottega</title>
<meta name="description" content="Scarpe su misura cucite a mano a Milano: prendi la misura in bottega e ricevi il paio in sei settimane.">
<link rel="canonical" href="https://esempio.it/scarpe">
<meta property="og:title" content="Scarpe su misura"><meta property="og:description" content="Cucite a mano">
<meta property="og:image" content="https://esempio.it/og.jpg"><meta property="og:url" content="https://esempio.it/scarpe">
<script type="application/ld+json">{{"@context":"https://schema.org","@type":"LocalBusiness","name":"Bottega"}}</script>
</head><body><h1>Scarpe su misura</h1><p>{TEXT}</p><img src="a.jpg" alt="Scarpa in cuoio marrone"></body></html>"""
BAD = """<!doctype html><html><head><title>Home</title></head>
<body><h1>Uno</h1><h1>Due</h1><div id="app"></div><img src="a.jpg"></body></html>"""


def test_good_page_has_no_problems():
    assert cs.check_page(GOOD, 200) == []


def test_bad_page_lists_every_problem():
    problems = " | ".join(cs.check_page(BAD, 200))
    for needle in ("description", "h1", "canonico", "lang", "OpenGraph", "JSON-LD", "alt", "testo"):
        assert needle in problems, needle


def test_status_and_title_length():
    long_title = GOOD.replace("Scarpe su misura a Milano | Bottega", "x" * 70)
    assert any("titolo" in p for p in cs.check_page(long_title, 200))
    assert any("404" in p for p in cs.check_page(GOOD, 404))


def test_robots_needs_ai_decision_and_sitemap():
    assert cs.check_robots("User-agent: *\nDisallow: /admin\nSitemap: https://esempio.it/sitemap.xml") == [
        "robots.txt: nessuna decisione sui robot delle IA (GPTBot, ClaudeBot, PerplexityBot, Google-Extended)"]
    assert cs.check_robots("User-agent: GPTBot\nAllow: /\nSitemap: https://esempio.it/sitemap.xml") == []
    assert any("Sitemap" in p for p in cs.check_robots("User-agent: ClaudeBot\nDisallow: /"))


def test_duplicate_description_and_shortcode_garbage():
    """a site 13/10: two descriptions, the first full of page-builder shortcodes."""
    # the garbage comes FIRST, as on the real site: a check that keeps only the last description misses it
    page = GOOD.replace('<meta name="description"', '<meta name="description" content="[et_pb_section fb_built=1]Testo">\n<meta name="description"', 1)
    problems = " | ".join(cs.check_page(page, 200))
    assert "2 meta description" in problems
    assert "codice del costruttore" in problems
