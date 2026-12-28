"""M.12 (lista METODO): modello di brief per le sessioni di lavoro di Claude.

`_docs/metodo/lavoro/BRIEF-SESSIONE.md` ha un blocco «modello» con le stesse sezioni del brief delle IA esterne:
compilato, passa `controlla_brief.py`; vuoto, no. Le regole fisse che la Regia non deve riscrivere ci sono:
worktree dal ramo principale, test che prima fallisce, suite o giro solo con il via della Regia, niente unione,
solo la propria riga della lista, connettori spenti (M.7).
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import controlla_brief  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

MODEL = originali.percorso(ROOT, "_docs/metodo/lavoro/BRIEF-SESSIONE.md", "it")


def block() -> str:
    m = re.search(r"~~~markdown modello\n(.*?)\n~~~", MODEL.read_text(encoding="utf-8"), re.S)
    assert m, "BRIEF-SESSIONE.md: serve il blocco ~~~markdown modello"
    return m.group(1)


def test_empty_model_does_not_pass():
    assert controlla_brief.problems(block())


def test_filled_model_passes_the_same_check():
    filled = re.sub(r"«da riempire[^»]*»", "valore", block().replace("«da riempire: es. C.3 — Ricerca dei contatti per nome»", "C.3 — Ricerca dei contatti"))
    assert controlla_brief.problems(filled) == []


def test_fixed_rules_are_in_the_model():
    text = block()
    for rule in ("git worktree add", "ramo principale", "fallisce", "solo con il via della Regia", "Mai: push sul ramo principale, unioni",
                 "la **tua** riga della lista", "NOTA PER LA REGIA:", "M.7", "G.34"):
        assert rule in text, rule
