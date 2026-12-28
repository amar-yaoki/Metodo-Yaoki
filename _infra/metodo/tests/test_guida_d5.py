"""D.5 (lista METODO): la guida di installazione del Metodo (README.md) è completa e non cita file che non esistono."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_guide_covers_the_install_steps():
    for needle in ("AGENTS.md", "gen_skill.py", "gen_agents.py", "gen_comandi.py", "/myaoki", "core.hooksPath", "ACCETTAZIONE"):
        assert needle in README, needle


def test_every_path_in_the_guide_exists():
    paths = re.findall(r"`((?:_infra|_docs|\.claude|\.githooks)/[^\s`<>*]+|AGENTS\.md|CLAUDE\.md)`", README)
    assert paths
    missing = [p for p in paths if not (ROOT / p.rstrip("/")).exists()]
    assert missing == [], missing
