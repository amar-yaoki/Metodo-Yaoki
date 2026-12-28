"""A.2 (lista METODO): nei file toccati da un punto non ci sono colori o dimensioni scritti a mano fuori dai token.

Si guarda il testo (CSS, SCSS, Vue, HTML, JSX/TSX), non il linguaggio: vale per qualsiasi progetto.
Colori: #hex, rgb()/rgba(), hsl()/hsla(), anche nei valori arbitrari di Tailwind (text-[#f00]).
Dimensioni: valori in px/rem/em per font-size, margin, padding, gap, width/height, raggi, e i valori arbitrari
di Tailwind (p-[13px]). Esclusi: i file dei token e i valori 0, 1px (bordi), 100%.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_token as ct  # noqa: E402

GOOD = """.btn { color: var(--color-primary); padding: var(--space-2); border: 1px solid var(--line); margin: 0; }
<button class="bg-primary text-white px-4 py-2 rounded-md">Salva</button>"""
BAD = """.btn { color: #ff0000; padding: 13px; font-size: 0.9rem; background: rgba(0,0,0,.5); }
<button class="text-[#1a2b3c] p-[13px]">Salva</button>"""


def test_clean_file_has_no_findings():
    assert ct.findings(GOOD) == []


def test_hardcoded_values_are_found_with_their_line():
    found = ct.findings(BAD)
    values = [f["valore"] for f in found]
    for v in ("#ff0000", "13px", "0.9rem", "rgba(0,0,0,.5)", "text-[#1a2b3c]", "p-[13px]"):
        assert v in values, v
    assert {f["riga"] for f in found} == {1, 2}


def test_token_files_are_skipped():
    assert ct.is_token_file(Path("src/design/tokens.css"))
    assert ct.is_token_file(Path("tailwind.config.js"))
    assert not ct.is_token_file(Path("src/components/Button.vue"))


def test_custom_property_definitions_are_tokens():
    """`--color-primary: #2563eb;` defines a token, even outside a token file."""
    assert ct.findings(":root { --color-primary: #2563eb; --space-2: 8px; }") == []
    assert [f["valore"] for f in ct.findings(":root { --a: #fff; } .x { color: #000; }")] == ["#000"]
