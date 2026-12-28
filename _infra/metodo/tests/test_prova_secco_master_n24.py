"""N.24 giro 2 — la copia della prova a secco ha il ramo principale del progetto e un commit di partenza.

Misura del pilota su un progetto (26/10): 6 ✗ falsi «l'hook blocca anche un commit giusto» con
`RuntimeError: nessun ramo principale trovato (origin/master o master)`. Lo script dell'hook di quel progetto
(`backend/scripts/quality_ratchet.py`) cerca `git merge-base master HEAD`; la copia nasceva su `main` e senza commit.
Qui un progetto finto su `master` con un hook che fa la stessa cosa: la prova a secco deve riuscire.

Progetti finti in tmp_path: il progetto vero non si tocca mai.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import test_prova_secco_n24 as n24  # noqa: E402

myaoki = n24.myaoki

# come quality_ratchet.py di un progetto: senza un ramo principale con un commit lo script si ferma
NEEDS_MASTER = ('import subprocess, sys\n'
                'r = subprocess.run(["git", "merge-base", "master", "HEAD"], capture_output=True, text=True)\n'
                'if r.returncode != 0 or not r.stdout.strip():\n'
                '    raise RuntimeError("nessun ramo principale trovato (origin/master o master)")\n')


def master_project(tmp_path: Path) -> Path:
    """The fake project of N.24 moved to a `master` branch with one commit, and a hook that needs `master`."""
    repo = n24.project(tmp_path, n24.HOOK_SCRIPT.replace("@SCRIPT@", "scripts/ratchet.py"), {"scripts/ratchet.py": NEEDS_MASTER})
    n24.git(repo, "checkout", "-q", "-B", "master")
    n24.git(repo, "add", "-A")
    n24.git(repo, "-c", "core.hooksPath=/dev/null", "commit", "-q", "-m", "partenza")
    return repo


def test_dry_run_on_a_master_project_passes(tmp_path):
    """Il commit giusto passa anche se lo script dell'hook cerca il ramo `master`."""
    repo = master_project(tmp_path)
    assert myaoki.check_hook(repo, "pre-commit", "guardia_stati") is None


def test_wrong_commit_is_still_blocked_on_master(tmp_path):
    """La prova a secco non diventa più permissiva: senza la guardia nell'hook resta ✗."""
    repo = master_project(tmp_path)
    n24.write(repo / "deploy" / "hooks" / "pre-commit",
              n24.HOOK_HEAD + '"$PY" scripts/ratchet.py || exit 1\nexit 0\n')
    problem = myaoki.check_hook(repo, "pre-commit", "guardia_stati")
    assert problem and "non viene bloccato" in problem
