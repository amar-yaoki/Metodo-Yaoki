"""P.3 (lista METODO): il Piano avvisa per `test:` inesistente e per `provato` senza test (salvo tipo processo/documentazione)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

LIST = """# ACCETTAZIONE TEST R01

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| T.1 | percorso relativo ad app/ | bug | provato | 11/10 | test:frontend/e2e/t1_*.spec.mjs | |
| T.2 | percorso relativo a una sottocartella (backend) | bug | provato | 11/10 | test:tests/test_x.py | |
| T.3 | test che non esiste | bug | provato | 11/10 | test:tests/test_inventato.py | |
| T.4 | testo libero, non un percorso | sicurezza | provato | 11/10 | test:18 test sullo schema OpenAPI | |
| T.5 | bug provato senza test | bug | provato | 11/10 | commit:abc1234 | |
| T.6 | processo provato senza test: va bene | processo | provato | 11/10 | criterio | |
| T.7 | documentazione provata senza test: va bene | documentazione | provato | 11/10 | criterio | |
| T.8 | da fare senza test: va bene | bug | da fare | 11/10 | — | |
"""


def make_app(tmp_path: Path) -> Path:
    """A fake project 'app' folder with a frontend e2e test and a backend test."""
    app = tmp_path / "app"
    (app / "frontend" / "e2e").mkdir(parents=True)
    (app / "frontend" / "e2e" / "t1_login.spec.mjs").write_text("", encoding="utf-8")
    (app / "backend" / "tests").mkdir(parents=True)
    (app / "backend" / "tests" / "test_x.py").write_text("", encoding="utf-8")
    return app


def test_test_tags_are_checked_and_missing_tests_reported(tmp_path):
    data = g.parse(LIST)
    g.verify_tests(data, make_app(tmp_path))
    items = {i["id"]: i for s in data["sections"] for i in s["items"]}

    def t(item_id):
        return items[item_id]["verifiche"][0]

    assert t("T.1")["ok"] is True
    assert t("T.2")["ok"] is True and "backend" in t("T.2")["msg"]
    assert t("T.3")["ok"] is False
    assert t("T.4")["ok"] is None

    warns = g.warnings(data)
    assert any(w.startswith("T.3: PROVA FALSA test:") for w in warns)
    assert any(w.startswith("T.4:") and "non è un percorso" in w for w in warns)
    assert any(w.startswith("T.5:") and "senza test" in w for w in warns)
    assert not any(w.startswith(("T.1:", "T.2:", "T.6:", "T.7:", "T.8:")) for w in warns)
