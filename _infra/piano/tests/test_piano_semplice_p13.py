"""P.13 (lista METODO): Piano semplice per il pilota.

In cima «Ti serve decidere» e «Attendono la tua verifica»; 5 gruppi di stati visibili; tabella dei
voti, «Chi ha lavorato» e avvisi chiusi in accordion; pagina «Prove» con l'esito delle prove del pilota.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "metodo"))
import gen_piano  # noqa: E402
import prove_pilota  # noqa: E402

LIST = """# ACCETTAZIONE PROVA R01

## Fase D

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| D.1 | scegliere il fornitore | decisione | da approvare | 12/10 | criterio | |
| D.2 | già deciso | decisione | verificato | 12/10 | criterio · pilota:12/10 | |
| D.3 | dipende dal prezzo | feature | dipende da una decisione | 12/10 | criterio | |
| C.1 | import | feature | da approvare | 12/10 | criterio | |
"""


def test_decisions_are_open_decision_items_and_dependent_ones():
    data = gen_piano.parse(LIST)
    assert gen_piano.decisions(data) == ["D.1", "D.3"]


def test_page_puts_amar_actions_first_and_folds_details():
    page = gen_piano.TEMPLATE.read_text(encoding="utf-8")
    assert page.index('id="decide"') < page.index('id="attention"') < page.index('aria-label="Riepilogo"')
    for label in ("Da decidere", "Da fare", "In corso", "Da verificare", "Fatto"):
        assert f'label: "{label}"' in page, label
    assert page.count('class="acc"') >= 3  # voti, chi ha lavorato, avvisi


def test_proofs_page_shows_each_result(tmp_path):
    ok = tmp_path / "prova_ok.py"
    ok.write_text('print("1. caso")\nprint("ESITO: funziona")\n', encoding="utf-8")
    bad = tmp_path / "prova_ko.py"
    bad.write_text('import sys\nprint("ESITO: NON funziona")\nsys.exit(1)\n', encoding="utf-8")
    results = prove_pilota.run([("X.1", ok), ("X.2", bad)])
    assert [(r["punto"], r["ok"], r["esito"]) for r in results] == [("X.1", True, "ESITO: funziona"), ("X.2", False, "ESITO: NON funziona")]
    page = prove_pilota.render(results, "12/10/2026 18:00")
    assert "X.1" in page and "✓" in page and "✗" in page and "<meta charset=\"utf-8\">" in page
