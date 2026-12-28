"""Genera il manuale del Metodo Yaoki in LaTeX e PDF dai file .md (punto D.1).

L'indice e' deciso: `_infra/metodo/manuale/indice.json`. Lo script converte da solo il Markdown
(pandoc non serve) e scrive `_docs/manuale/METODO-YAOKI.tex`; se xelatex c'e', lo compila due
volte per indice e PDF. Tabelle e blocchi di codice restano dentro la pagina.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/gen_manuale.py
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import originali  # noqa: E402
import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT_NAME = "METODO-YAOKI"

BABEL = {"it": "italian", "en": "english"}[originali.lingua_scelta(ROOT)]  # R.5: «Chapter», «Contents»… in the language of the root
FRONT_MATTER = re.compile(r"\A\ufeff?---[ \t]*\n.*?\n---[ \t]*\n", re.S)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
BARE_URL = re.compile(r"(https?://[^\s<>()]+[^\s<>().,;:])")
CODE = re.compile(r"`([^`]+)`")
BOLD = re.compile(r"\*\*(.+?)\*\*", re.S)
ITALIC = re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", re.S)
JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]+")
LIST_ITEM = re.compile(r"^(\s*)([-*+]|\d+[.)])\s+(.*)$")
TABLE_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
BREAK_AFTER = re.compile(r"(\\_|[/\-])")
SYMBOLS = {
    "≥": r"$\geq$", "≤": r"$\leq$", "≈": r"$\approx$",
    "✅": r"$\checkmark$", "✓": r"$\checkmark$", "❌": r"$\times$", "✗": r"$\times$",
}
ESCAPES = {
    "\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
    "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
}
PAGES = re.compile(r"Output written on .*? \((\d+) pages?")


def index_path(root: Path) -> Path:
    """Percorso dell'indice del manuale dentro la radice data."""
    return root / "_infra" / "metodo" / "manuale" / "indice.json"


def output_dir(root: Path) -> Path:
    """Cartella di uscita del .tex e del PDF dentro la radice data."""
    return root / "_docs" / "manuale"


def load_index(root: Path) -> dict:
    """Legge l'indice del manuale (solo lettura) e lo ritorna come dizionario."""
    return json.loads(index_path(root).read_text(encoding="utf-8"))


def read_source(root: Path, rel: str) -> str:
    """Testo di un file di partenza dell'indice, con righe normalizzate a \\n."""
    return (root / rel).read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


def missing_files(index: dict, root: Path) -> list[str]:
    """Percorsi (relativi) elencati nell'indice che non esistono nella radice."""
    found = []
    chapters = [c for part in index.get("parti") or [] for c in part.get("capitoli") or []]
    for entry in chapters + list(index.get("appendici") or []):
        for rel in entry.get("file") or []:
            if not (root / rel).is_file():
                found.append(rel)
    return found


def first_font(names: tuple[str, ...], use: str, fallback: str = "") -> str:
    r"""Catena `\IfFontExistsTF` di fontspec: il primo font di `names` che LaTeX trova, altrimenti `fallback`. `use` ha il segnaposto {}.
    M.21: il font lo sceglie LaTeX alla compilazione, non questo script dai file del sistema: il .tex è uguale ovunque (G.6)."""
    out = fallback
    for name in reversed(names):
        out = r"\IfFontExistsTF{" + name + "}{" + use.replace("{}", name) + "}{" + out + "}"
    return out


