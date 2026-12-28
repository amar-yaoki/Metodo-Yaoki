"""N.59 (lista METODO): primo repository da una copia.

Il contratto: nei README (IT e EN) la parte «Installare» ha una sottosezione `### ` con un blocco di codice che crea il
repository da una copia senza clone: `git init -b main`, `core.hooksPath`, bit di esecuzione degli hook, primo commit con
le righe `Regia:` e `Kernel:`. I comandi si leggono dal README della copia esportata e si lanciano lì, così come scritti.
"""
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import ci_metodo  # noqa: E402
import esporta_metodo  # noqa: E402
import testi  # noqa: E402

TITOLI = {"it": "### Da una copia, senza clone", "en": "### From a copy, without cloning"}
HOOK = (".githooks/pre-commit", ".githooks/commit-msg", ".githooks/pre-push")


def readme(lingua: str, copia: Path | None = None) -> Path:
    """Il README di una lingua: nel banco di lavoro, o nella copia esportata (N.54 li rinomina)."""
    # N.56: il solo posto che sa quale README è di quale lingua, nel banco di lavoro e nella copia.
    return esporta_metodo.readme(ROOT if copia is None else copia)[lingua]


def comandi(testo: str, lingua: str) -> list[str]:
    """Le righe di comando del blocco di codice della sottosezione (vuoto se manca)."""
    parte = testo.partition(TITOLI[lingua] + "\n")[2]
    parte = re.split(r"^##+ ", parte, maxsplit=1, flags=re.M)[0]
    blocco = re.search(r"^```[a-z]*\n(.*?)^```", parte, re.M | re.S)
    return blocco.group(1).strip().splitlines() if blocco else []


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_il_readme_dice_i_quattro_elementi(lingua):
    righe = comandi(readme(lingua).read_text(encoding="utf-8"), lingua)
    assert "git init -b main" in righe, righe
    assert "git config core.hooksPath .githooks" in righe
    assert "git add --chmod=+x " + " ".join(HOOK) in righe
    assert "chmod +x " + " ".join(HOOK) in "\n".join(righe), "su Linux e Mac il bit serve anche sul file"
    commit = next(r for r in righe if r.startswith("git commit "))
    assert '-m "Regia: ' in commit and '-m "Kernel: ' in commit


def nuova_copia(copia: Path) -> None:
    """Una copia senza `.git`: esportata dal banco di lavoro, o duplicata se il test gira già in una copia."""
    if (ROOT / "README.en.md").exists():
        esporta_metodo.export(copia)
    else:
        shutil.copytree(ROOT, copia, ignore=shutil.ignore_patterns(".git", "__pycache__", ".pytest_cache", "log", "cache"))


def ambiente(tmp_path: Path) -> dict:
    """Un git come sul PC di un altro: solo nome e posta, ramo predefinito `master`."""
    globale = tmp_path / "gitconfig"
    globale.write_text("[user]\n\tname = prova\n\temail = prova@prova\n[init]\n\tdefaultBranch = master\n", encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    return {**env, "GIT_CONFIG_GLOBAL": str(globale)}


def lancia(argomenti: list[str], copia: Path, env: dict) -> subprocess.CompletedProcess:
    return subprocess.run(argomenti, cwd=copia, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_i_comandi_scritti_fanno_il_primo_commit(lingua, tmp_path):
    copia, env = tmp_path / "copia", ambiente(tmp_path)
    nuova_copia(copia)
    righe = comandi(readme(lingua, copia).read_text(encoding="utf-8"), lingua)
    assert righe, "nel README della copia mancano i comandi"
    uscita = ""
    for riga in righe:
        argomenti = shlex.split(riga, comments=True)
        if not argomenti or (argomenti[0] == "chmod" and os.name == "nt"):
            continue
        out = lancia(argomenti, copia, env)
        assert out.returncode == 0, f"{riga}\n{out.stdout}{out.stderr}"
        uscita += out.stdout + out.stderr
    assert testi.t("script.hooks.no_secret", "en") in uscita, "gli hook non sono partiti, o non in inglese (R.5)"
    assert not [segno for segno in ci_metodo.BROKEN if segno in uscita], uscita
    assert lancia(["git", "log", "--oneline"], copia, env).stdout.count("\n") == 1
    assert lancia(["git", "branch", "--show-current"], copia, env).stdout.strip() == "main"
    modi = lancia(["git", "ls-files", "-s", *HOOK], copia, env).stdout.splitlines()
    assert len(modi) == len(HOOK) and all(r.startswith("100755 ") for r in modi), modi
