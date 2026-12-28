"""N.8 (lista METODO): «Piano dei Piani» generato dalle liste ACCETTAZIONE di tutti i progetti.

Per ogni progetto: urgenze, punti da verificare (provato), in corso (in lavorazione) e prossimo
punto della Rotta; un progetto nuovo si trova da solo; Rotta illeggibile → la pagina lo dice.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piani  # noqa: E402

METODO = """# ACCETTAZIONE METODO R01

## Rotta — ordine di lavoro

- Regola: le urgenze passano davanti.
- 1. Urgenza: U.1. U.2 rinviato dal pilota
- 2. Prove: P.1 → P.2 → P.3

## Urgenze

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| U.1 | permessi puliti | sicurezza | verificato | 11/10 | criterio · pilota:11/10 | |
| U.2 | token ruotato | sicurezza | da fare (rinviato dal pilota) | 11/10 | criterio | |
| U.3 | regole Anthropic | sicurezza | in lavorazione | 12/10 | criterio | |

## Fase P — Prove

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| P.1 | il Piano controlla i commit | processo | verificato | 11/10 | criterio · pilota:11/10 | |
| P.2 | il Piano controlla la CI | processo | provato | 12/10 | criterio · test:x.py | |
| P.3 | il Piano controlla i test | processo | da fare | 12/10 | criterio | |
"""

ALFA = """# ACCETTAZIONE ALFA R03

## Rotta — ordine di lavoro

- 1. Fase 1: C.1 → C.2

## Fase 1 — Bug

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| C.1 | import CSV | bug | NON approvato | 13/10 | criterio | |
| C.2 | sposta campo | bug | in lavorazione | 14/10 | criterio | |
"""


def make_root(tmp_path: Path) -> Path:
    (tmp_path / "_docs").mkdir()
    (tmp_path / "_docs" / "ACCETTAZIONE-METODO-R01-11_10_2026.md").write_text(METODO, encoding="utf-8")
    internal = tmp_path / "PJ-esempio.app" / "docs" / "internal"
    internal.mkdir(parents=True)
    (internal / "ACCETTAZIONE-ALFA-R02-01_10_2026.md").write_text("# vecchia\n", encoding="utf-8")
    (internal / "ACCETTAZIONE-ALFA-R03-09_10_2026.md").write_text(ALFA, encoding="utf-8")
    (tmp_path / "PJ-senzalista" / "docs" / "internal").mkdir(parents=True)
    return tmp_path


def groups_of(project: dict) -> dict:
    return {k: [it["id"] for it in v] for k, v in project["gruppi"].items()}


def test_two_lists_give_the_four_groups(tmp_path):
    projects = gen_piani.collect(make_root(tmp_path))
    assert [p["sigla"] for p in projects] == ["METODO", "ALFA"]
    metodo, altro = projects
    assert groups_of(metodo) == {"urgenze": ["U.2", "U.3"], "verificare": ["P.2"], "in_corso": ["U.3"]}
    assert metodo["prossimo"]["id"] == "P.2"
    assert groups_of(altro) == {"urgenze": [], "verificare": [], "in_corso": ["C.2"]}
    assert altro["prossimo"]["id"] == "C.2"  # C.1 NON approvato: saltato
    assert altro["fonte"].endswith("ACCETTAZIONE-ALFA-R03-09_10_2026.md")  # R più alto


def test_page_shows_groups_and_links_to_each_piano(tmp_path):
    root = make_root(tmp_path)
    page = gen_piani.render(gen_piani.collect(root), root / "_docs" / "piano", "15/10/2026 10:00")
    for label in ("Urgenze", "Da verificare", "In corso", "Prossimo della Rotta"):
        assert label in page, label
    assert 'href="PIANO-METODO.html"' in page
    assert 'href="../../PJ-esempio.app/docs/progettuali/PIANO-ALFA.html"' in page
    assert "P.2" in page and "il Piano controlla la CI" in page


def test_changing_a_state_changes_the_page(tmp_path):
    root = make_root(tmp_path)
    out = root / "_docs" / "piano"
    before = gen_piani.render(gen_piani.collect(root), out, "x")
    lista = root / "_docs" / "ACCETTAZIONE-METODO-R01-11_10_2026.md"
    lista.write_text(METODO.replace("| P.2 | il Piano controlla la CI | processo | provato |",
                                    "| P.2 | il Piano controlla la CI | processo | verificato |"), encoding="utf-8")
    projects = gen_piani.collect(root)
    assert groups_of(projects[0])["verificare"] == []
    assert projects[0]["prossimo"]["id"] == "P.3"
    assert gen_piani.render(projects, out, "x") != before


def test_new_project_is_found_without_touching_the_code(tmp_path):
    root = make_root(tmp_path)
    internal = root / "PJ-nuovo.it" / "docs" / "internal"
    internal.mkdir(parents=True)
    (internal / "ACCETTAZIONE-NUOVO-R01-15_10_2026.md").write_text(ALFA.replace("ALFA", "NUOVO"), encoding="utf-8")
    assert [p["sigla"] for p in gen_piani.collect(root)] == ["METODO", "ALFA", "NUOVO"]  # Metodo, poi cartelle PJ-* in ordine di nome


def test_unreadable_rotta_is_said_not_guessed(tmp_path):
    root = make_root(tmp_path)
    lista = root / "PJ-esempio.app" / "docs" / "internal" / "ACCETTAZIONE-ALFA-R03-09_10_2026.md"
    lista.write_text(ALFA.replace("- 1. Fase 1: C.1 → C.2", "- prima le cose importanti"), encoding="utf-8")
    altro = gen_piani.collect(root)[1]
    assert altro["prossimo"] is None
    page = gen_piani.render([altro], root / "_docs" / "piano", "x")
    assert "Rotta non leggibile" in page


def test_template_declares_utf8_within_first_1024_bytes():
    head = gen_piani.TEMPLATE.read_bytes()[:1024].decode("utf-8", errors="ignore").lower()
    assert '<meta charset="utf-8">' in head


def contrast(a: str, b: str) -> float:
    def lum(h):
        rgb = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


def test_project_colours_differ_and_meet_aa(tmp_path):
    root = make_root(tmp_path)
    for n in range(10):
        internal = root / f"PJ-p{n}" / "docs" / "internal"
        internal.mkdir(parents=True)
        (internal / f"ACCETTAZIONE-P{n}X-R01-15_10_2026.md").write_text(ALFA, encoding="utf-8")
    projects = gen_piani.collect(root)
    colours = [p["colore"] for p in projects]
    assert len(set(c["forte"] for c in colours)) == len(colours)
    for c in colours:
        assert re.fullmatch(r"#[0-9a-f]{6}", c["forte"]) and re.fullmatch(r"#[0-9a-f]{6}", c["tenue"])
        assert contrast(c["forte"], "#ffffff") >= 4.5  # testo bianco sulla testata del progetto
        assert contrast(c["forte"], c["tenue"]) >= 4.5  # testo colorato sui gruppi
