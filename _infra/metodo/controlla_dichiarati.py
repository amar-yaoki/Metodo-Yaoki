"""What a project declares in `.metodo/dichiarati.json`, checked against its code and its data (Metodo Yaoki, A.11, A.12, A.15).

A.11 `ruoli`: the table «route -> roles» is generated from the code. `elenco` is the command of the project that prints its
routes as JSON (Laravel: `php artisan route:list --json`; others: objects with `method`, `uri`, `middleware`). A new, removed
or changed route is red until the table says so, and every route says whether it carries personal data (`personali`).
`prova` is the test of the project that reads the same table and tries every role.
A.12 `crescita`: the pages that grow with the data, each with `righe` (at least 100,000), `tempo_ms` and `memoria_mb`;
`prova` is the test that names them and reads the limits from here.
A.15 `campi`: page -> `table.field` shown there. `conta` is the command that runs, READ ONLY, the counting query it gets on
stdin and prints the JSON rows `source, field, total, filled`. Only counts travel, never a value. A field always empty is red,
unless `vuoti_ammessi` says why it is right (`table.field` -> reason).
A project without one of the three writes `{"nessuno": "<why>"}`.

Usage (from the root of the Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_dichiarati.py <project> [--ruoli [--scrivi]] [--crescita] [--campi]
Without options: --ruoli and --crescita (they do not leave the PC). --scrivi rewrites the table, keeping `personali`.
Exit: 0 as declared, 3 something is not, 2 wrong usage. What cannot be read is red (A.14).
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import testi  # noqa: E402

CONFIG = Path(".metodo") / "dichiarati.json"
RED_CODE = 3
MIN_ROWS = 100_000
TIMEOUT = 120
PUBLIC, LOGGED = "*", "auth"
RE_ROLE = re.compile(r"(?:^|\\)(?:role|RoleMiddleware):(.+)$")
RE_AUTH = re.compile(r"^auth(?::|$)|\\Authenticate(?::|$)")
RE_FIELD = re.compile(r"([a-z_][a-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)")


class Unreadable(Exception):
    """Something the check had to read did not answer."""


def _msg(key: str, **fields) -> str:
    """A line of the dictionary for this script."""
    return testi.messaggio(key, **fields)


def load(repo: Path) -> dict:
    """The declarations of the project ({} when the file is missing or is not a JSON object)."""
    try:
        data = json.loads((repo / CONFIG).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def section_problem(data: dict, name: str, lingua: str | None = None) -> str | None:
    """None when the section is declared, or excluded with a reason; else the problem, in `lingua` (none = the language of the Metodo)."""
    part = data.get(name)
    if not isinstance(part, dict) or not part or ("nessuno" in part and not str(part["nessuno"] or "").strip()):
        key, fields = "script.controlla_dichiarati.not_declared", {"section": name, "file": CONFIG.as_posix()}
        return testi.t(key, lingua).format(**fields) if lingua else _msg(key, **fields)
    return None


def excluded(data: dict, name: str) -> bool:
    """True when the project says, with a reason, that the section does not concern it."""
    return "nessuno" in data[name]


def ask(repo: Path, command: list[str], text: str = "") -> list[dict]:
    """The JSON rows printed by a command of the project; no answer, or an empty one, is Unreadable."""
    shown = " ".join(command or [])[:80]
    try:
        r = subprocess.run([shutil.which(command[0]) or command[0], *command[1:]], cwd=repo, input=text, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=TIMEOUT)
        rows = json.loads(r.stdout) if r.returncode == 0 else None
    except (OSError, ValueError, TypeError, IndexError, subprocess.TimeoutExpired):
        rows = None
    if not isinstance(rows, list) or not rows or not all(isinstance(row, dict) for row in rows):
        raise Unreadable(_msg("script.controlla_dichiarati.no_answer", command=shown))
    return rows


def roles_of(middleware: list[str]) -> list[str]:
    """Who passes: the roles common to every role middleware, `auth` for anyone logged in, `*` for everybody."""
    allowed: set[str] | None = None
    for item in middleware:
        if m := RE_ROLE.search(item):
            names = set(m[1].split(",")[0].split("|"))
            allowed = names if allowed is None else allowed & names
    if allowed is not None:
        return sorted(allowed)
    return [LOGGED] if any(RE_AUTH.search(item) for item in middleware) else [PUBLIC]


def routes(repo: Path, command: list[str]) -> dict[str, list[str]]:
    """«METHOD uri» -> roles, from the code of the project."""
    found = {}
    for row in ask(repo, command):
        for method in str(row.get("method", "")).split("|"):
            if method != "HEAD":
                found[f"{method} {row.get('domain') or ''}{row.get('uri', '')}"] = roles_of(row.get("middleware") or [])
    return dict(sorted(found.items()))


def proof_problems(repo: Path, part: dict, names: list[str]) -> list[str]:
    """The test of the project must exist, read the declarations and name what it covers."""
    proof = str(part.get("prova") or "")
    if not proof or not (repo / proof).is_file():
        return [_msg("script.controlla_dichiarati.no_proof", file=proof or "—")]
    text = (repo / proof).read_text(encoding="utf-8", errors="replace")
    if CONFIG.name not in text:
        return [_msg("script.controlla_dichiarati.proof_not_reading", file=proof, declared=CONFIG.name)]
    return [_msg("script.controlla_dichiarati.proof_not_naming", file=proof, name=name) for name in names if name not in text]


def check_roles(repo: Path, data: dict, write: bool = False) -> list[str]:
    """A.11: the declared table against the routes of the code."""
    part = data["ruoli"]
    now, table = routes(repo, part.get("elenco") or []), part.get("rotte") or {}
    if write:
        table = {name: {"ruoli": roles, "personali": table.get(name, {}).get("personali")} for name, roles in now.items()}
        part["rotte"] = table
        (repo / CONFIG).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    bad = [_msg("script.controlla_dichiarati.route_new", route=name, roles=", ".join(now[name])) for name in now if name not in table]
    bad += [_msg("script.controlla_dichiarati.route_gone", route=name) for name in table if name not in now]
    for name in (n for n in now if n in table):
        if table[name].get("ruoli") != now[name]:
            bad.append(_msg("script.controlla_dichiarati.route_changed", route=name, declared=", ".join(table[name].get("ruoli") or []), roles=", ".join(now[name])))
        if not isinstance(table[name].get("personali"), bool):
            bad.append(_msg("script.controlla_dichiarati.route_personal", route=name))
    return bad + proof_problems(repo, part, [])


def check_growth(repo: Path, data: dict) -> list[str]:
    """A.12: every page that grows has enough rows, two limits and its test."""
    part = data["crescita"]
    pages = part.get("pagine") or {}
    bad = [] if pages else [_msg("script.controlla_dichiarati.not_declared", section="crescita.pagine", file=CONFIG.as_posix())]
    for name, limits in pages.items():
        if (limits.get("righe") or 0) < MIN_ROWS:
            bad.append(_msg("script.controlla_dichiarati.few_rows", page=name, rows=limits.get("righe"), least=MIN_ROWS))
        bad += [_msg("script.controlla_dichiarati.no_limit", page=name, limit=key) for key in ("tempo_ms", "memoria_mb") if not (limits.get(key) or 0) > 0]
    return bad + proof_problems(repo, part, list(pages))


def counting_query(fields: list[str]) -> str:
    """One SELECT that counts the rows and the full values of every field: no value is read out."""
    parts = []
    for field in fields:
        m = RE_FIELD.fullmatch(field)
        if not m:
            raise Unreadable(_msg("script.controlla_dichiarati.bad_field", field=field))
        column = m[2] if m[2].islower() else f'"{m[2]}"'  # a name with capitals exists only between quotes
        parts.append(f"SELECT '{m[1]}' AS source, '{m[2]}' AS field, COUNT(*) AS total, COUNT({column}) AS filled FROM {m[1]}")
    return " UNION ALL ".join(parts)


def check_fields(repo: Path, data: dict) -> list[str]:
    """A.15: every field behind a number is really filled in the data the project points to."""
    part = data["campi"]
    pages = part.get("pagine") or {}
    fields = sorted({field for names in pages.values() for field in names})
    if not fields:
        return [_msg("script.controlla_dichiarati.not_declared", section="campi.pagine", file=CONFIG.as_posix())]
    rows = ask(repo, part.get("conta") or [], counting_query(fields))
    full = {f"{row.get('source')}.{row.get('field')}": int(row.get("filled") or 0) for row in rows}
    reasons = part.get("vuoti_ammessi") or {}
    bad = []
    for field in fields:
        where = ", ".join(page for page, names in pages.items() if field in names)
        if field not in full:
            bad.append(_msg("script.controlla_dichiarati.field_unread", field=field, pages=where))
        elif not full[field] and not str(reasons.get(field) or "").strip():
            bad.append(_msg("script.controlla_dichiarati.field_empty", field=field, pages=where))
    return bad


CHECKS = {"--ruoli": ("ruoli", check_roles), "--crescita": ("crescita", check_growth), "--campi": ("campi", check_fields)}


def main(argv: list[str]) -> int:
    """Print every difference between what is declared and what is there; exit 3 if there is one."""
    sys.stdout.reconfigure(encoding="utf-8")
    options = [a for a in argv if a.startswith("--")]
    folders = [a for a in argv if not a.startswith("--")]
    chosen = [o for o in options if o in CHECKS] or ["--ruoli", "--crescita"]
    if len(folders) != 1 or not Path(folders[0]).is_dir() or set(options) - set(CHECKS) - {"--scrivi"}:
        print(_msg("script.controlla_dichiarati.usage"), file=sys.stderr)
        return 2
    repo = Path(folders[0]).resolve()
    data, red = load(repo), 0
    for option in chosen:
        name, check = CHECKS[option]
        try:
            problem = section_problem(data, name)
            if problem:
                bad = [problem]
            elif excluded(data, name):
                bad = []
            else:
                bad = check(repo, data, True) if option == "--ruoli" and "--scrivi" in options else check(repo, data)
        except Unreadable as exc:
            bad = [str(exc)]
        red += len(bad)
        print(f"{'✗' if bad else '✓'} {name}")
        for line in bad:
            print(f"  · {line}")
    return RED_CODE if red else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
