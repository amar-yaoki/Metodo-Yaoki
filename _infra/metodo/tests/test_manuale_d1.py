"""D.1 (lista METODO): il manuale si genera dai .md, con tabelle e codici dentro la pagina.

Criterio: `gen_manuale.py` produce `METODO-YAOKI.tex` + PDF dai soli file .md del metodo,
con tabelle che non escono dalla pagina. L'indice e' deciso: `_infra/metodo/manuale/indice.json`.
"""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve()
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import gen_manuale  # noqa: E402

INDEX = ROOT / "_infra" / "metodo" / "manuale" / "indice.json"
HAS_XELATEX = shutil.which("xelatex") is not None


def test_special_characters_are_escaped():
    out = gen_manuale.escape_latex("# $ % & _ { } ~ ^ \\")
    for piece in ("\\#", "\\$", "\\%", "\\&", "\\_", "\\{", "\\}",
                  "\\textasciitilde{}", "\\textasciicircum{}", "\\textbackslash{}"):
        assert piece in out, piece


def test_headings_become_sections():
    out = gen_manuale.markdown_to_latex("# Titolo tolto\n\n## Sezione\n\n### Sotto\n\n#### Quattro\n")
    assert "Titolo tolto" not in out
    assert "\\section{Sezione}" in out
    assert "\\subsection{Sotto}" in out
    assert "\\subsubsection*{Quattro}" in out


def test_front_matter_and_html_comments_disappear():
    text = ("---\nname: regia\ndescription: \"una prova\"\n---\n\n"
            "# Titolo tolto\n\n<!-- Rev: R01 2026-10-12 -->\nTesto vero.\n")
    out = gen_manuale.markdown_to_latex(text)
    assert "name:" not in out
    assert "description:" not in out
    assert "<!--" not in out
    assert "Rev: R01" not in out
    assert "Testo vero." in out


def test_inline_markup():
    out = gen_manuale.markdown_to_latex(
        "**grassetto** e *corsivo* e `codice_con_underscore` e [testo](https://esempio.it/a_b).\n")
    assert "\\textbf{grassetto}" in out
    assert "\\emph{corsivo}" in out
    assert "\\texttt{codice\\_\\allowbreak{}con\\_\\allowbreak{}underscore}" in out
    assert "testo" in out
    assert "\\url{https://esempio.it/a_b}" in out


def test_code_block_wraps_and_table_stays_inside():
    code = "```python\n" + "x = " + "1 + " * 80 + "0\n```\n"
    out = gen_manuale.markdown_to_latex(code)
    assert "\\begin{CodeBlock}" in out
    assert "breaklines=true" in gen_manuale.preamble()
    table = gen_manuale.markdown_to_latex("| A | B |\n|---|---|\n| x | y |\n")
    assert "\\begin{tabularx}{\\textwidth}" in table
    assert "X" in table.split("\\begin{tabularx}")[1].split("}")[0] or "X" in table


def fake_root(tmp_path: Path, index: dict, files: dict[str, str]) -> Path:
    """Una radice finta con indice finto e file di partenza."""
    root = tmp_path / "radice"
    (root / "_infra" / "metodo" / "manuale").mkdir(parents=True)
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8")
    (root / "_infra" / "metodo" / "manuale" / "indice.json").write_text(
        json.dumps(index, ensure_ascii=False), encoding="utf-8")
    return root


