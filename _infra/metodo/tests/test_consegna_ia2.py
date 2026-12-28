"""IA.2 (lista METODO): ogni consegna di un'IA esterna arriva su un ramo `ia/<modello>/<ID>` o come patch,
con nota CONSEGNA a formato fisso.

`controlla_consegna.py` promuove (codice 0) una nota `CONSEGNA-<SIGLA>-<ID>-<modello>.md` con le cinque sezioni
(Fatto · Non fatto · File toccati · Comandi eseguiti · Domande), ognuna una volta sola e non vuota; la boccia (codice 3)
se una sezione manca, è vuota o ripetuta, o se il nome della nota non è nella forma. Con `--ramo` il ramo deve essere
`ia/<modello>/<ID>` con modello e ID della nota: `main`, `master` o un altro modello/ID → codice 3.
Il modulo `collaborazione-ia` dice di lanciare lo script (Regola 4 e passo 1 del controllo della Regia).
"""
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "_infra" / "metodo" / "controlla_consegna.py"
MODULE = originali.percorso(ROOT, "_docs/metodo/collaborazione-ia/SKILL.md", "it")
NAME = "CONSEGNA-METODO-Z.1-deepseek-v3.2.md"
GOOD = """# CONSEGNA METODO Z.1 — deepseek-v3.2

## Fatto
Script `_infra/metodo/conta_righe.py` e il suo test.

## Non fatto
Niente.

## File toccati
- `_infra/metodo/conta_righe.py`
- `_infra/metodo/tests/test_conta_righe_z1.py`

## Comandi eseguiti
- `python3 -m pytest -q _infra/metodo/tests/test_conta_righe_z1.py` → rosso prima, 3 passed dopo

## Domande
Nessuna.
"""


def run(note: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(note), *extra],
                          capture_output=True, text=True, encoding="utf-8")


def write(tmp_path: Path, text: str, name: str = NAME) -> Path:
    note = tmp_path / name
    note.write_text(text, encoding="utf-8")
    return note


def test_good_note_passes(tmp_path):
    result = run(write(tmp_path, GOOD))
    assert result.returncode == 0, result.stdout + result.stderr


def test_missing_section_is_rejected(tmp_path):
    cut = re.sub(r"^## Comandi eseguiti\n.*?(?=^## )", "", GOOD, flags=re.S | re.M)
    assert cut != GOOD
    result = run(write(tmp_path, cut))
    assert result.returncode == 3
    assert "Comandi eseguiti" in result.stdout


def test_empty_section_is_rejected(tmp_path):
    empty = re.sub(r"(^## Non fatto\n).*?(?=^## )", r"\1\n", GOOD, flags=re.S | re.M)
    assert empty != GOOD
    result = run(write(tmp_path, empty))
    assert result.returncode == 3
    assert "Non fatto" in result.stdout


def test_repeated_section_is_rejected(tmp_path):
    result = run(write(tmp_path, GOOD + "\n## Fatto\nAncora.\n"))
    assert result.returncode == 3
    assert "Fatto" in result.stdout


def test_wrong_note_name_is_rejected(tmp_path):
    for name in ("consegna.md", "CONSEGNA-METODO-deepseek-v3.2.md", "NOTA-METODO-Z.1-deepseek-v3.2.md"):
        result = run(write(tmp_path, GOOD, name))
        assert result.returncode == 3, name
        assert "nome" in result.stdout, name


def test_branch_main_is_rejected(tmp_path):
    note = write(tmp_path, GOOD)
    for branch in ("main", "master"):
        result = run(note, "--ramo", branch)
        assert result.returncode == 3, branch
        assert branch in result.stdout


def test_branch_with_other_model_or_id_is_rejected(tmp_path):
    note = write(tmp_path, GOOD)
    for branch in ("ia/qwen3/Z.1", "ia/deepseek-v3.2/Z.2", "feature/Z.1", "ia/deepseek-v3.2"):
        result = run(note, "--ramo", branch)
        assert result.returncode == 3, branch
        assert "ramo" in result.stdout, branch


def test_right_branch_passes(tmp_path):
    result = run(write(tmp_path, GOOD), "--ramo", "ia/deepseek-v3.2/Z.1")
    assert result.returncode == 0, result.stdout + result.stderr


def test_module_points_to_the_script():
    text = MODULE.read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 150
    rule4 = re.search(r"^## Regola 4.*?(?=^## )", text, re.S | re.M).group(0)
    assert "controlla_consegna.py" in rule4
    step1 = re.search(r"^1\. .*$", text.split("## Come la Regia controlla una consegna")[1], re.M).group(0)
    assert "controlla_consegna.py" in step1
