"""R.5 (lista METODO), gruppo 3: l'aiuto degli script, l'esito di `gen_comandi`, gli hook modello e il controllo più largo.

(a) `controlla_inglese.py` vede anche i testi restituiti, i valori dei dizionari, il docstring stampato, le frasi corte e i file
    di shell; non vede i valori interni, l'italiano accanto al suo inglese, le tabelle di `DATI` e le intestazioni generate;
(b) l'aiuto di ogni script viene dal dizionario, in inglese quando la lingua è l'inglese;
(c) gli hook modello parlano la lingua del progetto e si riconoscono come generati in tutte e due.
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "_infra" / "metodo"
sys.path.insert(0, str(HERE))
import controlla_inglese  # noqa: E402
import esporta_metodo  # noqa: E402
import myaoki  # noqa: E402
import testi  # noqa: E402

USAGE = [f"_infra/metodo/{n}.py" for n in ("ci_metodo", "controlla_kernel", "controlla_seo", "controlla_token", "dora", "pezzi_comuni",
                                           "rapporto_ci", "tipo_giro", "ci_tree_verde", "misura_lighthouse", "non_copiare")]
USAGE += ["_infra/piano/gen_piani.py", "_infra/piano/gen_piano.py"]


def copia(tmp_path: Path, rel: str, testo: str) -> Path:
    f = tmp_path / rel
    f.parent.mkdir(parents=True)
    f.write_text(testo, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("codice", [
    'def f():\n    return "Rotta finita: tutti i punti sono chiusi"\n',
    'def f(x):\n    return None, "nessun punto della lista" if x else ""\n',
    'ETICHETTE = {"a": "Voci doppie"}\n',
    '"""Controllo del progetto: chi tocca la regola lo dichiara."""\nprint(__doc__)\n',
    '"""Controllo del progetto."""\nimport argparse\nargparse.ArgumentParser(description=__doc__.splitlines()[0])\n',
    'n = 1\nprint(f"scritto /{n} in {n}")\n',
    'n = 1\nprint(f"ESITO: {n} su {n} comandi freschi")\n',
    'av = None\nav.fase("cerco le liste dei progetti")\n',
], ids=["return", "return-tupla", "dizionario", "doc", "description", "corta", "esito", "fase"])
def test_il_controllo_vede(tmp_path, codice):
    assert controlla_inglese.script_italiani(copia(tmp_path, "_infra/metodo/x.py", codice)), codice


@pytest.mark.parametrize("codice", [
    'def f(r):\n    r = {"esito": "senza risposta"}\n    return r["esito"] == "senza risposta"\n',
    'NOTE = {"it": "Il Piano della lista", "en": "The Plan of the list"}\n',
    '"""Il docstring non stampato della regola."""\n',
    'def f():\n    return "# GENERATO da x.py — NON MODIFICARE: si cambia l\'originale"\n',
    'import argparse\nargparse.ArgumentParser().add_argument("--punto")\n',
    'def f():\n    return "The rule of the project"\n',
], ids=["interno", "due-lingue", "docstring", "intestazione", "opzione", "inglese"])
def test_il_controllo_non_vede(tmp_path, codice):
    assert not controlla_inglese.script_italiani(copia(tmp_path, "_infra/metodo/x.py", codice)), codice


@pytest.mark.parametrize("rel", [".githooks/pre-commit", "_infra/metodo/x.sh"])
def test_il_controllo_vede_i_file_di_shell(tmp_path, rel):
    root = copia(tmp_path, rel, '#!/bin/bash\n# commento della regola\necho "Commit bloccato: togli il segreto" >&2\n')
    assert controlla_inglese.script_italiani(root) == {rel: ["Commit bloccato: togli il segreto"]}


def test_un_commento_di_shell_non_conta(tmp_path):
    assert not controlla_inglese.script_italiani(copia(tmp_path, "_infra/x.sh", '# echo "Commit bloccato della regola"\necho "done"\n'))


@pytest.mark.parametrize("rel", USAGE)
def test_l_aiuto_viene_dal_dizionario(rel):
    codice, chiave = (ROOT / rel).read_text(encoding="utf-8"), f"script.{Path(rel).stem}.usage"
    assert "print(__doc__)" not in codice and "description=__doc__" not in codice and f'"{chiave}"' in codice
    assert not controlla_inglese.messaggio_italiano(testi.t(chiave, "en"))


def test_gli_script_non_hanno_italiano_fuori_dal_dizionario():
    """La stessa misura della copia esportata, qui sull'originale: nessuno script mostra italiano scritto a mano."""
    trovati = controlla_inglese.script_italiani(ROOT)
    assert {f: r for f, r in trovati.items() if f not in esporta_metodo.SKIP_FILES} == {}


@pytest.mark.parametrize("hook", ["pre-commit", "commit-msg"])
def test_gli_hook_modello_nelle_due_lingue(hook, tmp_path):
    it, en = myaoki.hook_models("it")[hook], myaoki.hook_models("en")[hook]
    assert "ATTENZIONE: $check" in it and "WARNING: $check" in en and "(codice $code)" in it and "(code $code)" in en
    assert not [r for r in en.splitlines() if controlla_inglese.messaggio_italiano(r)]
    assert not re.search(r"@\w+@", it + en), "un segno non riempito"
    senza_testi = [[r for r in t.splitlines() if not re.search(r"^\s*(#|echo|printf)", r)] for t in (it, en)]
    assert senza_testi[0] == senza_testi[1], "tra le lingue cambiano solo le frasi"
    assert myaoki.is_generated(it) and myaoki.is_generated(en)


def test_il_modello_inglese_blocca_un_segreto(tmp_path):
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), *a], capture_output=True, text=True, encoding="utf-8")  # noqa: E731
    git("init", "-q")
    (tmp_path / ".metodo").mkdir()
    (tmp_path / ".metodo" / "secret-patterns.txt").write_text("PAROLA_VIETATA\n", encoding="utf-8")
    (tmp_path / "a.txt").write_text("PAROLA_VIETATA\n", encoding="utf-8")
    hook = tmp_path / ".git" / "hooks" / "pre-commit"
    hook.write_text(myaoki.hook_models("en")["pre-commit"], encoding="utf-8", newline="\n")
    hook.chmod(0o755)
    git("add", "a.txt")
    r = git("-c", "user.name=x", "-c", "user.email=x@example.com", "commit", "-m", "x")
    assert r.returncode != 0 and "[BLOCKED] possible secret in: a.txt" in r.stderr and "Commit blocked" in r.stderr, r.stderr


def test_cosa_aggiungere_agli_hook_propri_nelle_due_lingue(tmp_path):
    hook = copia(tmp_path, "deploy/hooks/pre-commit", "#!/bin/bash\nexit 0\n")
    it, en = myaoki.hook_todo(hook, "it"), myaoki.hook_todo(hook, "en")
    assert len(it) == len(en) == len(myaoki.HOOK_CALLS["pre-commit"])
    assert "aggiungi grep" in it[0] and "(codice 1 = blocco)" in it[0] and "(codice 3 = blocco)" in it[1]
    assert "add grep" in en[0] and not [r for r in en if controlla_inglese.messaggio_italiano(r)]
