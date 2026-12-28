"""IA.1 (lista METODO): un modello unico di brief per i meccanici esterni (IA diverse da Claude).

Il modello `_docs/metodo/collaborazione-ia/BRIEF.md` ha tutte le sezioni obbligatorie e un esempio compilato;
`controlla_brief.py` boccia (codice 3) un brief senza una sezione o con una sezione vuota o da riempire,
e promuove l'esempio compilato. Il modulo `collaborazione-ia` sta in 150 righe; il nucleo non cita più
`PROMPT-OPENCODE.md`, che è in archivio con la sua riga di INDEX.
"""
import pytest
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]
HERE = ROOT / "_infra" / "metodo"
MODULE = originali.percorso(ROOT, "_docs/metodo/collaborazione-ia/SKILL.md", "it")
BRIEF = originali.percorso(ROOT, "_docs/metodo/collaborazione-ia/BRIEF.md", "it")
SCRIPT = HERE / "controlla_brief.py"

sys.path.insert(0, str(HERE))


def blocks() -> dict[str, str]:
    """The two ~~~ blocks of the model file, by their tag: «modello» (to copy) and «esempio» (filled in)."""
    text = BRIEF.read_text(encoding="utf-8")
    found = dict(re.findall(r"^~~~markdown (\w+)\n(.*?)^~~~$", text, re.S | re.M))
    assert set(found) == {"modello", "esempio"}, "BRIEF.md: servono i blocchi ~~~markdown modello e ~~~markdown esempio"
    return found


def run(path: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True, encoding="utf-8")


def test_model_has_every_section():
    import controlla_brief as cb
    model = blocks()["modello"]
    assert set(cb.REQUIRED) <= set(cb.sections(model)), "il modello non ha tutte le sezioni obbligatorie"
    assert len(cb.REQUIRED) >= 9


def test_example_passes(tmp_path):
    brief = tmp_path / "BRIEF-METODO-Z.1-deepseek-v3.2.md"
    brief.write_text(blocks()["esempio"], encoding="utf-8")
    result = run(brief)
    assert result.returncode == 0, result.stdout + result.stderr


def test_brief_without_forbidden_files_is_rejected(tmp_path):
    example = blocks()["esempio"]
    cut = re.sub(r"^## File vietati\n.*?(?=^## )", "", example, flags=re.S | re.M)
    assert cut != example
    brief = tmp_path / "senza-vietati.md"
    brief.write_text(cut, encoding="utf-8")
    result = run(brief)
    assert result.returncode == 3
    assert "File vietati" in result.stdout


def test_brief_without_pieces_to_reuse_is_rejected(tmp_path):
    """G.43: the «Pezzi da riusare (obbligatori)» section is required."""
    example = blocks()["esempio"]
    cut = re.sub(r"^## Pezzi da riusare \(obbligatori\)\n.*?(?=^## )", "", example, flags=re.S | re.M)
    assert cut != example
    brief = tmp_path / "senza-pezzi.md"
    brief.write_text(cut, encoding="utf-8")
    result = run(brief)
    assert result.returncode == 3
    assert "Pezzi da riusare (obbligatori)" in result.stdout

def test_empty_or_unfilled_section_is_rejected(tmp_path):
    example = blocks()["esempio"]
    empty = re.sub(r"(^## Comandi ammessi\n).*?(?=^## )", r"\1\n", example, flags=re.S | re.M)
    (tmp_path / "vuota.md").write_text(empty, encoding="utf-8")
    assert run(tmp_path / "vuota.md").returncode == 3
    (tmp_path / "modello.md").write_text(blocks()["modello"], encoding="utf-8")
    assert run(tmp_path / "modello.md").returncode == 3, "il modello non riempito non può partire"
    assert run(BRIEF).returncode == 3, "il file del modello (sezioni ripetute) non è un brief"


def test_module_is_short_and_has_header():
    text = MODULE.read_text(encoding="utf-8")
    assert len(text.splitlines()) <= 150
    assert re.match(r"---\nname: collaborazione-ia\ndescription: .+\n---\n", text)
    assert "collaborazione-ia/BRIEF.md" in text and "controlla_brief.py" in text


def test_prompt_opencode_retired():
    if not (ROOT / "_docs/archive/INDEX.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/archive/INDEX.md")
    nucleus = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "PROMPT-OPENCODE" not in nucleus
    assert "_docs/metodo/collaborazione-ia/SKILL.md" in nucleus
    assert len(nucleus.splitlines()) <= 50
    assert not (ROOT / "_docs" / "PROMPT-OPENCODE.md").exists()
    assert list((ROOT / "_docs" / "archive").glob("*/PROMPT-OPENCODE.md")), "PROMPT-OPENCODE.md non è in archivio"
    assert "PROMPT-OPENCODE" in (ROOT / "_docs" / "archive" / "INDEX.md").read_text(encoding="utf-8")
