"""R.5 tappa 3b: le 4 guardie dei commit hanno i messaggi nel dizionario e, senza dizionario, bloccano lo stesso.

Criterio del pilota (22/12): la stessa regola dei 4 script copiati (`test_copie_da_sole_r5.py`). Il rischio vero: negli hook
solo il codice 3 ferma un commit; una guardia che cade perché le manca il dizionario lo lascerebbe passare.
"""
import json
import subprocess
from pathlib import Path

import pytest
from test_copie_da_sole_r5 import DICTIONARY, HERE, put, run, test_every_key_is_in_the_dictionary_with_its_data as check_keys

GUARDS = ("guardia.py", "guardia_cartella.py", "guardia_prove.py", "guardia_stati.py")
LIST = "docs/ACCETTAZIONE-PROVA-R01-12_10_2026.md"
HEAD = "# ACCETTAZIONE PROVA R01\n\n## Fase C\n\n| ID | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|\n"
ROW = "| C.1 | Funziona | processo | provato | 12/10 | criterio · commit:docs@0000000 | |\n"


def staged(repo: Path, **files: str) -> None:
    """A repository on main with one commit, then the given files in stage."""
    def git(*args: str) -> None:
        """A git command in the repository (raises when it fails)."""
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=no", *args],
                       check=True, capture_output=True, stdin=subprocess.DEVNULL)
    git("init", "-q", "-b", "main")
    git("commit", "-q", "--allow-empty", "-m", "base")
    if files.pop("branch", ""):
        git("checkout", "-q", "-b", "ia/x")
    for name, text in files.items():
        f = repo / {"lista": LIST, "claude": "CLAUDE.md"}[name]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
        git("add", f.relative_to(repo).as_posix())


def install(folder: Path, *names: str) -> None:
    """The guards in a folder, with every block already in force."""
    put(folder, *GUARDS, *names)
    (folder / "gen_piano.py").write_bytes((HERE.parent / "piano" / "gen_piano.py").read_bytes())
    (folder / "stati-patterns.txt").write_text(r"\d+ test" + "\n", encoding="utf-8")
    days = {k: "2026-01-01" for k in ("blocco_dal", "cartella_blocco_dal", "suite_blocco_dal")}
    (folder / "guardia.json").write_text(json.dumps(days), encoding="utf-8")


# guard, what is in stage, key of the reason, a datum of the reason, the sentence in Italian and in English
CASES = [
    ("guardia.py", {"lista": HEAD + ROW}, "script.guardia.no_declaration", "", "non dice chi lo fa", "does not say who"),
    ("guardia_cartella.py", {"claude": "x\n", "branch": "si"}, "script.guardia_cartella.wrong_branch", "ia/x", "commit sul ramo", "commit on the branch"),
    ("guardia_prove.py", {"lista": HEAD + ROW}, "script.guardia_prove.false_proof", "0000000", "PROVA FALSA", "FALSE PROOF"),
    ("guardia_stati.py", {"claude": "447 test\n"}, "script.guardia_stati.stale", "447 test", "che invecchiano", "that go stale"),
]


@pytest.mark.parametrize("guard, stage, key, datum, it, en", CASES)
def test_without_the_dictionary_the_guard_still_blocks(tmp_path, guard, stage, key, datum, it, en):
    staged(tmp_path, **stage)
    install(tmp_path / ".metodo")
    (tmp_path / "MSG").write_text("fix\n", encoding="utf-8")
    r = run(tmp_path / ".metodo" / guard, str(tmp_path / "MSG"), cwd=tmp_path)
    assert r.returncode == 3, r.stderr
    assert key in r.stderr and datum in r.stderr, r.stderr


@pytest.mark.parametrize("public", [False, True])
@pytest.mark.parametrize("guard, stage, key, datum, it, en", CASES)
def test_with_the_dictionary_the_guard_speaks_the_language_of_the_root(tmp_path, guard, stage, key, datum, it, en, public):
    staged(tmp_path, **stage)
    folder = tmp_path / "_infra" / "metodo"
    install(folder, *DICTIONARY, "impostazioni.py")
    if public:  # what tells the public copy apart (originali.SEGNO)
        (tmp_path / "AGENTS.it.md").write_text("x\n", encoding="utf-8")
    (tmp_path / "MSG").write_text("fix\n", encoding="utf-8")
    r = run(folder / guard, str(tmp_path / "MSG"), cwd=tmp_path)
    assert r.returncode == 3, r.stderr
    assert (en if public else it) in r.stderr and datum in r.stderr and "script." not in r.stderr, r.stderr
    assert not public or "BLOCCATO" not in r.stderr, r.stderr


@pytest.mark.parametrize("script", GUARDS)
def test_every_key_of_the_guards_is_in_the_dictionary(script):
    check_keys(script)
