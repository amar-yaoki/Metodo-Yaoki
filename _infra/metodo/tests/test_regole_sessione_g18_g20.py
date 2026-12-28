"""G.18 e G.20 (lista METODO): due regole del modulo sessione-memoria, trovate da una Regia di progetto il 16/10.

G.18: nella radice del Metodo non si cambia ramo (un lavoro su ramo si fa in un worktree).
G.20: le note per la Regia vanno a «parent» o alla Regia attiva, mai a un id scritto a mano; chi subentra scrive alle figlie.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

MODULE = originali.percorso(Path(__file__).resolve().parents[3], "_docs/metodo/sessione-memoria/SKILL.md", "it")


def lines_of(code: str) -> list[str]:
    return [l for l in MODULE.read_text(encoding="utf-8").splitlines() if f"({code})" in l]


def test_g18_never_switch_branch_in_shared_folder():
    found = " ".join(lines_of("G.18"))
    assert "worktree" in found and "ramo" in found and "mai" in found


def test_g20_notes_go_to_parent_or_active_regia():
    found = " ".join(lines_of("G.20"))
    assert "parent" in found and "Regia attiva" in found and "id" in found and "subentra" in found
