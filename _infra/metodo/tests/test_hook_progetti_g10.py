"""G.10 (lista METODO): il modello di hook dei progetti in `_docs/metodo/kernel-fla/SKILL.md` gira anche su Linux e Mac
(Python trovato come in G.9, file eseguibile).

Trovato in G.9 (15/10): il modulo indicava ancora `py .metodo/controlla_kernel.py "$1"`; `py` esiste solo su Windows,
quindi fuori da Windows il controllo del Kernel dei progetti non girava. Il modello sta in un solo posto (X.1):
il blocco del modulo, che la prova del pilota (prova_kernel.py) legge e scrive su disco.
"""
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import prova_kernel  # noqa: E402

SKILL = ROOT / "_docs" / "metodo" / "kernel-fla" / "SKILL.md"
G9_PY = 'PY="$(command -v py || command -v python3 || command -v python)"; PY="${PY:-py}"'


def test_module_has_the_hook_model_and_it_finds_python_like_g9():
    hook = prova_kernel.hook_model(SKILL.read_text(encoding="utf-8"))
    assert hook.startswith("#!/bin/bash\n")
    assert G9_PY in hook
    assert '"$PY" .metodo/controlla_kernel.py "$1"' in hook


def test_module_never_calls_the_windows_launcher_alone():
    text = SKILL.read_text(encoding="utf-8")
    assert "`py .metodo/" not in text
    assert "\npy .metodo/" not in text


def test_pilot_proof_uses_the_module_model():
    assert prova_kernel.HOOK == prova_kernel.hook_model(SKILL.read_text(encoding="utf-8"))


@pytest.mark.skipif(os.name == "nt", reason="i permessi Unix si provano su Linux e Mac")
def test_hook_written_on_disk_is_executable_and_really_blocks(tmp_path):
    repo = tmp_path / "progetto"
    repo.mkdir()
    prova_kernel.setup(repo, True)
    hook = repo / ".git" / "hooks" / "commit-msg"
    assert hook.stat().st_mode & stat.S_IXUSR
    (repo / "KERNEL.md").write_text(prova_kernel.KERNEL.format(data=prova_kernel.PAST), encoding="utf-8")
    prova_kernel.git(repo, "commit", "-q", "-am", "data del blocco passata\n\nKernel: prova\n")
    (repo / "core" / "calcolo.py").write_text("9\n", encoding="utf-8")
    prova_kernel.git(repo, "add", "-A")
    r = prova_kernel.git(repo, "commit", "-q", "-m", "cambio senza dichiarazione")
    assert r.returncode != 0, "l'hook scritto su disco non ha fermato il commit"
    assert "Kernel:" in r.stderr
    msg = tmp_path / "msg"
    msg.write_text("cambio senza dichiarazione\n", encoding="utf-8")
    direct = subprocess.run([sys.executable, str(repo / ".metodo" / "controlla_kernel.py"), str(msg)],
                            cwd=repo, capture_output=True, text=True)
    assert direct.returncode == 3, direct.stdout + direct.stderr


def test_la_prova_del_pilota_del_kernel_riesce():
    """R.1: the trial project speaks the language of this root; without it the trial looked for Italian words in English messages."""
    assert prova_kernel.main() == 0
