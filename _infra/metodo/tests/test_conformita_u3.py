"""U.3 (lista METODO): il Metodo rispetta le regole di Anthropic, scritto nel nucleo e in SICUREZZA.md.

Il nucleo ha la riga «misurare sì, addestrare no» e resta ≤ 50 righe; SICUREZZA.md ha la sezione
con le regole, le date di vigore, i link alle fonti e cosa il Metodo salva (mai il testo delle conversazioni).
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]


def test_nucleus_states_the_rule():
    text = originali.percorso(ROOT, "AGENTS.md", "it").read_text(encoding="utf-8")
    assert "non allenano i pesi di nessun modello" in text
    assert "credenziali mai condivise" in text
    assert len(text.splitlines()) <= 50


def test_security_doc_explains_with_dates_and_sources():
    text = originali.percorso(ROOT, "_docs/metodo/sicurezza/SKILL.md", "it").read_text(encoding="utf-8")
    assert "Regole dei fornitori di IA" in text
    for needle in ("https://www.anthropic.com/legal/aup", "https://www.anthropic.com/legal/consumer-terms",
                   "12/11/2026", "mai il testo delle conversazioni", "assistenti dei prodotti"):
        assert needle in text, needle
