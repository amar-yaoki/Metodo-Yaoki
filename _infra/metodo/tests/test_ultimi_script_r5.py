"""R.5 tappa 3b: gli ultimi 6 script (CI, impostazioni, misure, «non peggiorare», dizionario, Piano) parlano dal dizionario.

Le parole cambiano con la lingua, le decisioni no: i nomi delle misure sono anche le chiavi di `.metodo/soglie.json` e
restano gli stessi; `non_peggiorare.py` copiato in un progetto senza dizionario blocca lo stesso (codice 3).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest
from test_copie_da_sole_r5 import DICTIONARY, HERE, put, run, test_every_key_is_in_the_dictionary_with_its_data as check_keys

PIANO = HERE.parent / "piano" / "gen_piano.py"
SCRIPTS = ("ci_metodo.py", "impostazioni.py", "misura_aree.py", "non_peggiorare.py", "testi.py", "../piano/gen_piano.py")
MEASURES = ("misura_aree.py", "non_peggiorare.py", "avanzamento.py")


def project(repo: Path) -> None:
    """A project whose working copy has one bare except more than origin/main, over its ceiling."""
    def git(*args: str) -> None:
        """A git command in the project (raises when it fails)."""
        subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=no", *args],
                       check=True, capture_output=True, stdin=subprocess.DEVNULL)
    repo.mkdir()
    git("init", "-q", "-b", "main")
    (repo / "a.py").write_text("X = 1\n", encoding="utf-8")
    (repo / ".metodo").mkdir()
    (repo / ".metodo" / "soglie.json").write_text('{"except_nudo": {"tetto": 0}}', encoding="utf-8")
    git("add", ".")
    git("commit", "-q", "-m", "base")
    git("update-ref", "refs/remotes/origin/main", "HEAD")
    (repo / "a.py").write_text("try:\n    X = 1\nexcept:\n    pass\n", encoding="utf-8")


def metodo(root: Path, public: bool, *names: str) -> Path:
    """The scripts with the dictionary, in a root that is the workbench (Italian) or the public copy (English)."""
    folder = root / "_infra" / "metodo"
    put(folder, *names, *DICTIONARY)
    if public:
        (root / "AGENTS.it.md").write_text("x\n", encoding="utf-8")
    return folder


def test_non_peggiorare_without_the_dictionary_still_blocks(tmp_path):
    project(tmp_path / "p")
    put(tmp_path / "alone", *MEASURES)
    r = run(tmp_path / "alone" / "non_peggiorare.py", str(tmp_path / "p"), cwd=tmp_path)
    assert r.returncode == 3, r.stderr
    assert "script.non_peggiorare.block" in r.stderr and "script.non_peggiorare.worse" in r.stderr, r.stderr


@pytest.mark.parametrize("public, words", [(False, ("BLOCCO", "supera anche il tetto 0", "| Misura |")),
                                           (True, ("BLOCK", "also over the ceiling 0", "| Measure |"))])
def test_the_ceiling_of_a_measure_is_found_in_every_language(tmp_path, public, words):
    project(tmp_path / "p")
    folder = metodo(tmp_path / "m", public, *MEASURES)
    r = run(folder / "non_peggiorare.py", str(tmp_path / "p"), cwd=tmp_path)
    assert r.returncode == 3, r.stderr
    assert all(w in r.stdout + r.stderr for w in words), r.stdout + r.stderr


@pytest.mark.parametrize("public, words", [(False, ("deve essere sì o no",)), (True, ("must be yes or no", "Settings not valid"))])
def test_wrong_settings_are_explained_in_the_language_of_the_root(tmp_path, public, words):
    folder = metodo(tmp_path, public, "impostazioni.py")
    (tmp_path / ".metodo").mkdir()
    (tmp_path / ".metodo" / "impostazioni.json").write_text('{"metafore": "x"}', encoding="utf-8")
    r = run(folder / "impostazioni.py", str(tmp_path), cwd=tmp_path)
    assert r.returncode == 1 and all(w in r.stdout for w in words) and "metafore" in r.stdout, r.stdout + r.stderr


def test_a_missing_key_is_an_error_even_when_its_own_message_is_missing(tmp_path):
    """The dictionary explains its errors with its own voices: without them it must not call itself forever."""
    put(tmp_path, "testi.py")  # no originali.py: the message cannot ask the language
    (tmp_path / "stile").mkdir()
    (tmp_path / "stile" / "testi.json").write_text('{"plan.a": {"it": "a", "en": "a"}}', encoding="utf-8")
    code = "import testi\ntry:\n    testi.t('plan.zzz')\nexcept KeyError as e:\n    print('OK', e)"
    r = subprocess.run([sys.executable, "-c", code], cwd=tmp_path, capture_output=True, text=True, encoding="utf-8")
    assert r.stdout.startswith("OK") and "plan.zzz" in r.stdout, r.stdout + r.stderr


@pytest.mark.usefixtures("lingua_della_radice")
def test_the_warnings_of_the_piano_follow_the_language_of_the_root(tmp_path):
    folder = metodo(tmp_path, True)
    (tmp_path / "_infra" / "piano").mkdir()
    (tmp_path / "_infra" / "piano" / "gen_piano.py").write_bytes(PIANO.read_bytes())
    assert (folder / "testi.py").is_file()
    text = ("# L\\n\\n## Fase C\\n\\n| ID | Criterio | Tipo | Stato | Data | Prove | Note |\\n|---|---|---|---|---|---|---|\\n"
            "| C.1 | x | test | provato | | criterio · commit:0000000 | |\\n")
    code = (f"import sys, gen_piano as g; from pathlib import Path; sys.stdout.reconfigure(encoding='utf-8'); d = g.parse('{text}'); "
            "g.verify_commits(d, {'app': Path('.'), 'docs': Path('.')}); print('\\n'.join(g.warnings(d)))")
    r = subprocess.run([sys.executable, "-c", code], cwd=tmp_path / "_infra" / "piano", capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert "provato without a test" in r.stdout and "The list has no section Rotta" in r.stdout, r.stdout
    assert not re.search(r"\b(senza|della|manca|lista)\b", r.stdout), r.stdout


@pytest.mark.parametrize("script", SCRIPTS)
def test_every_key_of_the_script_is_in_the_dictionary(script):
    if script != "testi.py":  # it speaks through its own functions, not through _msg
        check_keys(script)
    voices = json.loads((HERE / "stile" / "testi.json").read_text(encoding="utf-8"))
    named = set(re.findall(r'"(script\.[a-z_]+\.[a-z_0-9]+)"', (HERE / script).read_text(encoding="utf-8")))
    assert named and named <= set(voices), named - set(voices)
