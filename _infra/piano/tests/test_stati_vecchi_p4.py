"""P.4 (lista METODO): il Piano avvisa per `in lavorazione` da più di 3 giorni e `provato` da più di 7 senza verifica."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

LIST = """# ACCETTAZIONE TEST R01

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| T.1 | in lavorazione da 4 giorni | processo | in lavorazione | 11/10 | criterio | |
| T.2 | in lavorazione da 3 giorni: ancora nei tempi | processo | in lavorazione | 12/10 | criterio | |
| T.3 | provato da 8 giorni | processo | provato | 07/10 | criterio | |
| T.4 | provato da 7 giorni: ancora nei tempi | processo | provato | 08/10 | criterio | |
| T.5 | verificato vecchio: va bene | processo | verificato | 01/09 | pilota:01/09 | |
| T.6 | da fare vecchio: non è uno stato in corso | processo | da fare | 01/09 | — | |
| T.7 | data illeggibile: nessun avviso inventato | processo | provato | ieri | criterio | |
"""


def test_old_states_are_reported():
    data = g.parse(LIST)
    g.check_staleness(data, date(2026, 10, 15))
    warns = [w for w in g.warnings(data) if "da " in w and "giorni" in w]
    assert any(w.startswith("T.1:") and "4 giorni" in w for w in warns)
    assert any(w.startswith("T.3:") and "8 giorni" in w for w in warns)
    assert not any(w.startswith(("T.2:", "T.4:", "T.5:", "T.6:", "T.7:")) for w in warns)


def test_dates_without_year_across_new_year():
    data = g.parse(LIST.replace("| 07/10 |", "| 20/12 |"))
    g.check_staleness(data, date(2027, 1, 5))
    assert any(w.startswith("T.3:") and "16 giorni" in w for w in g.warnings(data))
