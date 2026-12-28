"""P.15 (lista METODO): il Piano a colpo d'occhio.

Prima schermata di al massimo 5 blocchi; le fasi sono bottoni che aprono un <dialog> con i punti;
la fase in corso ha colore e parola diversi; nessun dato si perde (passa dietro un clic);
IA e potenza per punto, o «non registrata». La logica pura della pagina (tra i segni P15) gira con node.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

LIST = """# ACCETTAZIONE PROVA R01 — 16/10/2026

## Fase A — Prima fase

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| A.1 | Primo punto | fatto e firmato | processo | verificato | 11/10 | criterio · test:_infra/piano/tests/x.py · pilota:12/10 | |
| A.2 | Secondo punto | fatto da una IA esterna | processo | provato | 12/10 | criterio · ia:deepseek-v4 | |

## Fase B — Seconda fase

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| B.1 | Terzo punto | in corso | processo | in lavorazione | 15/10 | criterio · controllo:_infra/metodo/y.py | |
| B.2 | Quarto punto | da fare | processo | da fare | 15/10 | criterio | |

## Fase C — Terza fase

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| C.1 | Quinto punto | futuro | processo | da approvare | 16/10 | criterio | |
"""

PAGE = g.TEMPLATE.read_text(encoding="utf-8")
NODE = shutil.which("node")


def pure_block() -> str:
    m = re.search(r"/\*P15-PURE\*/(.*?)/\*P15-END\*/", PAGE, re.S)
    assert m, "mancano i segni /*P15-PURE*/ … /*P15-END*/ con la logica pura"
    return m.group(1)


def run_js(expr: str, data: dict):
    script = ("const DATA = " + json.dumps(data) + ";\nconst esc = s => String(s ?? '');\n"
              "const costTxt = c => c ? Object.entries(c).map(([k, v]) => v + ' ' + k).join(' + ') : '';\n"
              + pure_block() + "\nconsole.log(JSON.stringify(" + expr + "));")
    r = subprocess.run([NODE, "-e", script], capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def parsed() -> dict:
    d = g.parse(LIST)
    g.work_log(d, [])
    return d


# (a) a button for every phase and a <dialog> holding the points
def test_each_phase_is_a_button_that_opens_a_dialog():
    assert re.search(r'<dialog[^>]*id="fase-dialog"', PAGE)
    assert 'class="fase-btn' in PAGE and "showModal()" in PAGE
    assert 'data-fase="' in PAGE
    # the dialog lists the points with state, IA and power, cost, who verified
    for needle in ("iaTxt(i)", "verTxt(i)", "costTxt(i.costo)", "faseDate(s)", "faseFiles(s)"):
        assert needle in PAGE, needle


# (b) the current phase differs by colour AND by word/icon, in every state
def test_phase_states_have_colour_and_word():
    for stato, parola in (("corso", "in corso"), ("chiusa", "chiusa"), ("futura", "futura"), ("ferma", "ferma")):
        assert re.search(rf'{stato}:\s*{{[^}}]*parola:\s*"{parola}"[^}}]*icona:\s*"[^"]+"', PAGE), stato
        assert f".fase-btn.{stato}" in PAGE, stato


@pytest.mark.skipif(not NODE, reason="serve node per eseguire la logica pura della pagina")
def test_phase_state_is_computed_from_the_points():
    d = parsed()
    states = run_js("DATA.sections.filter(s => s.items.length).map(s => faseStato(s))", d)
    assert states == ["corso", "corso", "futura"]  # A: provato attende te; B: in lavorazione; C: nulla avviato
    done = {"sections": [{"title": "Fase Z", "items": [{"id": "Z.1", "stato": "verificato"}], "notes": [], "bullets": []}]}
    assert run_js("faseStato(DATA.sections[0])", done) == "chiusa"
    parked = {"sections": [{"title": "Fase Z", "items": [{"id": "Z.1", "stato": "verificato"}, {"id": "Z.2", "stato": "da_fare"}],
                            "notes": [], "bullets": []}]}
    assert run_js("faseStato(DATA.sections[0])", parked) == "ferma"


# (c) at most 5 blocks in the first screen; everything else folded behind a click
def test_first_screen_has_at_most_five_blocks_and_the_rest_is_folded():
    blocks = re.findall(r'data-blocco="([a-z]+)"', PAGE.split("<script")[0])
    assert 1 <= len(blocks) <= 5 and len(set(blocks)) == len(blocks), blocks
    assert blocks == ["aree", "pilota", "costi", "corso", "fasi"]
    html = PAGE.split("<script")[0]
    tutto = html.index('id="tutto"')
    assert re.search(r'<details[^>]*id="tutto"(?![^>]*\bopen\b)', html)  # closed
    for folded in ('id="score"', 'id="warn"', 'aria-label="Riepilogo"', 'id="phases"', 'id="cruscotto"'):
        assert html.index(folded) > tutto or folded in ('id="cruscotto"',), folded
    assert html.index('data-blocco="fasi"') < tutto


# (d) nothing is lost: every point of the JSON is in the page, in the full view and in its phase
def test_every_point_is_still_in_the_page(tmp_path):
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-16_10_2026.md"
    lista.write_text(LIST, encoding="utf-8")
    assert g.main(["--lista", str(lista)]) == 0
    out = tmp_path / "piano"
    page = (out / "PIANO-PROVA.html").read_text(encoding="utf-8")
    data = json.loads((out / "PIANO-PROVA.json").read_text(encoding="utf-8"))
    ids = [i["id"] for s in data["sections"] for i in s["items"]]
    assert ids == ["A.1", "A.2", "B.1", "B.2", "C.1"]
    assert '<script src="PIANO-PROVA.data.js">' in page  # M.8: the data is in the script next to the page, not embedded
    assert "function itemHtml" in page and "function renderPhases" in page  # the old full view is kept
    # the old sections stay reachable: tables, warnings, rota, summary and filters
    for kept in ('id="score"', 'id="warn"', 'id="legend"', 'id="q"', 'id="phases"', "function renderCruscotto"):
        assert kept in page, kept


# (e) IA and power per point, or «non registrata», never invented
@pytest.mark.skipif(not NODE, reason="serve node per eseguire la logica pura della pagina")
def test_ia_and_power_or_not_registered():
    d = parsed()
    items = {i["id"]: i for s in d["sections"] for i in s["items"]}
    assert "ia:deepseek-v4" in [t.lower() for t in items["A.2"]["prove"]]
    got = run_js("DATA.sections.flatMap(s => s.items).map(i => [i.id, iaTxt(i)])", d)
    by = dict(got)
    assert "deepseek-v4" in by["A.2"]
    assert "non registrata" in by["A.1"] and "non registrata" in by["B.1"]
    assert "deepseek-v4" not in by["A.1"]  # nothing invented
    with_work = {"sections": [{"title": "Fase Z", "notes": [], "bullets": [], "items": [
        {"id": "Z.1", "stato": "provato", "prove": ["pilota:13/10"],
         "lavoro": {"modelli": ["Claude Sonnet 5.5"], "potenza": "alta", "esterna": False, "verificato": "il pilota 13/10", "review": []}},
        {"id": "Z.2", "stato": "provato", "prove": [], "lavoro": {"modelli": ["Claude Sonnet 5.5"], "potenza": None, "esterna": False,
                                                                 "verificato": None, "review": []}}]}]}
    assert run_js("[iaTxt(DATA.sections[0].items[0]), iaTxt(DATA.sections[0].items[1])]", with_work) == [
        "Claude Sonnet 5.5 · alta", "Claude Sonnet 5.5 · potenza non registrata"]
    assert run_js("verTxt(DATA.sections[0].items[0])", with_work) == "il pilota 13/10"


@pytest.mark.skipif(not NODE, reason="serve node per eseguire la logica pura della pagina")
def test_phase_dates_and_files():
    d = parsed()
    s = d["sections"][0]
    assert run_js("faseDate(DATA.sections[0])", d) == "11/10 – 12/10"
    assert run_js("faseFiles(DATA.sections[1])", d) == ["_infra/metodo/y.py"]
    assert run_js("faseFiles(DATA.sections[0])", d) == ["_infra/piano/tests/x.py"]
    assert s["title"].startswith("Fase A")