def test_chapters_and_appendices_follow_the_index(tmp_path):
    index = {
        "titolo": "Manuale finto", "autore": "Autore",
        "parti": [
            {"titolo": "Prima parte", "capitoli": [
                {"titolo": "Capitolo Uno", "file": ["uno.md"]},
                {"titolo": "Capitolo Due", "file": ["due.md"]}]},
            {"titolo": "Seconda parte", "capitoli": [
                {"titolo": "Capitolo Tre", "file": ["tre.md"]}]},
        ],
        "appendici": [
            {"titolo": "Appendice Con File", "file": ["quattro.md"]},
            {"titolo": "Appendice Di Testo", "file": [], "testo": "Testo scritto nell'indice."},
        ],
    }
    files = {"uno.md": "# Uno\n\ntesto uno\n", "due.md": "# Due\n\ntesto due\n",
             "tre.md": "# Tre\n\ntesto tre\n", "quattro.md": "# Quattro\n\ntesto quattro\n"}
    root = fake_root(tmp_path, index, files)
    tex = gen_manuale.write_tex(gen_manuale.load_index(root), root)
    out = tex.read_text(encoding="utf-8")
    assert tex == root / "_docs" / "manuale" / "METODO-YAOKI.tex"
    positions = [out.index(f"\\chapter{{{title}}}") for title in
                 ("Capitolo Uno", "Capitolo Due", "Capitolo Tre", "Appendice Con File", "Appendice Di Testo")]
    assert positions == sorted(positions), positions
    assert "\\part{Prima parte}" in out and "\\part{Seconda parte}" in out
    assert "\\appendix" in out
    assert "Testo scritto nell'indice." in out


def test_missing_file_returns_2_and_writes_nothing(tmp_path):
    index = {"titolo": "X", "autore": "Y", "parti": [
        {"titolo": "P", "capitoli": [{"titolo": "C", "file": ["manca.md"]}]}], "appendici": []}
    root = fake_root(tmp_path, index, {})
    assert gen_manuale.build(root) == 2
    assert not (root / "_docs" / "manuale" / "METODO-YAOKI.tex").exists()


def test_real_index_files_exist():
    index = gen_manuale.load_index(ROOT)
    assert gen_manuale.missing_files(index, ROOT) == []


def radice_vera(tmp_path: Path) -> Path:
    """Una radice con l'indice vero del manuale e una copia dei file che elenca (M.15).

    Il manuale si compila qui, in una cartella temporanea: la prova è la stessa, ma non
    riscrive `_docs/manuale/` del repository.
    """
    index = json.loads(INDEX.read_text(encoding="utf-8"))
    capitoli = [c for parte in index.get("parti") or [] for c in parte.get("capitoli") or []]
    voci = capitoli + list(index.get("appendici") or [])
    files = {rel: (ROOT / rel).read_text(encoding="utf-8", errors="replace")
             for voce in voci for rel in voce.get("file") or []}
    return fake_root(tmp_path, index, files)


@pytest.mark.skipif(not HAS_XELATEX, reason="xelatex non installato")
def test_real_manual_compiles_without_overfull(tmp_path):
    root = radice_vera(tmp_path)
    tex = root / "_docs" / "manuale" / "METODO-YAOKI.tex"
    pdf = root / "_docs" / "manuale" / "METODO-YAOKI.pdf"
    log = root / "_docs" / "manuale" / "METODO-YAOKI.log"
    assert gen_manuale.build(root) == 0
    assert tex.is_file() and pdf.is_file()
    text = log.read_text(encoding="utf-8", errors="replace")
    widths = [float(w) for w in re.findall(r"Overfull \\hbox \(([\d.]+)pt too wide\)", text)]
    assert [w for w in widths if w > 20] == [], widths
    assert [w for w in widths if w > 5] == [], widths
    assert "Metodo Yaoki" in tex.read_text(encoding="utf-8")


@pytest.mark.parametrize("found", [True, False])
def test_tex_does_not_depend_on_the_fonts_of_the_system(monkeypatch, found):
    """M.21: the .tex is the same on every system; the font is chosen by LaTeX at compile time (G.6 compares it with the committed one)."""
    monkeypatch.setattr(Path, "is_file", lambda self: found)
    reference = gen_manuale.preamble()
    monkeypatch.undo()
    assert reference == gen_manuale.preamble()
    assert r"\IfFontExistsTF{Consolas}" in reference and r"\IfFontExistsTF{Hiragino Sans}" in reference
    assert r"Nana korobi ya oki" in reference
