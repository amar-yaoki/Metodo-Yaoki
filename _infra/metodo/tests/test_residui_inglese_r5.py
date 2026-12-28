"""R.5: i residui italiani che `controlla_inglese.py` non vede (primo gruppo): `suite`, `avanzamento`, `vista_corta` e le prove del pilota.

Le parole cambiano con la lingua, gli esiti no: ogni prova del pilota finisce con uscita 0 nel banco (italiano) e nella copia
pubblica (inglese), e la guardia parte davvero (la prova di G.1 non copiava `lancia.sh`: la guardia non partiva mai).
"""
import json
import re
import shutil
import subprocess
import sys

import pytest
from test_copie_da_sole_r5 import DICTIONARY, HERE, put, run

ROOT = HERE.parents[1]
LISTA = ("# L\n\n| ID | Criterio | Stato | Note |\n|---|---|---|---|\n| C.1 | x | verificato | |\n| C.2 | x | verificato | |\n"
         "| C.3 | x | passato al progetto | |\n| C.4 | x | provato | nota |\n| C.5 | x | da fare | " + "parola " * 80 + "|\n")
ITALIANO = re.compile(r"\b(atteso|risultato|giusto|SBAGLIATO|PASSA|BLOCCATO|ESITO|guardia|fatto|nota|nella|punto|punti|mostrat[oi])\b")

# The check of the copies has its own tests: here its outcome is given, so the words are tested without waiting for jscpd.
SENZA_JSCPD = ("import sys, suite; suite.copie = lambda root: {'esito': 'saltato', 'testo': []}; "
               "sys.exit(suite.main(['--test', 't', '--fila']))")


def radice(tmp_path, public: bool):
    """A root with the scripts and the hooks of the Metodo: the workbench (Italian) or the public copy (English)."""
    root = tmp_path / "m"
    shutil.copytree(HERE, root / "_infra" / "metodo", ignore=shutil.ignore_patterns("tests", "log", "__pycache__"))
    shutil.copytree(HERE.parent / "piano", root / "_infra" / "piano", ignore=shutil.ignore_patterns("tests", "__pycache__"))
    shutil.copytree(ROOT / ".githooks", root / ".githooks")
    if public:
        (root / "AGENTS.it.md").write_text("x\n", encoding="utf-8")
    return root


@pytest.mark.parametrize("public", [False, True])
@pytest.mark.parametrize("script", ["prova_guardia.py", "prova_prove.py", "prova_stati.py"])
def test_the_pilot_proofs_are_right_and_speak_the_language_of_the_root(tmp_path, script, public):
    root = radice(tmp_path, public)
    # the time is not under test: real commits, slow when the whole suite runs around them
    r = run(root / "_infra" / "metodo" / script, cwd=root, timeout=180)
    assert r.returncode == 0, r.stdout + r.stderr
    parole = "\n".join(l for l in r.stdout.splitlines() if not l.strip().startswith(("message:", "reason:")))
    assert bool(ITALIANO.search(parole)) is not public, r.stdout
    blocchi = re.findall(r"^ +(?:message|messaggio|reason|motivo): ?(.*)$", r.stdout, re.M)
    assert blocchi and all(b.strip() for b in blocchi), f"un blocco senza il messaggio della guardia non è un blocco suo: {r.stdout}"


@pytest.mark.usefixtures("lingua_della_radice")
@pytest.mark.parametrize("public, done", [(False, "fatto"), (True, "done")])
def test_the_last_line_of_a_long_command(tmp_path, public, done):
    folder = tmp_path / "_infra" / "metodo"
    put(folder, "avanzamento.py", *DICTIONARY)
    if public:
        (tmp_path / "AGENTS.it.md").write_text("x\n", encoding="utf-8")
    assert f"[x] {done} (0 s)" in ultima(folder)


def test_avanzamento_alone_still_works(tmp_path):
    put(tmp_path, "avanzamento.py")
    assert "[x] script.avanzamento.done (0 s)" in ultima(tmp_path)


def ultima(folder) -> str:
    """What `Avanzamento.fatto()` writes on stderr."""
    r = subprocess.run([sys.executable, "-c", "import avanzamento; avanzamento.Avanzamento('x').fatto()"], cwd=folder,
                       capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return r.stderr


@pytest.mark.parametrize("public, words", [
    (False, ("_2 punti verificati non mostrati: C.1, C.2_", "_1 punto passato al progetto non mostrato: C.3_", "| nota nella lista |", "… (nota intera nella lista)")),
    (True, ("_2 verified points not shown: C.1, C.2_", "_1 point handed over to the project not shown: C.3_", "| note in the list |", "… (whole note in the list)"))])
def test_the_short_view(tmp_path, public, words):
    root = radice(tmp_path, public)
    (tmp_path / "L.md").write_text(LISTA, encoding="utf-8")
    r = run(root / "_infra" / "metodo" / "vista_corta.py", str(tmp_path / "L.md"), cwd=root)
    assert r.returncode == 0 and all(w in r.stdout for w in words), r.stdout + r.stderr


@pytest.mark.usefixtures("lingua_della_radice")
@pytest.mark.parametrize("public, green, red", [(False, "Suite verde:", "Suite ROSSA:"), (True, "Suite green:", "Suite RED:")])
def test_the_verdict_of_the_suite(tmp_path, public, green, red):
    """The word changes, the report does not: `esito` in the JSON stays the one the guards read."""
    root = radice(tmp_path, public)
    (root / "t").mkdir()
    def git(*a):
        subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=no", *a], check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    for body, word, code in (("assert True", green, 0), ("assert False", red, 3)):
        (root / "t" / "test_x.py").write_text(f"def test_x():\n    {body}\n", encoding="utf-8")
        git("add", ".")
        git("commit", "-q", "-m", "x")
        r = subprocess.run([sys.executable, "-B", "-X", "utf8", "-c", SENZA_JSCPD], cwd=root / "_infra" / "metodo", capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == code and word in r.stdout and (": skipped" if public else ": saltato") in r.stdout, r.stdout + r.stderr
    esiti = {json.loads(f.read_text(encoding="utf-8"))["copie"]["esito"] for f in (root / "_docs" / "suite").glob("*.json")}
    assert esiti == {"saltato"}, esiti
