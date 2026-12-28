"""P.2 (lista METODO): il Piano segna ogni `ci:` non verde o girato su un commit diverso da quello della riga."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

LIST = """# ACCETTAZIONE TEST R01

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| T.1 | CI verde sullo stesso commit | processo | provato | 11/10 | ci:100 · commit:ddaca4e | |
| T.2 | CI verde ma su un altro commit (caso reale del 09/10) | processo | provato | 11/10 | ci:101 · commit:dcd7264 | |
| T.3 | CI rossa | processo | provato | 11/10 | ci:102 · commit:abc1234 | |
| T.4 | CI che non si riesce a leggere | processo | provato | 11/10 | ci:103 · commit:abc1234 | |
| T.5 | CI senza commit nella riga | processo | provato | 11/10 | ci:100 | |
| T.6 | Commit del repo documentale non conta per la CI del codice | processo | provato | 11/10 | ci:100 · commit:docs@ddaca4e | |
"""

RUNS = {
    "100": {"conclusion": "success", "headSha": "ddaca4e0123456789"},
    "101": {"conclusion": "success", "headSha": "ddaca4e0123456789"},
    "102": {"conclusion": "failure", "headSha": "abc1234ffff"},
}


def fake_fetch(run_id):
    """Stand-in for `gh run view`: None means not readable (no network, unknown run)."""
    return RUNS.get(run_id)


def test_ci_tags_must_be_green_and_on_the_declared_commit():
    data = g.parse(LIST)
    g.verify_ci(data, fake_fetch)
    items = {i["id"]: i for s in data["sections"] for i in s["items"]}

    def ci(item_id):
        return next(v for v in items[item_id]["verifiche"] if v["tag"].startswith("ci:"))

    assert ci("T.1")["ok"] is True
    assert ci("T.2")["ok"] is False and "ddaca4e" in ci("T.2")["msg"]
    assert ci("T.3")["ok"] is False and "failure" in ci("T.3")["msg"]
    assert ci("T.4")["ok"] is None
    assert ci("T.5")["ok"] is None
    assert ci("T.6")["ok"] is None

    warns = g.warnings(data)
    assert any(w.startswith("T.2: PROVA FALSA ci:101") for w in warns)
    assert any(w.startswith("T.3: PROVA FALSA ci:102") for w in warns)
    assert not any(w.startswith("T.1:") for w in warns)


def test_ci_checks_add_to_commit_checks(tmp_path):
    data = g.parse(LIST)
    g.verify_commits(data, {"app": tmp_path / "x", "docs": tmp_path / "y"})
    g.verify_ci(data, fake_fetch)
    item = data["sections"][0]["items"][0]
    assert [v["tag"].split(":")[0] for v in item["verifiche"]] == ["commit", "ci"]
