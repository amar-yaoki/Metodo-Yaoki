"""R.5 tappa 3b: gli script copiati nei progetti prendono i messaggi da `testi.messaggio`, che chiede la lingua a `originali.py`.

Criterio approvato dal pilota il 21/12: «`myaoki.py` copia anche `originali.py` insieme a `testi.py`, e il messaggio di uno
script copiato esce nella lingua del progetto»: la voce `lingua` delle sue impostazioni, altrimenti l'inglese (R.1).
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import myaoki  # noqa: E402

KEY = "script.controlla_attribuzione.saltata_bad_name"
LIST = "docs/internal/ACCETTAZIONE-PROVA-R01-21_12_2026.md"
HEAD = "# ACCETTAZIONE PROVA R01\n\n## Fase A\n\n| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|---|\n"


def aligned_project(tmp_path: Path) -> Path:
    """A project repository with a list, aligned with `--allinea --conferma`."""
    repo = tmp_path / "PJ-prova" / "app"
    repo.mkdir(parents=True)
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, capture_output=True, stdin=subprocess.DEVNULL)
    (repo / LIST).parent.mkdir(parents=True)
    (repo / LIST).write_text(HEAD + "| X.1 | Uno | c | processo | da fare | 21/12 | criterio | n |\n", encoding="utf-8", newline="\n")
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    return repo


def test_originali_is_copied_next_to_testi_and_is_fresh(tmp_path):
    repo = aligned_project(tmp_path)
    assert (repo / ".metodo" / "testi.py").is_file()
    assert (repo / ".metodo" / "originali.py").is_file()
    assert [c for c in myaoki.copies_status(repo) if c["stato"] != "fresca"] == []


@pytest.mark.parametrize("scelta,lingua", [("it", "it"), ("en", "en"), (None, "en")])
@pytest.mark.parametrize("radice", ["Path('.')", "None"])  # None: like the guards, which do not say the root
def test_a_message_of_a_copied_script_comes_out_in_the_language_of_the_project(tmp_path, scelta, lingua, radice):
    repo = aligned_project(tmp_path)
    if scelta:
        (repo / ".metodo" / "impostazioni.json").write_text(json.dumps({"lingua": scelta}), encoding="utf-8")
    code = (f"import sys; from pathlib import Path; sys.path.insert(0, '.metodo'); import testi; "
            f"sys.stdout.reconfigure(encoding='utf-8'); print(testi.messaggio({KEY!r}, {radice}, nota='X'))")
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}  # away from the Metodo
    r = subprocess.run([sys.executable, "-I", "-c", code], cwd=repo, capture_output=True, text=True, encoding="utf-8",
                       env=env, stdin=subprocess.DEVNULL, timeout=60)
    assert r.returncode == 0, r.stderr
    expected = json.loads((HERE / "stile" / "testi.json").read_text(encoding="utf-8"))[KEY][lingua].format(nota="X")
    assert r.stdout.strip() == expected
