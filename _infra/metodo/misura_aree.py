"""Misura delle aree fissa (Metodo Yaoki R04, punto A.8).

Misura un progetto con gli stessi comandi ogni volta e stampa una tabella `Misura | Valore | Comando/metodo`.
Le prime due misure sono in Python puro; ruff e radon solo se ci sono: se mancano la riga dice
«non misurato (strumento mancante)», mai 0. Due lanci sullo stesso codice danno la stessa uscita.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/misura_aree.py <percorso-progetto>
Codice di uscita: 0 se ha misurato, 2 se il percorso non esiste.
A.13: contano solo i file seguiti da git, mai quelli segnati `linguist-generated` in .gitattributes; per ogni linguaggio
trovato c'è una riga con la misura del suo strumento, o il nome dello strumento che manca.
G.43: la riga «copie» conta le finestre copiate (non_copiare.py, KN.7) con `.metodo/copie.json`.
G.39: i file dei token in `<progetto>/.metodo/soglie.json` → `colori_fissi.escludi` non contano tra i colori fissi.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

import avanzamento  # N.28: le righe di avanzamento, solo su stderr

EXCLUDED = {"node_modules", "vendor", "dist", ".git", "__pycache__"}
COLOR_EXT = {".vue", ".css", ".scss", ".js", ".ts"}
JS_EXT = {".vue", ".js", ".ts"}
RE_EXC = re.compile(r"^\s*except\s+Exception\b", re.M)
RE_BARE = re.compile(r"^\s*except\s*:", re.M)
RE_CATCH = re.compile(r"catch\s*(\([^)]*\))?\s*\{\s*\}")
RE_COLOR = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
# A.13: language -> extensions and tool (the command; None = no tool chosen yet, and the row says so). C headers count as C.
LIZARD = ["lizard", "-w", "-C", "10", "-l"]
LANGUAGES = {
    "Python": ({".py"}, ["radon", "cc", "-s", "-n", "C"]), "PHP": ({".php"}, [*LIZARD, "php"]),
    "JavaScript": ({".js", ".mjs", ".cjs", ".jsx"}, [*LIZARD, "javascript"]), "TypeScript": ({".ts", ".tsx"}, [*LIZARD, "typescript"]),
    "Vue": ({".vue"}, [*LIZARD, "vue"]), "C": ({".c", ".h"}, [*LIZARD, "cpp"]),
    "C++": ({".cpp", ".cc", ".cxx", ".hpp", ".hh"}, [*LIZARD, "cpp"]), "C#": ({".cs"}, [*LIZARD, "csharp"]),
    "Ruby": ({".rb"}, [*LIZARD, "ruby"]), "Java": ({".java"}, [*LIZARD, "java"]), "Kotlin": ({".kt", ".kts"}, [*LIZARD, "kotlin"]),
    "Go": ({".go"}, [*LIZARD, "go"]), "Rust": ({".rs"}, [*LIZARD, "rust"]), "Swift": ({".swift"}, [*LIZARD, "swift"]),
    "Scala": ({".scala"}, [*LIZARD, "scala"]), "Lua": ({".lua"}, [*LIZARD, "lua"]), "Perl": ({".pl", ".pm"}, [*LIZARD, "perl"]),
    "Shell": ({".sh", ".bash"}, ["shellcheck", "-f", "gcc"]),
    "Erlang": ({".erl"}, [*LIZARD, "erlang"]), "Dart": ({".dart"}, [*LIZARD, "dart"]), "R": ({".r", ".R"}, [*LIZARD, "r"]),
    "Zig": ({".zig"}, [*LIZARD, "zig"]), "Svelte": ({".svelte"}, [*LIZARD, "svelte"]),
    "Elixir": ({".ex", ".exs"}, None), "Haskell": ({".hs"}, None), "Julia": ({".jl"}, None), "SQL": ({".sql"}, None),
    "PowerShell": ({".ps1", ".psm1"}, None),
}
PACKAGES = {"shellcheck": "shellcheck-py"}  # G.56: the pip package, when it is not called like the program
CHUNK = 200  # files per call: the command line of Windows is short
ALONE = (ImportError, OSError, AttributeError, KeyError, ValueError)  # R.5: no dictionary next to the copy, or an older one
# The names of the measures are also the keys of .metodo/soglie.json: they never change with the language, only what is printed does.
LABELS = {"except nudo": "script.misura_aree.bare_except", "catch vuoti": "script.misura_aree.empty_catch",
          "colori fissi": "script.misura_aree.fixed_colours", "import inutilizzati": "script.misura_aree.unused_imports",
          "complessità C+": "script.misura_aree.complexity", "copie": "script.misura_aree.copies"}


def _msg(key: str, **fields) -> str:
    """R.5: a line of the single dictionary; a copy alone (no testi.py next to it) says the key with its data."""
    try:
        import testi
        return testi.messaggio(key, **fields)
    except ALONE:
        return f"{key}: {fields}"


def label(name: str) -> str:
    """The name of a measure in the language of the reader (a name that is the same in every language stays as it is)."""
    if name.startswith("language "):
        return _msg("script.misura_aree.language", name=name.split(" ", 1)[1])
    return _msg(LABELS[name]) if name in LABELS else name


def missing() -> str:
    """The value of a measure whose tool is not installed: words, never a number."""
    return _msg("script.misura_aree.no_tool")


def files(root: Path, exts: set[str], skip: tuple[str, ...] = ()) -> list[Path]:
    """Files under root with one of the extensions, skipping EXCLUDED folders and the `skip` paths, in sorted order."""
    known = tracked(root)
    out = [p for p in (root.rglob("*") if known is None else known) if p.suffix in exts
           and not EXCLUDED & set(p.relative_to(root).parts) and p.relative_to(root).as_posix() not in skip and p.is_file()]
    return sorted(out)


def tracked(root: Path) -> list[Path] | None:
    """A.13: the files git follows in root and in the repositories inside it, without the generated ones; None outside git."""
    if not shutil.which("git"):
        return None
    found: set[Path] = set()
    seen = False
    for top in [root, *(g.parent for depth in ("*/.git", "*/*/.git") for g in root.glob(depth))]:
        r = subprocess.run(["git", "-C", str(top), "ls-files", "-z", "--", ".", ":(exclude,attr:linguist-generated)"], capture_output=True)
        if r.returncode == 0:
            seen = True
            found |= {top / rel for rel in r.stdout.decode("utf-8", "replace").split("\0") if rel}
    return sorted(found) if seen else None


def count(root: Path, exts: set[str], pattern: re.Pattern, skip: tuple[str, ...] = ()) -> int:
    """Total matches of pattern in the files of root with the given extensions, minus the `skip` paths."""
    return sum(len(pattern.findall(p.read_text(encoding="utf-8", errors="replace"))) for p in files(root, exts, skip))


def tokens_files(root: Path) -> tuple[str, ...]:
    """G.39: the tokens files the project declares in .metodo/soglie.json (`colori_fissi.escludi`), or none."""
    path = root / ".metodo" / "soglie.json"
    try:
        escludi = json.loads(path.read_text(encoding="utf-8")).get("colori_fissi", {}).get("escludi", [])
    except (OSError, ValueError, AttributeError):
        return ()
    return tuple(sorted(str(e).replace("\\", "/") for e in escludi)) if isinstance(escludi, list) else ()


def program(name: str) -> str | None:
    """G.56: where a program is: in the PATH, or in the folders where pip puts the programs (often not in the PATH)."""
    found = shutil.which(name)
    if found:
        return found
    folders = [sysconfig.get_path("scripts"), sysconfig.get_path("scripts", sysconfig.get_preferred_scheme("user"))]
    return shutil.which(name, path=os.pathsep.join(folders))


def programs_missing(root: Path) -> dict[str, list[str]]:
    """G.56: {program: languages} for the code found in root that has a program to measure it, but not on this computer."""
    out: dict[str, list[str]] = {}
    for language, (exts, cmd) in LANGUAGES.items():
        needed = [] if cmd is None or not files(root, exts) else [cmd[0], *(["ruff"] if language == "Python" else [])]
        for name in needed:
            if program(name) is None:
                out.setdefault(name, []).append(language)
    return out


def tool(cmd: list[str], root: Path | None) -> str | None:
    """Stdout of a command run on root (None: the command already names its files), or None if the tool is not installed."""
    path = program(cmd[0])
    if path is None:
        return None
    return subprocess.run([path, *cmd[1:]] + ([str(root)] if root else []), capture_output=True, text=True, encoding="utf-8", errors="replace").stdout


def _python_output(cmd: list[str], root: Path) -> str | None:
    """G.56: the output of a program on the Python files git follows (never the libraries), or None if it is not installed."""
    found = list(map(str, files(root, {".py"})))
    if program(cmd[0]) is None:
        return None
    return "\n".join(tool([*cmd, *found[i:i + CHUNK]], None) or "" for i in range(0, len(found), CHUNK))


def ruff_value(root: Path) -> str:
    """Unused imports with ruff F401, without the project config."""
    out = _python_output(["ruff", "check", "--select", "F401", "--isolated", "--output-format", "concise", "--no-cache"], root)
    return missing() if out is None else str(sum(1 for line in out.splitlines() if " F401 " in line))


def radon_value(root: Path) -> str:
    """Functions of complexity C or worse with radon."""
    out = _python_output(["radon", "cc", "-s", "-n", "C"], root)
    return missing() if out is None else str(sum(1 for line in out.splitlines() if re.match(r"\s+[FMC] ", line)))


def language_rows(root: Path) -> list[tuple[str, str, str]]:
    """A.13: one row for every language found: the findings of its tool, or which tool is missing."""
    out = []
    for name, (exts, cmd) in LANGUAGES.items():
        found = files(root, exts)
        if not found:
            continue
        value = _msg("script.misura_aree.unknown_tool", name=name) if cmd is None else _tool_value(cmd, found)
        how = _msg("script.misura_aree.how_language", files=len(found), tool=" ".join(cmd or ["—"]))
        out.append((f"language {name}", value, how))
    return out


def _tool_value(cmd: list[str], found: list[Path]) -> str:
    """How many findings the tool prints for these files, or the name of the tool when it is not installed."""
    total = 0
    for i in range(0, len(found), CHUNK):
        out = tool([*cmd, *map(str, found[i:i + CHUNK])], None)
        if out is None:
            return _msg("script.misura_aree.no_tool_named", tool=cmd[0])
        total += sum(1 for line in out.splitlines() if re.search(r"warning:|error:|note:|^\s+[FMC] ", line))
    return str(total)


def copie_value(root: Path) -> str:
    """G.43: total copied windows of KN.7 (non_copiare.py) with the project's .metodo/copie.json; without it, not measured."""
    try:   # imported here: a copy of misura_aree.py in a project's .metodo/ may come without non_copiare.py
        import non_copiare
    except ImportError:
        return _msg("script.misura_aree.no_script")
    n = non_copiare.totale_finestre(root)
    return _msg("script.misura_aree.no_copies_file") if n is None else str(n)


