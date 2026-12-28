"""Un pezzo comune per ogni tipo (Metodo Yaoki R04, punto K.3): chi rifà a mano un tipo dichiarato non passa.

I tipi li dichiara il progetto in `.metodo/pezzi_comuni.json` (file suo, non generato):
    {"blocco_dal": "AAAA-MM-GG" (facoltativo: prima di quel giorno il controllo avvisa soltanto),
     "tipi": [{"id": ..., "nome": ..., "pezzo": file del pezzo comune, "usi": [nomi che vogliono dire «usa il pezzo»],
               "segnali": [regex Python che riconoscono il tipo fatto a mano], "estensioni": [".vue", ...]}]}
Un file viola un tipo quando ha una delle sue estensioni, un segnale combacia e nessun nome di `usi` compare.
Il file del pezzo comune è libero; le copie del Metodo in `.metodo/` non si guardano.

Uso:
    py pezzi_comuni.py --commit       i file in stage aggiunti o cambiati (hook pre-commit; codice 3 = blocco)
    py pezzi_comuni.py --censimento   tutti i file del repository, in `.metodo/censimento_pezzi.json` (non blocca)
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import controlla_kernel  # noqa: E402

BLOCK_CODE = 3
COPY = Path(".metodo") / "pezzi_comuni.py"
HEADER = ("# GENERATO da _infra/metodo/pezzi_comuni.py con myaoki.py --allinea --conferma — NON MODIFICARE:\n"
          "# si cambia l'originale e si rigenera (Metodo Yaoki, K.3).\n")
DATA = Path(".metodo") / "pezzi_comuni.json"
CENSUS = Path(".metodo") / "censimento_pezzi.json"
LIST_FIELDS = ("usi", "segnali", "estensioni")


def load(repo: Path) -> dict | None:
    """The declared types with their signals compiled, None without the data file; ValueError when the data is wrong."""
    f = repo / DATA
    if not f.is_file():
        return None
    raw = json.loads(f.read_text(encoding="utf-8-sig"))
    try:
        types = []
        for t in raw["tipi"]:
            if any(not isinstance(t[k], list) for k in LIST_FIELDS):
                raise ValueError(_line(repo, "script.pezzi_comuni.not_lists", id=t["id"], fields=", ".join(LIST_FIELDS)))
            types.append({"id": t["id"], "nome": t["nome"], "pezzo": t["pezzo"], "estensioni": tuple(t["estensioni"]),
                          "segnali": [re.compile(s) for s in t["segnali"]], "usi": [_name(u) for u in t["usi"]]})
        since = date.fromisoformat(raw["blocco_dal"]) if raw.get("blocco_dal") else None
    except (KeyError, TypeError, re.error) as exc:
        raise ValueError(f"{type(exc).__name__}: {exc}") from exc
    return {"tipi": types, "blocco_dal": since}


def _name(use: str) -> re.Pattern:
    """A name of `usi` as a whole word: `Dialog` is not found inside `DialogHint`."""
    left = r"(?<!\w)" if re.match(r"\w", use) else ""
    right = r"(?!\w)" if re.search(r"\w$", use) else ""
    return re.compile(left + re.escape(use) + right)


def candidates(path: str, types: list[dict]) -> list[dict]:
    """The types a file can break, judged by its path only."""
    if path.startswith(".metodo/"):
        return []
    return [t for t in types if path != t["pezzo"] and path.endswith(t["estensioni"])]


def broken(text: str, types: list[dict]) -> list[dict]:
    """The types a file text redoes by hand: a signal matches and no name of the common piece appears."""
    return [t for t in types if any(s.search(text) for s in t["segnali"]) and not any(u.search(text) for u in t["usi"])]


def check_commit(repo: Path, today: date | None = None) -> int:
    """--commit: one line for each staged file that redoes a type; 3 when it blocks, else 0."""
    data = load(repo)
    if data is None:
        print(_line(repo, "cli.pieces_no_data", file=DATA.as_posix()))
        return 0
    since = data["blocco_dal"]
    blocks = since is None or (today or date.today()) >= since
    found = sum(_report(repo, path, data["tipi"], blocks) for path in sorted(_staged_paths(repo)))
    return BLOCK_CODE if found and blocks else 0


def _staged_paths(repo: Path) -> set[str]:
    """The files added or changed in the stage; during a merge only those that differ from both parents (U.5)."""
    changed = controlla_kernel.git(repo, "-c", "core.quotepath=false", "diff", "--cached", "--name-only",
                                   "--diff-filter=ACMR") or ""
    return set(changed.splitlines()) & set(controlla_kernel.staged_files(repo))


def _report(repo: Path, path: str, tipi: list[dict], blocks: bool) -> int:
    """Print one line for each type the staged file redoes by hand; return how many."""
    types = candidates(path, tipi)
    if not types or (text := controlla_kernel.staged_text(repo, path)) is None:
        return 0
    redone = broken(text, types)
    for t in redone:
        print(_line(repo, "cli.pieces_block" if blocks else "cli.pieces_warning", file=path, tipo=t["id"],
                    nome=t["nome"], pezzo=t["pezzo"]))
    return len(redone)


def census(repo: Path) -> int:
    """--censimento: write every violation of the whole repository, with date and commit; never blocks."""
    data = load(repo)
    if data is None:
        print(_line(repo, "cli.pieces_no_data", file=DATA.as_posix()))
        return 0
    listed = controlla_kernel.git(repo, "-c", "core.quotepath=false", "ls-files") or ""
    violations = []
    for path in listed.splitlines():
        types = candidates(path, data["tipi"])
        if types and (repo / path).is_file():
            text = (repo / path).read_text(encoding="utf-8", errors="replace")
            violations += [{"file": path, "tipo": t["id"]} for t in broken(text, types)]
    out = {"generato_da": "pezzi_comuni.py", "data": date.today().isoformat(),
           "commit": (controlla_kernel.git(repo, "rev-parse", "HEAD") or "").strip(),
           "violazioni": sorted(violations, key=lambda v: (v["file"], v["tipo"]))}
    (repo / CENSUS).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(_line(repo, "cli.pieces_census_written", file=CENSUS.as_posix(), n=str(len(violations))))
    return 0


ACTIONS = {"--commit": check_commit, "--censimento": census}


def _line(repo: Path, key: str, **fields: str) -> str:
    """A line of the single dictionary in the project's language."""
    return controlla_kernel.message_text(repo, key, **fields)


def main_for(repo: Path, action: str) -> int:
    """Run one action on a repository (the command line and the panel): wrong data is a message and code 1."""
    try:
        return ACTIONS[action](repo)
    except (ValueError, OSError) as exc:  # a broken check (the hook warns), not a block
        print(_line(repo, "cli.pieces_invalid_data", file=DATA.as_posix(), errore=str(exc)))
        return 1


def main(argv: list[str]) -> int:
    """Command line: --commit or --censimento on the repository of the current folder (see the module docstring)."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    top = controlla_kernel.git(Path.cwd(), "rev-parse", "--show-toplevel")
    repo = Path(top.strip()) if top else Path.cwd()
    if len(argv) != 1 or argv[0] not in ACTIONS:
        print(_line(repo, "script.pezzi_comuni.usage"))
        return 1
    return main_for(repo, argv[0])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
