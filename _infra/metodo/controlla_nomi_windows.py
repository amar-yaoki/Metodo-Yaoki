"""Nomi riservati di Windows (Metodo Yaoki R04, punto G.14).

Cerca due cose nella cartella data:
(a) i percorsi tracciati da Git con un componente il cui nome, senza estensione, è un nome
    riservato da Windows (CON, PRN, AUX, NUL, COM1-COM9, LPT1-LPT9);
(b) nei file `.py` tracciati, le stringhe letterali che sono un nome riservato o un percorso
    con un componente riservato. Una parola dentro una frase non conta: conta solo se è
    l'intera stringa o un componente separato da `/` o `\\`.
Il confronto ignora le maiuscole e guarda il nome prima del primo punto, come Windows:
`nul.txt`, `con/`, `NUL.log` sono riservati. Lo script non segnala se stesso né il suo test.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_nomi_windows.py <cartella>
Uscita: 0 nessun nome riservato; 3 nomi riservati trovati; 2 errore (cartella o Git).
Per un percorso la riga è 0: il nome riservato è nel percorso stesso.
"""
import ast
import os
import subprocess
import sys
import tokenize
from pathlib import Path

import testi

ROOT = Path(__file__).resolve().parents[2]
REFUSED_CODE = 3
ERROR_CODE = 2
RESERVED = frozenset(
    {"con", "prn", "aux", "nul"}
    | {f"com{i}" for i in range(1, 10)}
    | {f"lpt{i}" for i in range(1, 10)}
)
EXCLUDED = frozenset({"controlla_nomi_windows.py", "test_nomi_windows_g14.py"})


def is_reserved(name: str) -> bool:
    """True if a path component or a string uses a reserved Windows name."""
    base = name.rstrip(" .").split(".", 1)[0].lower()
    return base in RESERVED


def components(value: str) -> list[str]:
    """The parts of a path or of a string, split on `/` and `\\`."""
    return [part for part in value.replace("\\", "/").split("/") if part]


def path_hits(paths: list[str]) -> list[tuple[str, int, str]]:
    """Reserved components in the tracked paths, with line 0 (a path has no line)."""
    hits = []
    for path in paths:
        for part in components(path):
            if is_reserved(part):
                hits.append((path, 0, part))
    return hits


def string_hits(value: str) -> list[str]:
    """The reserved parts of a string literal: the whole string or a path component."""
    return [part for part in components(value) if is_reserved(part)]


def tracked_files(folder: Path) -> list[str]:
    """The paths of `git ls-files` under the folder, relative to it."""
    result = subprocess.run(["git", "-C", str(folder), "ls-files", "-z"], capture_output=True)
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise OSError(message or testi.messaggio("script.controlla_nomi_windows.git_failed", ROOT))
    return [os.fsdecode(name) for name in result.stdout.split(b"\0") if name]


def string_literals(path: Path):
    """Yield (line, value) for the string literals of a Python file."""
    try:
        with tokenize.open(path) as stream:
            for tok in tokenize.generate_tokens(stream.readline):
                if tok.type != tokenize.STRING:
                    continue
                try:
                    value = ast.literal_eval(tok.string)
                except (ValueError, SyntaxError):
                    continue
                if isinstance(value, str):
                    yield tok.start[0], value
    except (OSError, SyntaxError, UnicodeDecodeError, LookupError, tokenize.TokenError):
        return


def scan(folder: Path) -> list[tuple[str, int, str]]:
    """All reserved names in the folder: tracked paths first, then string literals."""
    paths = tracked_files(folder)
    hits = path_hits(paths)
    for rel in paths:
        if Path(rel).name in EXCLUDED or not rel.lower().endswith(".py"):
            continue
        for line, value in string_literals(folder / rel):
            for part in string_hits(value):
                hits.append((rel, line, part))
    return hits


def main(argv: list[str]) -> int:
    """Command line: see the module docstring."""
    sys.stdout.reconfigure(encoding="utf-8")
    if len(argv) != 1:
        print(testi.messaggio("script.controlla_nomi_windows.usage", ROOT), file=sys.stderr)
        return ERROR_CODE
    folder = Path(argv[0])
    if not folder.is_dir():
        print(testi.messaggio("script.controlla_nomi_windows.folder_not_found", ROOT, cartella=folder), file=sys.stderr)
        return ERROR_CODE
    try:
        hits = scan(folder)
    except OSError as exc:
        print(testi.messaggio("script.controlla_nomi_windows.error", ROOT, errore=exc), file=sys.stderr)
        return ERROR_CODE
    for path, line, part in hits:
        chiave = "script.controlla_nomi_windows.where_path" if line == 0 else "script.controlla_nomi_windows.where_string"
        print(testi.messaggio("script.controlla_nomi_windows.hit_line", ROOT, file=path, linea=line,
                              nome=part, dove=testi.messaggio(chiave, ROOT)))
    return REFUSED_CODE if hits else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
