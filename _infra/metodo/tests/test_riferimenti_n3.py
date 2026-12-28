"""N.3 (lista METODO): nessun file del Metodo punta a un documento che non esiste più.

Lo spostamento dei documenti nei moduli (_docs/metodo/<modulo>/SKILL.md) non deve rompere i
percorsi scritti nel nucleo, nelle guardie, nella mappa e negli altri documenti. Si controllano
i riferimenti `_docs/….md`; archivio, proposte e test (che usano nomi finti apposta) non contano.
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_riferimenti as cr  # noqa: E402


def tree(tmp_path: Path) -> Path:
    files = {
        "AGENTS.md": "Dettagli: `_docs/metodo/regia/SKILL.md` e `_docs/metodo/lavoro/SKILL.md`.\n",
        "_docs/metodo/regia/SKILL.md": "Vedi `_docs/SPARITO.md`.\n",
        "_docs/metodo/lavoro/SKILL.md": "---\nname: lavoro\n---\n",
        "_infra/metodo/guardia.py": "LIST = '_docs/ALTRO-SPARITO.md'\n",
        "_infra/metodo/tests/test_x.py": "'_docs/FINTO.md'\n",
        "_docs/archive/vecchio.md": "`_docs/ANTICO.md`\n",
        "_docs/proposte/p.md": "`_docs/FUTURO.md`\n",
    }
    for rel, text in files.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8")
    return tmp_path


def test_finds_only_broken_live_references(tmp_path):
    broken = cr.broken(tree(tmp_path))
    assert broken == [("_docs/metodo/regia/SKILL.md", "_docs/SPARITO.md"), ("_infra/metodo/guardia.py", "_docs/ALTRO-SPARITO.md")]


def test_real_repository_has_no_broken_reference():
    if not (cr.ROOT / "_docs/archive/INDEX.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/archive/INDEX.md")
    assert cr.broken(cr.ROOT) == []
