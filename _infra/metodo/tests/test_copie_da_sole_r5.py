"""R.5 tappa 3b: i 4 script copiati nei progetti hanno i messaggi nel dizionario e, da soli, funzionano lo stesso.

Criterio del pilota (22/12): «I 4 script copiati prendono i messaggi dal dizionario quando ce l'hanno accanto. Da soli
funzionano lo stesso: stessa decisione, stesso codice d'uscita, e al posto della frase la chiave con i suoi dati».
Il caso vero: il deploy di un progetto estrae `tipo_giro.py` del commit in un file temporaneo e lo lancia da lì.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
SCRIPTS = ("controlla_kernel.py", "tipo_giro.py", "non_copiare.py", "pezzi_comuni.py")
DICTIONARY = ("testi.py", "originali.py", "stile/testi.json")
SHA = "a" * 40
KERNEL = "# KERNEL\n\n## File del kernel\n- `core/*`\n\n## Test\n- `tests/*`\n\n## Controllo\n- Blocco dal: 2026-01-01\n"


def run(script: Path, *args: str, cwd: Path, timeout: int = 60) -> subprocess.CompletedProcess:
    """The script launched as a program, away from the Metodo."""
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH" and not k.startswith("GIT_")}
    if cwd != HERE.parents[1]:
        env.pop("METODO_LINGUA", None)  # another copy speaks its own language, not the one of these tests (R.3)
    return subprocess.run([sys.executable, str(script), *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          env=env, stdin=subprocess.DEVNULL, timeout=timeout)


def put(folder: Path, *names: str) -> None:
    """Copy files of the Metodo into a folder."""
    for name in names:
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(HERE / name, folder / name)


def kernel_commit(repo: Path) -> Path:
    """A repository with a staged kernel file, without reason and test; returns the commit message file."""
    (repo / "core").mkdir(parents=True)
    (repo / "core" / "a.py").write_text("X = 1\n", encoding="utf-8")
    (repo / "KERNEL.md").write_text(KERNEL, encoding="utf-8")
    for args in (("init", "-q"), ("add", "core", "KERNEL.md")):
        subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    message = repo / "MSG"
    message.write_text("fix\n", encoding="utf-8")
    return message


def report(folder: Path, esito: str) -> Path:
    """A full round report for SHA."""
    f = folder / f"{esito}.txt"
    f.write_text(f"commit: {SHA}\nesito: {esito}\ntipo: completo\n", encoding="utf-8")
    return f


def test_kernel_alone_blocks_with_the_key(tmp_path):
    message = kernel_commit(tmp_path)
    put(tmp_path / ".metodo", "controlla_kernel.py")
    r = run(tmp_path / ".metodo" / "controlla_kernel.py", str(message), cwd=tmp_path)
    assert r.returncode == 3, r.stderr
    assert "script.controlla_kernel.no_reason" in r.stderr and "core/a.py" in r.stderr


def test_tipo_giro_alone_in_a_temporary_file_like_the_deploy(tmp_path):
    tool = tmp_path / "tmp.2kubLEOJMA"  # mktemp: no extension, nothing next to it
    shutil.copy(HERE / "tipo_giro.py", tool)
    settings = tmp_path / "impostazioni.json"
    settings.write_text('{"prova_deploy": "ci"}', encoding="utf-8")
    assert run(tool, "--prova-deploy", str(settings), cwd=tmp_path).stdout.strip() == "ci"
    good = run(tool, "--verifica-rapporto", str(report(tmp_path, "VERDE")), "--commit", SHA, cwd=tmp_path)
    assert good.returncode == 0, good.stderr
    assert SHA in good.stdout
    bad = run(tool, "--verifica-rapporto", str(report(tmp_path, "ROSSO")), "--commit", SHA, cwd=tmp_path)
    assert bad.returncode == 3
    assert "script.tipo_giro.not_green" in bad.stderr and "ROSSO" in bad.stderr


def test_non_copiare_alone_is_off_without_its_data(tmp_path):
    put(tmp_path / ".metodo", "non_copiare.py")
    r = run(tmp_path / ".metodo" / "non_copiare.py", "--radice", str(tmp_path), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "script.non_copiare.off" in r.stdout


def test_non_copiare_alone_blocks_a_wrong_configuration(tmp_path):
    put(tmp_path / ".metodo", "non_copiare.py")
    (tmp_path / ".metodo" / "copie.json").write_text('{"zone": [{"nome": "z", "radice": ".", "modo": "x"}]}', encoding="utf-8")
    r = run(tmp_path / ".metodo" / "non_copiare.py", "--radice", str(tmp_path), cwd=tmp_path)
    assert r.returncode == 3, r.stdout + r.stderr
    assert "script.non_copiare.bad_mode" in r.stdout


def test_pezzi_comuni_without_the_dictionary_says_the_key(tmp_path):
    subprocess.run(["git", "-C", str(tmp_path), "init", "-q"], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    put(tmp_path / ".metodo", "pezzi_comuni.py", "controlla_kernel.py")  # it imports controlla_kernel
    data = {"tipi": [{"id": "T", "nome": "n", "pezzo": "p", "usi": "no", "segnali": [], "estensioni": []}]}
    (tmp_path / ".metodo" / "pezzi_comuni.json").write_text(json.dumps(data), encoding="utf-8")
    r = run(tmp_path / ".metodo" / "pezzi_comuni.py", "--commit", cwd=tmp_path)
    assert r.returncode == 1, r.stderr
    assert "script.pezzi_comuni.not_lists" in r.stdout


@pytest.mark.parametrize("public, kernel, giro", [
    (False, "senza la riga «Kernel: <motivo>»", "serve VERDE"),
    (True, "without the line «Kernel: <reason>»", "VERDE is needed"),
])
def test_with_the_dictionary_the_sentence_is_in_the_language_of_the_root(tmp_path, public, kernel, giro):
    message = kernel_commit(tmp_path)
    folder = tmp_path / "_infra" / "metodo"
    put(folder, *SCRIPTS, *DICTIONARY)
    if public:  # what tells the public copy apart (originali.SEGNO)
        (tmp_path / "AGENTS.it.md").write_text("x\n", encoding="utf-8")
    r = run(folder / "controlla_kernel.py", str(message), cwd=tmp_path)
    assert r.returncode == 3 and kernel in r.stderr, r.stderr
    r = run(folder / "tipo_giro.py", "--verifica-rapporto", str(report(tmp_path, "ROSSO")), "--commit", SHA, cwd=tmp_path)
    assert r.returncode == 3 and giro in r.stderr, r.stderr


@pytest.mark.parametrize("script", SCRIPTS)
def test_every_key_is_in_the_dictionary_with_its_data(script):
    """Alone the script hides a missing key behind the key itself: here a wrong key or datum is red."""
    voices = json.loads((HERE / "stile" / "testi.json").read_text(encoding="utf-8"))
    used = 0
    for node in ast.walk(ast.parse((HERE / script).read_text(encoding="utf-8"))):
        if not isinstance(node, ast.Call) or getattr(node.func, "id", "") not in ("_msg", "_line"):
            continue
        key = next((a.value for a in node.args if isinstance(a, ast.Constant)), "")
        if not str(key).startswith("script."):
            continue
        used += 1
        given = {k.arg for k in node.keywords}
        assert not given & {"key", "chiave", "root"}, (key, "a datum named like a parameter of _msg or messaggio")
        for language in ("it", "en"):
            assert set(re.findall(r"(?<!\{)\{(\w+)[^{}]*\}", voices[key][language])) == given, (key, language)
    assert used
