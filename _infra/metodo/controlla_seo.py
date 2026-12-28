"""Controllo SEO di base (Metodo Yaoki R04, punto A.1; regole in _docs/metodo/seo/SKILL.md).

Legge in sola lettura le pagine pubbliche di un sito e controlla le regole di base: titolo, description,
un solo h1, canonico, lang, OpenGraph, JSON-LD, alt delle immagini, codice di risposta, testo presente
senza JavaScript; per il sito robots.txt (con la decisione sui robot delle IA) e sitemap.xml.
È un avviso, non un blocco: i problemi diventano punti nella lista del progetto.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_seo.py <file con un indirizzo per riga>     es. PJ-x/docs/SEO-PAGINE.txt
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_seo.py --url https://sito.it/ [altri indirizzi]
"""
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

import testi

ROOT = Path(__file__).resolve().parents[2]
TIMEOUT, MAX_BYTES = 15, 2_000_000  # limits on external data (sicurezza: limiti espliciti)
AI_BOTS = ("GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended")
MIN_TEXT = 200  # characters of visible text without JavaScript


class Page(HTMLParser):
    """Collects what the SEO rules look at, from the HTML as the server sends it (no JavaScript)."""

    def __init__(self):
        super().__init__()
        self.lang, self.title, self.meta, self.links, self.count, self.all_meta = None, "", {}, {}, {}, []
        self.h1, self.imgs_no_alt, self.jsonld, self.text = 0, 0, 0, []
        self._in, self._skip = None, 0

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang") or None
        elif tag == "title":
            self._in = "title"
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key.lower()] = a.get("content", "")
                self.count[key.lower()] = self.count.get(key.lower(), 0) + 1
                self.all_meta.append((key.lower(), a.get("content", "")))
        elif tag == "link" and a.get("rel"):
            self.links[a["rel"].lower()] = a.get("href", "")
        elif tag == "h1":
            self.h1 += 1
        elif tag == "img" and "alt" not in a:
            self.imgs_no_alt += 1
        elif tag == "script":
            self._skip += 1
            if a.get("type", "").lower() == "application/ld+json":
                self.jsonld += 1
        elif tag in ("style", "noscript"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in = None
        elif tag in ("script", "style", "noscript") and self._skip:
            self._skip -= 1

    def handle_data(self, data):
        if self._in == "title":
            self.title += data
        elif not self._skip:
            self.text.append(data)


def check_page(html: str, status: int) -> list[str]:
    """Problems of one page (empty list = all rules respected)."""
    out = [] if status == 200 else [testi.messaggio("script.controlla_seo.http_status", ROOT, status=status)]
    p = Page()
    p.feed(html)
    title, desc = " ".join(p.title.split()), p.meta.get("description", "").strip()
    if not title:
        out.append(testi.messaggio("script.controlla_seo.title_missing", ROOT))
    elif len(title) > 60:
        out.append(testi.messaggio("script.controlla_seo.title_len", ROOT, n=len(title)))
    if p.count.get("description", 0) > 1:
        out.append(testi.messaggio("script.controlla_seo.desc_count", ROOT, n=p.count["description"]))
    if any(re.search(r"\[/?[a-z]+_[a-z_]+[ \]]", v) for k, v in p.all_meta if k in ("description", "og:description")):
        out.append(testi.messaggio("script.controlla_seo.desc_shortcode", ROOT))
    if not desc:
        out.append(testi.messaggio("script.controlla_seo.desc_missing", ROOT))
    elif not 70 <= len(desc) <= 160:
        out.append(testi.messaggio("script.controlla_seo.desc_len", ROOT, n=len(desc)))
    if p.h1 != 1:
        out.append(testi.messaggio("script.controlla_seo.h1_count", ROOT, n=p.h1))
    if not p.links.get("canonical"):
        out.append(testi.messaggio("script.controlla_seo.canonical_missing", ROOT))
    if not p.lang:
        out.append(testi.messaggio("script.controlla_seo.lang_missing", ROOT))
    missing_og = [k for k in ("og:title", "og:description", "og:image", "og:url") if not p.meta.get(k)]
    if missing_og:
        out.append(testi.messaggio("script.controlla_seo.opengraph_incomplete", ROOT, campi=", ".join(missing_og)))
    if not p.jsonld:
        out.append(testi.messaggio("script.controlla_seo.jsonld_missing", ROOT))
    if p.imgs_no_alt:
        out.append(testi.messaggio("script.controlla_seo.imgs_no_alt", ROOT, n=p.imgs_no_alt))
    text = " ".join(" ".join(p.text).split())
    if len(text) < MIN_TEXT:
        out.append(testi.messaggio("script.controlla_seo.text_short", ROOT, n=len(text), minimo=MIN_TEXT))
    return out


def check_robots(robots: str) -> list[str]:
    """Problems of robots.txt: no written decision on AI robots, no sitemap."""
    out = []
    if not any(re.search(rf"^\s*User-agent:\s*{b}\b", robots, re.IGNORECASE | re.MULTILINE) for b in AI_BOTS):
        out.append(testi.messaggio("script.controlla_seo.robots_no_ai", ROOT, bot=", ".join(AI_BOTS)))
    if not re.search(r"^\s*Sitemap:\s*\S+", robots, re.IGNORECASE | re.MULTILINE):
        out.append(testi.messaggio("script.controlla_seo.robots_no_sitemap", ROOT))
    return out


def fetch(url: str) -> tuple[int, str]:
    """GET with time and size limits; (status, text). Network errors become status 0."""
    req = urllib.request.Request(url, headers={"User-Agent": "MetodoYaoki-SEO-check/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            return r.status, r.read(MAX_BYTES).decode(r.headers.get_content_charset() or "utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        return 0, str(e)


def check_site(urls: list[str]) -> dict[str, list[str]]:
    """{address: problems} for each page, plus robots.txt and sitemap.xml of each site."""
    result, sites = {}, []
    for u in urls:
        status, html = fetch(u)
        result[u] = ([testi.messaggio("script.controlla_seo.unreachable", ROOT, errore=html[:80])]
                     if status == 0 else check_page(html, status))
        base = f"{urlparse(u).scheme}://{urlparse(u).netloc}/"
        if base not in sites:
            sites.append(base)
    for base in sites:
        status, robots = fetch(urljoin(base, "robots.txt"))
        result[urljoin(base, "robots.txt")] = (check_robots(robots) if status == 200
                                               else [testi.messaggio("script.controlla_seo.robots_status", ROOT, status=status)])
        status, _ = fetch(urljoin(base, "sitemap.xml"))
        result[urljoin(base, "sitemap.xml")] = ([] if status == 200
                                                else [testi.messaggio("script.controlla_seo.sitemap_status", ROOT, status=status)])
    return result


def main(argv: list[str]) -> int:
    """Print ✓/✗ per address with the reasons. Always exit 0: it is a warning, not a block."""
    sys.stdout.reconfigure(encoding="utf-8")
    if not argv:
        print(testi.messaggio("script.controlla_seo.usage", ROOT))
        return 1
    urls = argv[1:] if argv[0] == "--url" else [l.strip() for l in open(argv[0], encoding="utf-8") if l.strip() and not l.startswith("#")]
    result = check_site(urls)
    for addr, problems in result.items():
        print(testi.messaggio("script.controlla_seo.page_line", ROOT,
                              mark="✓" if not problems else "✗", addr=addr))
        for p in problems:
            print(testi.messaggio("script.controlla_seo.problem_line", ROOT, problema=p))
    bad = sum(1 for p in result.values() if p)
    print(testi.messaggio("script.controlla_seo.esito", ROOT, ok=len(result) - bad, tot=len(result)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
