"""P.1 (lista METODO): il Piano segna ogni `commit:` che non esiste né nel repo del codice né in quello documentale."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano as g  # noqa: E402

LIST = """# ACCETTAZIONE TEST R01

## Fase T

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| T.1 | commit nel codice | processo | provato | 11/10 | commit:{app} | |
| T.2 | commit inventato | processo | provato | 11/10 | commit:deadbee | |
| T.3 | commit nel repo documentale senza prefisso | processo | provato | 11/10 | commit:{docs} | |
| T.4 | commit nel repo documentale con prefisso | processo | provato | 11/10 | commit:docs@{docs} | |
| T.5 | prefisso docs ma il commit è nel codice | processo | provato | 11/10 | commit:docs@{app} | |
"""


def make_repo(path: Path) -> str:
    """Create a git repo with one commit; return its short hash."""
    path.mkdir()
    run = lambda *a: subprocess.run(["git", "-C", str(path), *a], check=True, capture_output=True, text=True)
    run("init", "-q")
    # Content unique per repo: two identical commits made in the same second would share the hash.
    (path / "f.txt").write_text(path.name, encoding="utf-8")
    run("add", "f.txt")
    run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--no-gpg-sign", "-m", "c")
    return run("rev-parse", "--short", "HEAD").stdout.strip()


def test_commit_tags_are_checked_in_both_repos(tmp_path):
    app, docs = tmp_path / "app", tmp_path / "docs"
    h_app, h_docs = make_repo(app), make_repo(docs)
    data = g.parse(LIST.format(app=h_app, docs=h_docs))
    g.verify_commits(data, {"app": app, "docs": docs})
    items = {i["id"]: i for s in data["sections"] for i in s["items"]}

    def check(item_id):
        return items[item_id]["verifiche"][0]

    assert check("T.1")["ok"] is True and check("T.1")["dove"] == "app"
    assert check("T.2")["ok"] is False
    assert check("T.3")["ok"] is True and check("T.3")["dove"] == "docs"
    assert check("T.4")["ok"] is True and check("T.4")["dove"] == "docs"
    assert check("T.5")["ok"] is False  # declared docs@, not there

    warns = g.warnings(data)
    assert any(w.startswith("T.2:") and "deadbee" in w for w in warns)
    assert any(w.startswith("T.5:") for w in warns)
    assert not any(w.startswith(("T.1:", "T.3:", "T.4:")) for w in warns)


def test_missing_repository_is_not_verified_never_ok(tmp_path):
    data = g.parse(LIST.format(app="abc1234", docs="abc1234"))
    g.verify_commits(data, {"app": tmp_path / "nope", "docs": tmp_path / "nope2"})
    item = data["sections"][0]["items"][0]
    assert item["verifiche"][0]["ok"] is None
    assert any("non verificabile" in w for w in g.warnings(data))
