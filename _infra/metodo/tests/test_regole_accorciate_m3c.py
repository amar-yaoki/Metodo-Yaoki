"""M.3c (lista METODO): regole accorciate una per una (pilota, 24/11). Ogni skill si accorcia senza cambiare il senso
delle regole; il pilota approva ogni cambio. Qui, per ogni skill già fatta, il tetto di caratteri dopo i cambi approvati."""
from pathlib import Path

import pytest
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]
TETTI = {  # skill → la skill deve stare sotto questo numero (per le 11 skill: i caratteri prima dei cambi)
    "regia": 11_000,  # 24/11: C1–C10 approvati dal pilota («Tutti sì»), prima 11.137 (dopo M.3), dopo 10.103
    "collaborazione-ia": 5366,  # 13/12: +34 per N.17 passo 2 (lancia.sh al posto di py, approvato dal pilota); prima 5332;  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 5298
    "documentazione": 7232,  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 7148
    "kernel-fla": 5984,  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 5926
    "lavoro": 6197,  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 6114
    "nuovo-progetto": 5419,  # 13/12: +151 per N.17 passo 2 (lancia.sh al posto di py, approvato dal pilota); prima 5268;  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 5249
    "operazioni": 5900,  # 12/12: G.47 Regola 8 approvata dal pilota (prima tetto 5300, dopo 5860); 04/12: G.46 (prima 4569, dopo 5262)
    "seo": 4258,  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 4246
    "sessione-memoria": 6802,  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 6669
    "standard-codice": 5465,  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 5398
    "struttura": 5799,  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 5795
    "ux": 6139,  # 13/12: +14 per N.17 passo 2 (lancia.sh al posto di py, approvato dal pilota); prima 6125;  # 24/11: tetto = caratteri prima dei cambi approvati dal pilota (deve scendere), dopo 6069
}


@pytest.mark.parametrize("skill,tetto", TETTI.items())
def test_skill_accorciata(skill, tetto):
    n = len(originali.percorso(ROOT, f"_docs/metodo/{skill}/SKILL.md", "it").read_text(encoding="utf-8"))
    assert n < tetto, f"{skill}: {n} caratteri, tetto {tetto}"
