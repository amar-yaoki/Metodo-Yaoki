"""IA.5 (lista METODO): ogni punto provato o verificato dal 13/10 dice chi ha prodotto il lavoro.

Il modello viene da `ia:` (IA esterne) o dai commit del punto (Co-Authored-By, P.12).
Se manca, il Piano avvisa e indica il rimedio: «Punto: <ID>» nei commit di lavoro, o `ia:<modello>`.
Le righe con data prima del 13/10 non fanno scattare l'avviso (righe vecchie, IA.5 vale sulle nuove).
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano  # noqa: E402

LIST = """# ACCETTAZIONE PROVA R01

## Fase C

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| C.1 | vecchio senza commit | bug | verificato | 12/10 | criterio · pilota:12/10 | |
| C.2 | nuovo senza commit | bug | provato | 13/10 | criterio | |
| C.3 | nuovo con commit | bug | provato | 14/10 | criterio | |
| C.4 | nuovo esterno | bug | provato | 14/10 | criterio · ia:deepseek-v4 | |
| C.5 | nuovo da fare | bug | da fare | 14/10 | criterio | |
"""

TODAY = date(2026, 10, 20)


def prepared() -> dict:
    data = gen_piano.parse(LIST)
    commits = [{"sha": "abc1234", "when": gen_piano.datetime(2026, 10, 14, 10, 0), "subject": "fix: something",
                "msg": "fix: something\n\nPunto: C.3\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"}]
    gen_piano.work_log(data, commits)
    gen_piano.check_authorship(data, TODAY)
    return data


def test_only_new_done_items_without_author_are_flagged():
    data = prepared()
    flagged = [it["id"] for s in data["sections"] for it in s["items"] if it.get("senza_chi")]
    assert flagged == ["C.2"]


def test_warning_says_the_remedy():
    w = [x for x in gen_piano.warnings(prepared()) if x.startswith("C.2") and "chi ha lavorato" in x]
    assert len(w) == 1
    assert "chi ha lavorato" in w[0] and "Punto: C.2" in w[0] and "ia:" in w[0]


def test_start_date_is_13_october():
    assert gen_piano.IA5_SINCE == date(2026, 10, 13)
