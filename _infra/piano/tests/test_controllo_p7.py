"""P.7 (lista METODO): per i tipi configurazione e operazioni il Piano accetta `controllo:<percorso>` al posto di `test:`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

LIST = """# ACCETTAZIONE TEST R01

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| T.1 | configurazione con controllo esistente | configurazione | provato | 11/10 | controllo:deploy/check_gmail.sh | |
| T.2 | operazioni con controllo inesistente | operazioni | provato | 11/10 | controllo:deploy/inventato.sh | |
| T.3 | configurazione senza test né controllo | configurazione | provato | 11/10 | criterio | |
| T.4 | bug con solo controllo: non basta | bug | provato | 11/10 | controllo:deploy/check_gmail.sh | |
"""


def make_app(tmp_path: Path) -> Path:
    """A fake project 'app' folder with one automatic check script."""
    app = tmp_path / "app"
    (app / "deploy").mkdir(parents=True)
    (app / "deploy" / "check_gmail.sh").write_text("", encoding="utf-8")
    return app


def test_controllo_replaces_test_only_for_configuration_and_operations(tmp_path):
    data = g.parse(LIST)
    g.verify_tests(data, make_app(tmp_path))
    items = {i["id"]: i for s in data["sections"] for i in s["items"]}
    assert items["T.1"]["verifiche"][0]["ok"] is True
    assert items["T.2"]["verifiche"][0]["ok"] is False

    warns = g.warnings(data)
    assert not any(w.startswith("T.1:") for w in warns)
    assert any(w.startswith("T.2: PROVA FALSA controllo:") for w in warns)
    assert any(w.startswith("T.3:") and "controllo:" in w for w in warns)
    assert any(w.startswith("T.4:") and "senza test" in w for w in warns)


def test_controllo_counts_as_automatic_evidence(tmp_path):
    data = g.parse(LIST)
    item = data["sections"][0]["items"][0]
    auto = next(e for e in item["affidabilita"]["prove"] if e["key"] == "test")
    assert auto["ok"] is True
