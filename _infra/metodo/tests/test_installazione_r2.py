"""R.2 (lista METODO): l'installazione si esegue come scritta.

(a) la copia esportata ha un `.gitignore` che tiene fuori `.env` e le cache: dopo `git init` e `git add -A` del README
    (sezione «Da una copia, senza clone») nessun `.env` è nell'indice;
(b) i due README (IT/EN) dicono i programmi che servono (Python 3.10+, `pytest`, `pytest-xdist`, `pyyaml`, `ruff`, `radon`),
    come lanciare `sh` da PowerShell, e la riga sul Mac non dice «mai» mentre la CI per Mac c'è;
(c) i due README dicono cosa mostra `--applica` senza Git.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ESPORTA = ROOT / "_infra" / "metodo" / "esporta_metodo.py"
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import esporta_metodo  # noqa: E402

README = esporta_metodo.readme(ROOT)  # nel banco README.md / README.en.md, nella copia README.it.md / README.md
INSTALL = {"it": "## Installare", "en": "## Install"}
DOVE = {"it": "## Dove tenerlo", "en": "## Where to keep it"}
PROVATO = {"it": "Dove è provato", "en": "Where it is proven"}
MAI = {"it": "mai", "en": "never"}


def sezione(testo: str, titolo: str) -> str:
    return testo.split(titolo, 1)[1].split("\n## ", 1)[0]


def test_la_copia_non_mette_env_nell_indice(tmp_path):
    dest = tmp_path / "copia"
    r = subprocess.run([sys.executable, str(ESPORTA), "--dest", str(dest)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    assert (dest / ".gitignore").is_file(), "nella copia manca .gitignore"
    (dest / ".env").write_text("SEGRETO=1\n", encoding="utf-8")
    (dest / "_infra" / "metodo" / ".pytest_cache").mkdir(parents=True)
    (dest / "_infra" / "metodo" / ".pytest_cache" / "x").write_text("x", encoding="utf-8")
    for comando in (["git", "init", "-q", "-b", "main"], ["git", "add", "-A"]):
        subprocess.run(comando, cwd=dest, check=True, capture_output=True)
    indice = subprocess.run(["git", "ls-files"], cwd=dest, capture_output=True, text=True, check=True).stdout.split("\n")
    assert ".env" not in indice, "git add -A ha messo .env nell'indice"
    assert not [f for f in indice if ".pytest_cache" in f], "git add -A ha messo una cache nell'indice"
    assert "AGENTS.md" in indice


def test_i_requisiti_sono_tutti_nei_due_readme():
    for lingua, path in README.items():
        sez = sezione(path.read_text(encoding="utf-8"), INSTALL[lingua])
        for voce in ("3.10", "pytest", "pytest-xdist", "pyyaml", "ruff", "radon", "PowerShell", "Git Bash"):
            assert voce in sez, (lingua, voce)


def test_la_riga_sul_mac_non_dice_mai():
    for lingua, path in README.items():
        sez = sezione(path.read_text(encoding="utf-8"), INSTALL[lingua])
        riga = next(r for r in sez.splitlines() if r.startswith(PROVATO[lingua]))
        mac = riga.split("**Mac**", 1)[1]
        assert MAI[lingua] not in mac.lower() and "macos-latest" in mac, (lingua, riga)


def test_senza_git_dice_cosa_mostra_applica():
    for lingua, path in README.items():
        sez = sezione(path.read_text(encoding="utf-8"), DOVE[lingua])
        assert "--applica" in sez, lingua