def preamble() -> str:
    """Prefambolo LaTeX: font, tabelle larghe quanto il testo, verbatim che va a capo, giapponese."""
    lines = [
        r"\documentclass[11pt,a4paper]{book}",
        r"\usepackage{fontspec}",
        r"\usepackage[" + BABEL + "]{babel}",
        r"\usepackage[a4paper,margin=2.5cm]{geometry}",
        r"\usepackage{tabularx}",
        r"\usepackage{fvextra}",
        r"\usepackage{xcolor}",
        r"\usepackage{url}",
        r"\usepackage[hidelinks]{hyperref}",
        r"\usepackage{enumitem}",
        r"\usepackage{microtype}",
        r"\usepackage{amssymb}",
    ]
    lines.append(first_font(("Consolas", "DejaVu Sans Mono", "Menlo"), r"\setmonofont{{}}"))
    lines.append(first_font(("Yu Gothic", "Noto Sans CJK JP", "Hiragino Sans"),
                            r"\newfontfamily\japanesefont{{}}\newcommand{\giapponese}[1]{{\japanesefont #1}}",
                            r"\newcommand{\giapponese}[1]{Nana korobi ya oki}"))
    lines.extend([
        r"\setlength{\parindent}{0pt}",
        r"\setlength{\parskip}{0.5em}",
        r"\setlength{\emergencystretch}{6em}",
        r"\tolerance=2000",
        r"\pagestyle{plain}",
        r"\setlist{itemsep=0.15em,topsep=0.3em}",
        r"\renewcommand{\arraystretch}{1.15}",
        r"\DefineVerbatimEnvironment{CodeBlock}{Verbatim}"
        r"{breaklines=true,breakanywhere=true,fontsize=\small,frame=single,framesep=2mm}",
        "",
    ])
    return "\n".join(lines)


def escape_latex(text: str) -> str:
    """Protegge i caratteri speciali di LaTeX nel testo normale."""
    return "".join(ESCAPES.get(c, c) for c in text)


def text_escape(text: str) -> str:
    """Come escape_latex, e sostituisce i simboli che i font di testo non hanno (≥, ≤, ✅, …)."""
    return "".join(SYMBOLS[c] if c in SYMBOLS else ESCAPES.get(c, c) for c in text)


def allow_breaks(text: str) -> str:
    """Permette di andare a capo dopo / . - e dopo il _ protetto: niente parole fuori pagina."""
    return BREAK_AFTER.sub(r"\1\\allowbreak{}", text)


def code_span(text: str) -> str:
    """Codice in linea: testo protetto, con punti di a capo per i percorsi lunghi."""
    return "\\texttt{" + allow_breaks(escape_latex(text)) + "}"


def inline(text: str) -> str:
    """Converte il Markdown in linea: codice, link, URL, grassetto, corsivo, giapponese."""
    tokens = []

    def keep(built: str) -> str:
        tokens.append(built)
        return f"\x00{len(tokens) - 1}\x00"

    text = LINK.sub(lambda m: keep(f"{inline(m.group(1))}\\footnote{{\\url{{{m.group(2)}}}}}"), text)
    text = BARE_URL.sub(lambda m: keep("\\url{" + m.group(1) + "}"), text)
    text = CODE.sub(lambda m: keep(code_span(m.group(1))), text)
    text = allow_breaks(text_escape(text))
    text = BOLD.sub(r"\\textbf{\1}", text)
    text = ITALIC.sub(r"\\emph{\1}", text)
    for number, token in enumerate(tokens):
        text = text.replace(f"\x00{number}\x00", token)
    return JAPANESE.sub(lambda m: "\\giapponese{" + m.group(0) + "}", text)


def split_row(line: str) -> list[str]:
    """Celle di una riga di tabella, senza spezzare i | dentro un `codice`."""
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    cells, current, in_code = [], [], False
    for char in line:
        if char == "`":
            in_code = not in_code
        if char == "|" and not in_code:
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    cells.append("".join(current).strip())
    return cells


def table_latex(rows: list[list[str]]) -> str:
    """Tabella larga quanto il testo, con colonne X che vanno a capo: mai fuori dalla pagina."""
    columns = max(len(row) for row in rows)
    spec = "|" + "|".join([">{\\raggedright\\arraybackslash}X"] * columns) + "|"
    lines = [r"\begin{tabularx}{\textwidth}{" + spec + "}", r"\hline"]
    for row in rows:
        cells = [inline(cell) for cell in row + [""] * (columns - len(row))]
        lines.append(" & ".join(cells) + r" \\ \hline")
    lines.append(r"\end{tabularx}")
    return "\n".join(lines)


def strip_front_matter(text: str) -> str:
    """Toglie il blocco iniziale --- ... --- dei moduli (name/description)."""
    return FRONT_MATTER.sub("", text, count=1)


def strip_comments(text: str) -> str:
    """Toglie i commenti HTML <!-- ... -->."""
    return HTML_COMMENT.sub("", text)


