"""N.36-N.45 (lista METODO): il testo corto delle nuove regole è nella skill giusta, con l'ID, e la copia generata è allineata."""
import re
import subprocess
import sys
from pathlib import Path

import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]

# ID -> (skill, parole che la regola deve contenere)
REGOLE = {
    "N.36": ("ux", ["1280", "150%"]),
    "N.37": ("ux", ["suggerimento", "solo-icona"]),
    "N.38": ("lavoro", ["Test cambiato:", "file:riga"]),
    "N.39": ("sicurezza", ["legale", "registro"]),
    "N.43": ("sicurezza", ["minacc", "non si accende"]),
    "N.44": ("operazioni", ["commit precedente", "tempo"]),
    "N.45": ("regia", ["30%", "get_usage"]),
    "N.40": ("standard-codice", ["UTF-8", "reconfigure"]),
}


def righe_con_id(skill: str, id_: str) -> list[str]:
    text = originali.percorso(ROOT, f"_docs/metodo/{skill}/SKILL.md", "it").read_text(encoding="utf-8")
    return [r for r in text.splitlines() if f"({id_})" in r or f"({id_}," in r or f", {id_})" in r]


@pytest.mark.parametrize("id_", sorted(REGOLE))
def test_regola_nella_skill_giusta(id_):
    skill, parole = REGOLE[id_]
    righe = righe_con_id(skill, id_)
    assert righe, f"{id_}: nessuna regola con ({id_}) in {skill}/SKILL.md"
    assert len(righe) <= 3, f"{id_}: al massimo 3 righe"
    testo = " ".join(righe)
    for p in parole:
        assert p in testo, f"{id_}: manca «{p}»"


def test_n45_anche_in_sessione_memoria():
    righe = righe_con_id("sessione-memoria", "N.45")
    assert righe and "Risparmio:" in " ".join(righe) and "get_usage" in " ".join(righe)


@pytest.mark.usefixtures("lingua_della_radice")
def test_copie_generate_allineate():
    """Le copie in .claude/skills sono fresche (gen_skill.py senza --scrivi le controlla)."""
    r = subprocess.run([sys.executable, str(ROOT / "_infra" / "metodo" / "gen_skill.py")],
                       capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    # only the copies of the Metodo root: the projects' copies (PJ-*/…) arrive with their own alignment (--allinea)
    vecchie = [r_ for r_ in r.stdout.splitlines() if r_.startswith("✗ ./.claude/skills/")]
    assert not vecchie, "copie non fresche (gen_skill.py --scrivi): " + "; ".join(vecchie)
