"""N.17 passo 1 (lista METODO): Metodo portabile, solo codice.

(a) la cartella di Claude dell'utente si ricava in un punto solo (`percorsi.py`): nessun altro
    file di `_infra/metodo` chiama `Path.home()`, `expanduser`, nomina `USERPROFILE` o `HOME`
    (anche dentro una stringa) o passa a `Path`/`expanduser` un percorso che comincia con `~`. La stringa `.claude` da
    sola non basta: nei repository quella cartella è legittima (`.claude/skills`,
    `.claude/settings.json`, `.claude/worktrees`), quindi il controllo guarda solo i modi di
    costruire la home dell'utente, non il nome della cartella;
(b) `METODO_CLAUDE_HOME` sposta tutte le cartelle dell'utente dentro una cartella temporanea;
(c) `.githooks/pre-commit` e `.githooks/commit-msg` non scelgono più l'interprete a mano:
    chiamano `lancia.sh`;
(d) `lancia.sh` restituisce l'uscita dello script lanciato (e ne lascia passare l'output).
"""
import ast
import re
import shutil
import subprocess
import sys
from pathlib import Path

METODO = Path(__file__).resolve().parents[1]
ROOT = METODO.parents[1]
HOOKS = ROOT / ".githooks"
sys.path.insert(0, str(METODO))

USER_HOME_NAMES = {"USERPROFILE", "HOME"}
# Ways to name the user's home in a string: the Windows variable, `HOME` on Mac/Linux,
# a `~`-relative path.
USER_HOME_TEXT = "USERPROFILE"
USER_HOME_EXACT = "HOME"
USER_HOME_PREFIXES = ("~/", "~\\")
PATH_BUILDERS = {"Path", "PurePath"}


def label(path: Path) -> str:
    """The path as shown in a failure: relative to the repository, or the bare name outside it."""
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.name


def is_home_call(node: ast.Call) -> bool:
    """`Path("~")` / `Path("~/x")` without `expanduser`: the bare `~` counts only here."""
    name = node.func.id if isinstance(node.func, ast.Name) else None
    if name not in PATH_BUILDERS:
        return False
    return any(isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.startswith("~")
               for a in node.args)


def is_home_expand(node: ast.Call) -> bool:
    """`expanduser` that builds a home: `expanduser("~")`, `expanduser("~/.claude")`.

    `Path(target).expanduser()` on a path given by the user (e.g. `--settings`) is not the
    Claude home and stays allowed.
    """
    return any(isinstance(a, ast.Constant) and isinstance(a.value, str) and a.value.startswith("~")
               for a in node.args)


def docstring_nodes(tree: ast.AST) -> set[int]:
    """ids of the Constant nodes that are docstrings (prose, not code)."""
    out = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and body:
            first = body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                    and isinstance(first.value.value, str):
                out.add(id(first.value))
    return out