def heading(line: str) -> str:
    """Riga di titolo Markdown: # sparisce, ## sezione, ### sottosezione, #### e oltre asteriscata."""
    level = len(line) - len(line.lstrip("#"))
    title = inline(line.lstrip("#").strip())
    if level == 1:
        return ""
    if level == 2:
        return f"\\section{{{title}}}"
    if level == 3:
        return f"\\subsection{{{title}}}"
    return f"\\subsubsection*{{{title}}}"


def quote_latex(lines: list[str]) -> str:
    """Citazione > in ambiente quote, con un paragrafo per ogni gruppo di righe."""
    paragraphs, current = [], []
    for line in lines:
        text = line[1:].strip() if line.startswith(">") else line.strip()
        if text:
            current.append(text)
        elif current:
            paragraphs.append(" ".join(current))
            current = []
    if current:
        paragraphs.append(" ".join(current))
    return "\\begin{quote}\n" + "\n\n".join(inline(p) for p in paragraphs) + "\n\\end{quote}"


def table_rows(lines: list[str], start: int) -> tuple[list[list[str]], int]:
    """Righe della tabella che comincia a start (la riga dei --- si salta) e indice dopo la tabella."""
    rows = [split_row(lines[start])]
    index = start + 1
    while index < len(lines) and lines[index].strip().startswith("|"):
        if not TABLE_SEPARATOR.match(lines[index]):
            rows.append(split_row(lines[index]))
        index += 1
    return rows, index


def markdown_to_latex(text: str) -> str:
    """Converte il corpo di un file Markdown in LaTeX (senza il titolo del capitolo)."""
    lines = strip_comments(strip_front_matter(text)).split("\n")
    out, paragraph, lists, last_item = [], [], [], None
    index = 0

    def close_lists() -> None:
        nonlocal lists, last_item
        while lists:
            out.append(f"\\end{{{lists.pop()}}}")
        last_item = None

    def flush() -> None:
        nonlocal paragraph
        if paragraph:
            out.append(inline(" ".join(paragraph).strip()))
            out.append("")
            paragraph = []

    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if stripped.startswith("```"):
            flush()
            close_lists()
            index += 1
            code = []
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code.append(lines[index])
                index += 1
            index += 1
            out.extend(["\\begin{CodeBlock}", *code, "\\end{CodeBlock}", ""])
            continue
        if not stripped:
            flush()
            last_item = None
            index += 1
            continue
        if stripped in {"---", "***", "___"}:
            flush()
            close_lists()
            out.extend(["\\par\\medskip\\noindent\\rule{\\textwidth}{0.4pt}\\par\\medskip", ""])
            index += 1
            continue
        if stripped.startswith("|") and index + 1 < len(lines) and TABLE_SEPARATOR.match(lines[index + 1]):
            flush()
            close_lists()
            rows, index = table_rows(lines, index)
            out.extend([table_latex(rows), ""])
            continue
        if stripped.startswith("#"):
            flush()
            close_lists()
            built = heading(line)
            if built:
                out.extend([built, ""])
            index += 1
            continue
        if stripped.startswith(">"):
            flush()
            close_lists()
            quoted = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                quoted.append(lines[index].strip())
                index += 1
            out.extend([quote_latex(quoted), ""])
            continue
        item = LIST_ITEM.match(line)
        if item:
            flush()
            indent = len(item.group(1).expandtabs(4))
            level = indent // 2
            kind = "enumerate" if item.group(2)[0].isdigit() else "itemize"
            while len(lists) > level + 1:
                out.append(f"\\end{{{lists.pop()}}}")
            if len(lists) == level + 1 and lists[level] != kind:
                out.append(f"\\end{{{lists.pop()}}}")
                out.append(f"\\begin{{{kind}}}")
                lists.append(kind)
            while len(lists) <= level:
                out.append(f"\\begin{{{kind}}}")
                lists.append(kind)
            out.append("\\item " + inline(item.group(3)))
            last_item = len(out) - 1
            index += 1
            continue
        if lists and line[:1].isspace() and last_item is not None:
            out[last_item] += " " + inline(stripped)
            index += 1
            continue
        flush()
        close_lists()
        paragraph.append(stripped)
        index += 1
    flush()
    close_lists()
    return "\n".join(out)


