"""G.8 (lista METODO): gli hook e gli script .sh hanno fine riga LF su qualsiasi PC.

Con core.autocrlf=true (Windows) un file senza regola esce con CRLF al checkout:
bash non esegue l'hook e la guardia salta senza dire niente. .gitattributes deve imporre eol=lf.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def eol(path: str) -> str:
    """The eol attribute Git applies to path in the docs repository."""
    out = subprocess.run(["git", "-C", str(ROOT), "check-attr", "eol", "--", path],
                         capture_output=True, text=True, check=True).stdout
    return out.strip().rsplit(": ", 1)[-1]


def test_hooks_are_lf():
    for hook in ("pre-commit", "commit-msg", "pre-push", "secret-patterns.txt"):
        assert eol(f".githooks/{hook}") == "lf", hook


def test_shell_scripts_are_lf_anywhere():
    assert eol("_infra/qualsiasi/script.sh") == "lf"
    assert eol("PJ-prova/docs/deploy.sh") == "lf"
