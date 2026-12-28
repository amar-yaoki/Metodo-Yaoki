"""N.13 (lista METODO): la sezione 7 di AGENTS.md cita ogni modulo di `_docs/metodo/` (una cartella con SKILL.md).

Nato dalla prova di N.4 sul PC: seo e ux esistevano come moduli ma il nucleo non li citava, nessuna IA ci arrivava.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_skill  # noqa: E402


def section7(text: str) -> str:
    """The text of '## 7.' up to the next '## ' heading (or the end)."""
    start = text.index("\n## 7.")
    end = text.find("\n## ", start + 1)
    return text[start:] if end == -1 else text[start:end]


def test_section7_cites_every_module():
    text = (gen_skill.ROOT / "AGENTS.md").read_text(encoding="utf-8")
    missing = [m for m in gen_skill.modules() if f"`_docs/metodo/{m}/SKILL.md`" not in section7(text)]
    assert not missing, f"moduli non citati in AGENTS.md §7: {missing}"