def chapter_latex(index: dict, root: Path) -> list[str]:
    """Parti, capitoli e appendici nell'ordine dell'indice, con i file convertiti."""
    parts = ["\\begin{document}", "\\frontmatter",
             f"\\title{{{inline(index.get('titolo') or '')}}}",
             f"\\author{{{inline(index.get('autore') or '')}}}",
             "\\date{}", "\\maketitle", "\\tableofcontents", "\\mainmatter", ""]
    for part in index.get("parti") or []:
        parts.extend([f"\\part{{{inline(part.get('titolo') or '')}}}", ""])
        for chapter in part.get("capitoli") or []:
            parts.extend([f"\\chapter{{{inline(chapter.get('titolo') or '')}}}", ""])
            for rel in chapter.get("file") or []:
                parts.extend([markdown_to_latex(read_source(root, rel)), ""])
    parts.extend(["\\appendix", ""])
    for appendix in index.get("appendici") or []:
        parts.extend([f"\\chapter{{{inline(appendix.get('titolo') or '')}}}", ""])
        for rel in appendix.get("file") or []:
            parts.extend([markdown_to_latex(read_source(root, rel)), ""])
        if appendix.get("testo"):
            parts.extend([inline(appendix["testo"]), ""])
    parts.append("\\end{document}")
    return parts


def document(index: dict, root: Path) -> str:
    """Testo completo del .tex: prefambolo, frontespizio e contenuto dell'indice."""
    return preamble() + "\n".join(chapter_latex(index, root)) + "\n"


def write_tex(index: dict, root: Path) -> Path:
    """Scrive il .tex nella cartella di uscita della radice data e ne ritorna il percorso."""
    out_dir = output_dir(root)
    out_dir.mkdir(parents=True, exist_ok=True)
    tex = out_dir / f"{OUT_NAME}.tex"
    tex.write_text(document(index, root), encoding="utf-8", newline="\n")
    return tex


def compile_pdf(tex: Path) -> int:
    """Lancia xelatex due volte (indice e riferimenti); 0 se il PDF nasce, 1 altrimenti."""
    for suffix in (".aux", ".toc", ".out", ".log"):
        tex.with_suffix(suffix).unlink(missing_ok=True)
    for run in (1, 2):
        print(testi.messaggio("script.gen_manuale.xelatex_pass", ROOT, run=run))
        result = subprocess.run(
            ["xelatex", "-interaction=nonstopmode", "-halt-on-error", "-disable-installer", tex.name],
            cwd=tex.parent, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if result.returncode != 0:
            print(result.stdout[-4000:], file=sys.stderr)
            return 1
    log = tex.with_suffix(".log")
    pages = PAGES.search(log.read_text(encoding="utf-8", errors="replace")) if log.is_file() else None
    print(testi.messaggio("script.gen_manuale.pdf_path", ROOT, path=tex.with_suffix(".pdf"))
          + (testi.messaggio("script.gen_manuale.pdf_pages", ROOT, pages=pages.group(1)) if pages else ""))
    return 0


def build(root: Path = ROOT) -> int:
    """Genera .tex e PDF dalla radice data; 2 se l'indice o un file elencato manca, senza scrivere."""
    if not index_path(root).is_file():
        print(testi.messaggio("script.gen_manuale.index_missing", root, path=index_path(root)),
              file=sys.stderr)
        return 2
    index = load_index(root)
    missing = missing_files(index, root)
    if missing:
        for rel in missing:
            print(testi.messaggio("script.gen_manuale.index_file_missing", root, path=root / rel),
                  file=sys.stderr)
        return 2
    tex = write_tex(index, root)
    print(testi.messaggio("script.gen_manuale.written", root, path=tex))
    if shutil.which("xelatex") is None:
        print(testi.messaggio("script.gen_manuale.xelatex_missing", root))
        return 0
    return compile_pdf(tex)


def main(argv: list[str]) -> int:
    """Genera il manuale del Metodo (nessun argomento) e ritorna il codice di uscita."""
    sys.stdout.reconfigure(encoding="utf-8")
    if argv:
        print(testi.messaggio("script.gen_manuale.usage", ROOT), file=sys.stderr)
        return 2
    return build(ROOT)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
