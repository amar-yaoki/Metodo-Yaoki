"""N.29 (lista METODO): lo stato «passato al progetto».

Un punto del Metodo che va fatto dentro un progetto (es. A.4–A.6) si chiude con lo stato «passato al progetto»:
il Piano lo riconosce e lo conta tra i chiusi, la guardia degli stati non lo segnala come fuori elenco,
la vista corta (N.22) non lo mostra. Non si confonde con «NON approvato» (bocciato dal pilota).
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "piano"))

import gen_piani  # noqa: E402
import gen_piano  # noqa: E402
import vista_corta  # noqa: E402

ROW = "| A.4 | Qualità in CI | c | processo | passato al progetto | 22/10 | criterio | lo fa il progetto |"
LISTA = ("# ACCETTAZIONE PROVA R01\n\n## Fase A\n\n| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n"
         "|---|---|---|---|---|---|---|---|\n" + ROW + "\n| A.5 | Aperto | c | processo | da fare | 22/10 | criterio | n |\n")


def test_piano_knows_the_state():
    assert gen_piano.classify("passato al progetto") == "passato_progetto"
    assert gen_piano.classify("NON approvato") == "non_approvato"
    assert gen_piano.STATE_LABELS["passato_progetto"] == "Passato al progetto"


def test_state_is_not_unknown():
    items = [it for sec in gen_piano.parse(LISTA)["sections"] for it in sec["items"]]
    assert {it["id"]: it["stato"] for it in items}["A.4"] == "passato_progetto"


def test_piano_dei_piani_counts_it_closed():
    assert gen_piani.closed({"stato": "passato_progetto", "stato_testo": "passato al progetto"})


def test_short_view_hides_it():
    out = vista_corta.vista(LISTA)
    assert "| A.4 |" not in out and "| A.5 |" in out
    assert "1 punto passato al progetto non mostrato: A.4" in out
