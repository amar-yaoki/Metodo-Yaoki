"""N.24 — prova a secco con i file del progetto.

Un hook che chiama un suo script (come un progetto con `backend/scripts/quality_ratchet.py`) deve essere provato davvero: la
prova a secco copia nella cartella temporanea i file del progetto che l'hook nomina. Un file che non si può copiare
(non esiste, è un segreto) dà «–» con il motivo, mai il ✗ falso «l'hook blocca anche un commit giusto». Il ciclo
`for guard in guardia_prove guardia_stati guardia_cartella; do … ".metodo/$guard.py"` conta come chiamata delle guardie.

Progetti finti in tmp_path: il progetto vero non si tocca mai.
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
import myaoki  # noqa: E402

LIST_PATH = "docs/internal/ACCETTAZIONE-PROVA-R01-20_10_2026.md"
LIST_HEAD = "# ACCETTAZIONE PROVA R01\n\n## Fase A\n\n| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|---|\n"
HOOK_HEAD = ('#!/bin/bash\n# hook del progetto (prova N.24)\n'
             'PY="$(command -v py || command -v python3 || command -v python)"\nPY="${PY:-py}"\n')
# un hook che chiama un suo script e poi la guardia delle copie di .metodo/: la guardia blocca, lo script no
HOOK_SCRIPT = HOOK_HEAD + ('"$PY" @SCRIPT@ || { echo "[BLOCCO] @SCRIPT@ non passa" >&2; exit 1; }\n'
                           '"$PY" .metodo/guardia_stati.py\ncode=$?\n[ $code -eq 0 ] && exit 0\nexit 1\n')
# la forma di un progetto: le guardie chiamate in un ciclo, senza scriverne il nome per esteso
LOOP_HOOK = (HOOK_HEAD + 'for guard in guardia_prove guardia_stati guardia_cartella; do\n'
             '    "$PY" ".metodo/$guard.py" || exit 1\n'
             'done\n'
             'grep -l -f .metodo/secret-patterns.txt AGENTS.md >/dev/null 2>&1\n'
             '"$PY" .metodo/non_peggiorare.py "$(git rev-parse --show-toplevel)"\n'
             '"$PY" .metodo/pezzi_comuni.py --commit || exit 1\n'  # K.3: the shared-pieces check is a guard too
             'exit 0\n')

_TEMPLATE: dict = {}


def write(f: Path, text: str) -> None:
    """Write a file with unix line ends, creating its folder."""
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")


def git(repo: Path, *a: str) -> subprocess.CompletedProcess:
    """Run git in repo."""
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def row(stato: str, prove: str = "criterio") -> str:
    """The only row of the list of the fake project."""
    return f"| X.1 | Uno | c | processo | {stato} | 20/10 | {prove} | n |\n"


def build_base() -> Path:
    """The folder of a fake project built once: a list, the copies written by `--allinea --conferma`, hooks on deploy/hooks."""
    base = Path(tempfile.mkdtemp(prefix="prova-secco-n24-")) / "PJ-prova" / "app"
    base.mkdir(parents=True)
    git(base, "init", "-q", "-b", "main")
    git(base, "config", "user.email", "t@t")
    git(base, "config", "user.name", "t")
    write(base / LIST_PATH, LIST_HEAD + row("da fare"))
    write(base / "README.md", "Prova\n")
    assert myaoki.main([str(base), "--allinea", "--conferma"]) == 0
    write(base / ".metodo" / "impostazioni.json", '{"lingua": "it"}\n')  # N.49: the messages follow the settings
    git(base, "config", "core.hooksPath", "deploy/hooks")
    return base


def project(tmp_path: Path, hook: str, extra: dict[str, str] | None = None) -> Path:
    """A fresh copy of the base project with this own pre-commit hook (and these extra files)."""
    if "dir" not in _TEMPLATE:
        _TEMPLATE["dir"] = build_base()
    repo = tmp_path / "PJ-prova" / "app"
    shutil.copytree(_TEMPLATE["dir"], repo)
    write(repo / "deploy" / "hooks" / "pre-commit", hook)
    for rel, text in (extra or {}).items():
        write(repo / rel, text)
    return repo


def teardown_module(module) -> None:
    """Remove the project built once."""
    if "dir" in _TEMPLATE:
        shutil.rmtree(_TEMPLATE["dir"], ignore_errors=True)


def test_dry_run_copies_the_project_files_the_hook_names(tmp_path):
    """L'hook chiama `scripts/controllo.py` del progetto: la prova a secco lo copia e il commit giusto passa."""
    repo = project(tmp_path, HOOK_SCRIPT.replace("@SCRIPT@", "scripts/controllo.py"), {"scripts/controllo.py": "raise SystemExit(0)\n"})
    assert myaoki.check_hook(repo, "pre-commit", "guardia_stati") is None


def test_loop_form_counts_as_calling_the_guards(tmp_path):
    """Il ciclo `for guard in …` di un progetto: le guardie ci sono già, myaoki non chiede di aggiungerle."""
    repo = project(tmp_path, LOOP_HOOK)
    assert myaoki.hook_todo(repo) == []


def test_hook_that_does_not_call_the_guard_is_still_a_cross(tmp_path):
    """Un hook che davvero non chiama la guardia resta ✗: la prova a secco non diventa più permissiva."""
    repo = project(tmp_path, "#!/bin/bash\nexit 0\n")
    problem = myaoki.check_hook(repo, "pre-commit", "guardia_stati")
    assert problem and not problem.startswith(myaoki.NA_PREFIX) and "non viene bloccato" in problem
    esito, _ = myaoki.rule_result({"id": "nucleo:1.1", "riscontro": "macchina"}, repo, {}, {}, {("pre-commit", "guardia_stati"): problem})
    assert esito == "no"


def test_missing_named_file_is_not_applicable_with_the_reason(tmp_path):
    """Un file che l'hook chiama e che nel progetto non esiste: «–» con il motivo, non il ✗ falso."""
    repo = project(tmp_path, HOOK_SCRIPT.replace("@SCRIPT@", "scripts/mancante.py"), {"scripts/altro.py": "raise SystemExit(0)\n"})
    problem = myaoki.check_hook(repo, "pre-commit", "guardia_stati")
    assert problem and problem.startswith(myaoki.NA_PREFIX) and "scripts/mancante.py" in problem
    esito, motivo = myaoki.rule_result({"id": "nucleo:1.1", "riscontro": "macchina"}, repo, {}, {},
                                       {("pre-commit", "guardia_stati"): problem})
    assert esito == "na" and "scripts/mancante.py" in motivo


def test_secret_named_by_the_hook_is_not_copied_and_is_not_applicable(tmp_path):
    """Un file che l'hook nomina ma è un segreto (config/.env): non si copia, «–» con il motivo."""
    repo = project(tmp_path, HOOK_SCRIPT.replace("@SCRIPT@", "config/.env"), {"config/.env": "CHIAVE=prova\n"})
    problem = myaoki.check_hook(repo, "pre-commit", "guardia_stati")
    assert problem and problem.startswith(myaoki.NA_PREFIX) and "config/.env" in problem and "segreto" in problem
