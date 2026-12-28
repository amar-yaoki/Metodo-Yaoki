"""Prova del pilota per A.1 (Metodo Yaoki R04): il controllo SEO su un sito finto, via HTTP come un sito vero.

Avvia un piccolo server locale con una pagina giusta, una con errori messi apposta, robots.txt senza
decisione sui robot delle IA e sitemap.xml; poi esegue il controllo e confronta con l'atteso.
Siti veri (dipendono dalla rete, fuori dalla pagina Prove): sh _infra/metodo/lancia.sh _infra/metodo/controlla_seo.py --url <indirizzo>

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_seo.py
"""
import functools
import http.server
import re
import sys
import tempfile
import threading
from pathlib import Path

import testi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controlla_seo as cs  # noqa: E402
import originali  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent / "tests"))
from test_seo_a1 import GOOD  # noqa: E402  (the same good page as the test)

BAD = """<!doctype html><html><head><title>Home</title></head>
<body><h1>Uno</h1><h1>Due</h1><div id="app"></div><img src="a.jpg"></body></html>"""
# (file, what it is, problems that must appear, as keys of the dictionary; empty = must be clean)
CASES = [
    ("buona.html", "script.prova_seo.good_page", []),
    ("errata.html", "script.prova_seo.bad_page",
     ["desc_missing", "h1_count", "canonical_missing", "lang_missing", "opengraph_incomplete", "jsonld_missing", "imgs_no_alt", "text_short"]),
    ("robots.txt", "script.prova_seo.robots", ["robots_no_ai"]),
    ("sitemap.xml", "script.prova_seo.sitemap", []),
]


def words_of(key: str) -> str:
    """The longest fixed part of a message of `controlla_seo.py`, in the language it speaks here (R.5)."""
    text = testi.t(f"script.controlla_seo.{key}", originali.lingua_scelta(originali.ROOT))
    return max(re.split(r"\{\w+\}", text), key=len).strip()


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main() -> int:
    """Serve the fake site, run the check, compare."""
    sys.stdout.reconfigure(encoding="utf-8")
    with tempfile.TemporaryDirectory(prefix="prova-seo-") as tmp:
        d = Path(tmp)
        (d / "buona.html").write_text(GOOD, encoding="utf-8")
        (d / "errata.html").write_text(BAD, encoding="utf-8")
        (d / "robots.txt").write_text("User-agent: *\nDisallow: /privato\nSitemap: http://127.0.0.1/sitemap.xml\n", encoding="utf-8")
        (d / "sitemap.xml").write_text("<urlset></urlset>", encoding="utf-8")
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=tmp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{server.server_port}/"
        try:
            result = cs.check_site([base + "buona.html", base + "errata.html"])
        finally:
            server.shutdown()
    ok = True
    print(testi.messaggio("script.prova_seo.header") + "\n")
    for name, what, needles in CASES:
        problems = result.get(base + name, [testi.messaggio("script.prova_seo.not_checked")])
        text = " | ".join(problems)
        good = (not problems) if not needles else all(words_of(n) in text for n in needles)
        ok &= good
        outcome = testi.messaggio("script.prova_seo.found", n=len(problems)) if problems else testi.messaggio("script.prova_seo.in_order")
        print(f"{'✓' if good else '✗'} {testi.messaggio(what)}: {outcome}")
        for p in problems:
            print(f"     · {p}")
    print("\n" + testi.messaggio("script.prova_seo.esito_ok" if ok else "script.prova_seo.esito_bad"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