def user_home_uses(path: Path) -> list[str]:
    """Lines where this file builds the user's home folder, not the repository `.claude`.

    A string alone is not a path (`.claude` in a repository is legitimate), but a string that
    names `USERPROFILE` or `HOME` or starts with `~` is: it hides the home inside `Path(...)`,
    `os.environ` or `os.getenv`, where no `ast.Name` reaches it.
    """
    tree = ast.parse(path.read_text(encoding="utf-8"))
    prose = docstring_nodes(tree)
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "home" and isinstance(node.func.value, ast.Name) \
                and node.func.value.id == "Path":
            out.append(f"{label(path)}:{node.lineno}: {ast.unparse(node)}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
                and node.func.attr == "expanduser" and is_home_expand(node):
            out.append(f"{label(path)}:{node.lineno}: {ast.unparse(node)}")
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                and node.func.id == "expanduser" and is_home_expand(node):
            out.append(f"{label(path)}:{node.lineno}: {ast.unparse(node)}")
        elif isinstance(node, ast.Call) and is_home_call(node):
            out.append(f"{label(path)}:{node.lineno}: {ast.unparse(node)}")
        elif isinstance(node, ast.Name) and node.id in USER_HOME_NAMES:
            out.append(f"{label(path)}:{node.lineno}: {node.id}")
        elif isinstance(node, ast.Attribute) and node.attr in USER_HOME_NAMES:
            out.append(f"{label(path)}:{node.lineno}: {ast.unparse(node)}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) \
                and id(node) not in prose \
                and (USER_HOME_TEXT in node.value.upper()
                     or node.value.upper() == USER_HOME_EXACT
                     or node.value.startswith(USER_HOME_PREFIXES)):
            out.append(f"{label(path)}:{node.lineno}: {node.value!r}")
    return out


def shell() -> str:
    """`sh`, anche su Windows: Git for Windows lo tiene accanto a git, non sempre nel PATH."""
    found = shutil.which("sh")
    if found:
        return found
    git = shutil.which("git")
    if git:
        candidate = Path(git).resolve().parents[1] / "bin" / "sh.exe"
        if candidate.exists():
            return str(candidate)
    return "sh"


def test_a_user_claude_folder_only_in_percorsi():
    offenders = {}
    for path in sorted(METODO.rglob("*.py")):
        rel = path.relative_to(METODO).as_posix()
        if rel == "percorsi.py" or rel.startswith("tests/"):
            continue
        uses = user_home_uses(path)
        if uses:
            offenders[rel] = uses
    assert not offenders, offenders
    assert "percorsi.py" not in offenders, "percorsi.py è il solo posto ammesso per la cartella utente"


def test_guard_sees_user_profile_and_tilde(tmp_path):
    """La guardia si prova da sola: i modi che le sfuggivano, e il falso positivo chiuso."""
    profile = tmp_path / "profilo.py"
    profile.write_text(
        'import os\nfrom pathlib import Path\n\nHOME = Path(os.environ["USERPROFILE"]) / ".claude"\n',
        encoding="utf-8")
    home = tmp_path / "home.py"
    home.write_text('import os\nfrom pathlib import Path\n\nHOME = Path(os.environ["HOME"]) / ".claude"\n',
                    encoding="utf-8")
    getenv = tmp_path / "getenv.py"
    getenv.write_text('import os\nfrom pathlib import Path\n\nHOME = Path(os.getenv("HOME")) / ".claude"\n',
                      encoding="utf-8")
    tilde = tmp_path / "tilde.py"
    tilde.write_text('from pathlib import Path\n\nALT = Path("~").expanduser()\n', encoding="utf-8")
    repo = tmp_path / "repo.py"
    repo.write_text('from pathlib import Path\n\nSKILLS = Path(root) / ".claude" / "skills"\n',
                    encoding="utf-8")
    latex = tmp_path / "latex.py"
    latex.write_text('ESCAPES = {"~": r"\\textasciitilde{}"}\n', encoding="utf-8")
    assert user_home_uses(profile), "USERPROFILE dentro una stringa"
    assert user_home_uses(home), "HOME dentro una stringa"
    assert user_home_uses(getenv), "HOME letto con os.getenv"
    assert user_home_uses(tilde), "percorso che comincia con ~"
    assert user_home_uses(repo) == [], "la cartella .claude del repository non è la home"
    assert user_home_uses(latex) == [], "una ~ di LaTeX non è un percorso"


def test_b_env_moves_all_user_folders(tmp_path, monkeypatch):
    import percorsi  # noqa: E402

    assert percorsi.VARIABILE == "METODO_CLAUDE_HOME"
    monkeypatch.setenv("METODO_CLAUDE_HOME", str(tmp_path / "claude"))
    home = percorsi.claude_home()
    assert home == tmp_path / "claude"
    for folder in (percorsi.memoria(), percorsi.comandi(), percorsi.impostazioni()):
        assert folder.is_relative_to(home), folder
    monkeypatch.delenv("METODO_CLAUDE_HOME")
    assert percorsi.claude_home() == Path.home() / ".claude"


def test_c_hooks_use_the_single_launcher():
    for name in ("pre-commit", "commit-msg"):
        text = (HOOKS / name).read_text(encoding="utf-8")
        assert "lancia.sh" in text, name
        assert not re.search(r"^\s*PY=", text, re.MULTILINE), name
        assert '"$PY"' not in text, name


def test_d_launcher_returns_the_script_exit_code(tmp_path):
    script = tmp_path / "prova.py"
    script.write_text("import sys\nprint('ciao')\nsys.exit(7)\n", encoding="utf-8")
    res = subprocess.run([shell(), str(METODO / "lancia.sh"), str(script)],
                         capture_output=True, text=True, encoding="utf-8")
    assert res.returncode == 7, res.stdout + res.stderr
    assert res.stdout.strip() == "ciao"