def rows(root: Path, avanzamento=None, tokens: tuple[str, ...] | None = None, solo: tuple[str, ...] = ()) -> list[tuple[str, str, str]]:
    """The measures as (name, value, command/method), always in the same order; `avanzamento(nome)` says which one runs.

    `tokens`: files left out of the fixed colours (G.39); None reads them from the project's soglie.json.
    `solo`: only these measures run (G.52), the others say they are not measured; empty = all of them.
    """
    tokens = tokens_files(root) if tokens is None else tokens
    def misura(nome: str, valore) -> str:
        """Dice quale misura comincia e poi la calcola (la riga esce prima del lavoro, non dopo)."""
        if solo and nome not in solo:
            return missing()
        if avanzamento is not None:
            avanzamento(_msg("script.misura_aree.measuring", name=label(nome)))
        return valore()

    measured = [
        ("except Exception", misura("except Exception", lambda: str(count(root, {".py"}, RE_EXC))),
         _msg("script.misura_aree.how_except")),
        ("except nudo", misura("except nudo", lambda: str(count(root, {".py"}, RE_BARE))),
         _msg("script.misura_aree.how_bare")),
        ("catch vuoti", misura("catch vuoti", lambda: str(count(root, JS_EXT, RE_CATCH))),
         _msg("script.misura_aree.how_catch")),
        ("colori fissi", misura("colori fissi", lambda: str(count(root, COLOR_EXT, RE_COLOR, tokens))),
         _msg("script.misura_aree.how_colours", excluded=", ".join(sorted(EXCLUDED)))
         + ("; token (G.39): " + ", ".join(tokens) if tokens else "")),
        ("import inutilizzati", misura("import inutilizzati", lambda: ruff_value(root)), "ruff check --select F401 --isolated"),
        ("complessità C+", misura("complessità C+", lambda: radon_value(root)), "radon cc -s -n C"),
        ("copie", misura("copie", lambda: copie_value(root)),
         _msg("script.misura_aree.how_copies")),
    ]
    return measured if solo else measured + language_rows(root)


def commit_of(root: Path) -> str:
    """Date and short commit of the measured project if it is a git repository."""
    if not shutil.which("git"):
        return ""
    r = subprocess.run(["git", "-C", str(root), "log", "-1", "--format=%h %cs"], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def main(argv: list[str]) -> int:
    """Prints the measure table of the project given on the command line; exit 2 if the path does not exist."""
    if len(argv) != 2 or not Path(argv[1]).is_dir():
        print(_msg("script.misura_aree.usage"), file=sys.stderr)
        return 2
    root = Path(argv[1]).resolve()
    av = avanzamento.Avanzamento("misura_aree")
    commit = commit_of(root)
    print(_msg("script.misura_aree.project", name=root.name) + (f" · commit {commit}" if commit else ""))
    print(_msg("script.misura_aree.header"))
    for name, val, how in rows(root, av.fase):
        print(f"| {label(name)} | {val} | {how} |")
    av.fatto()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv))
