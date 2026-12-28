"""R.4 (lista METODO): nessun rimando a file assenti.

(a) `controlla_riferimenti.broken` trova anche i percorsi `_infra/…`, i file di radice, i comandi `.claude/commands/…`
    e i nomi senza cartella (`STRUTTURA-DOCS.md`) che non esistono;
(b) nella copia esportata `broken` è vuoto;
(c) `/myaoki` nella copia punta alla lista del progetto e il Piano dei Piani la legge (un solo risolutore, `lista_radice`).
"""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "_infra" / "metodo"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
import controlla_riferimenti  # noqa: E402


def esporta(tmp_path: Path) -> Path:
    dest = tmp_path / "copia"
    r = subprocess.run([sys.executable, str(HERE / "esporta_metodo.py"), "--dest", str(dest)], capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return dest


def scrivi(root: Path, rel: str, testo: str) -> None:
    f = root / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(testo, encoding="utf-8")


def test_rileva_percorsi_di_ogni_tipo(tmp_path):
    scrivi(tmp_path, "_infra/metodo/c.py", "# vedi _infra/metodo/manca.py e _infra/metodo/c.py\n")
    scrivi(tmp_path, "KERNEL.md", "Si lancia `_infra/metodo/c.py`; vedi STRUTTURA-NOPE.md e `AGENTS.md`.\n")
    scrivi(tmp_path, "_docs/metodo/x/SKILL.md", "Comando: `.claude/commands/manca.md`; guida: README-nope.md\n")
    trovati = {ref for _, ref in controlla_riferimenti.broken(tmp_path)}
    assert trovati == {"_infra/metodo/manca.py", "STRUTTURA-NOPE.md", "AGENTS.md", ".claude/commands/manca.md",
                       "README-nope.md"}, trovati


def test_nomi_del_pilota_e_percorsi_assoluti_non_contano(tmp_path):
    scrivi(tmp_path, "_docs/metodo/x/SKILL.md", "Memoria: MEMORY.md; `C:\\altro\\ISTRUZIONI.md`; `_docs/archive/vecchio.md`\n")
    assert controlla_riferimenti.broken(tmp_path) == []


def test_la_copia_non_ha_rimandi_rotti(tmp_path):
    assert controlla_riferimenti.broken(esporta(tmp_path)) == []


def test_myaoki_e_piano_dei_piani_nella_copia(tmp_path):
    copia = esporta(tmp_path)
    comando = (copia / ".claude" / "commands" / "myaoki.md").read_text(encoding="utf-8")
    assert "ACCETTAZIONE-METODO" not in comando and "ACCETTAZIONE-PROGETTO-R01.md" in comando
    import gen_piani
    nomi = [f["lista"].name for f in gen_piani.find_lists(copia)]
    assert nomi == ["ACCETTAZIONE-PROGETTO-R01.md"], nomi
    import lista_radice
    assert lista_radice.trova(copia).name == "ACCETTAZIONE-PROGETTO-R01.md"
    assert lista_radice.trova(ROOT).name.startswith("ACCETTAZIONE-" + ("PROGETTO" if lista_radice.e_copia(ROOT) else "METODO") + "-R")
