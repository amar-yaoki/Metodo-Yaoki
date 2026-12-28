"""G.26 e G.27 (lista METODO): tipo di giro (leggero/completo) e blocco del sistema.

`tipo_giro.py` decide dai file cambiati rispetto al ramo principale e da `.metodo/giro.json`;
verifica il rapporto del giro per il deploy; riconosce i blocchi di Windows (Smart App Control).
"""
import pytest
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "piano"))

import tipo_giro as tg  # noqa: E402
import regole_progetti as rp  # noqa: E402

CONFIG = {"documenti": ["docs/", ".claude/skills/"]}


def git(repo, *args):
    """Run git in the fake repository."""
    r = subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return r.stdout


def write(repo, files):
    """Write files (None = delete) into the fake repository."""
    for name, text in files.items():
        f = repo / name
        if text is None:
            f.unlink()
        else:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text, encoding="utf-8")


def make(tmp_path, changes, config=CONFIG):
    """Fake repository: branch main with a base commit, then a branch with `changes` committed."""
    git(tmp_path, "init", "-q", "-b", "main")
    base = {"docs/a.md": "1", "app/x.py": "1", "app/y.py": "1"}
    if config is not None:
        base[".metodo/giro.json"] = json.dumps(config)
    write(tmp_path, base)
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "base")
    git(tmp_path, "checkout", "-q", "-b", "lavoro")
    write(tmp_path, changes)
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "--allow-empty", "-m", "lavoro")
    return tmp_path


def test_only_documents_is_light(tmp_path):
    r = tg.decide(make(tmp_path, {"docs/a.md": "2", ".claude/skills/m/SKILL.md": "n"}), "main")
    assert r["tipo"] == "leggero" and r["file"] == [".claude/skills/m/SKILL.md", "docs/a.md"]


def test_new_code_file_is_full(tmp_path):
    assert tg.decide(make(tmp_path, {"app/nuovo.py": "1"}), "main")["tipo"] == "completo"


def test_documents_plus_outside_is_full(tmp_path):
    assert tg.decide(make(tmp_path, {"docs/a.md": "2", "app/x.py": "2"}), "main")["tipo"] == "completo"


def test_deleted_file_outside_list_is_full(tmp_path):
    assert tg.decide(make(tmp_path, {"app/y.py": None}), "main")["tipo"] == "completo"


def test_no_changes_is_full(tmp_path):
    assert tg.decide(make(tmp_path, {}), "main")["tipo"] == "completo"


def test_without_config_is_full_with_reason(tmp_path):
    r = tg.decide(make(tmp_path, {"docs/a.md": "2"}, config=None), "main")
    assert r["tipo"] == "completo" and "nessun elenco di documenti" in r["motivo"]


def test_changing_the_list_is_full(tmp_path):
    r = tg.decide(make(tmp_path, {".metodo/giro.json": json.dumps({"documenti": ["/"]})}), "main")
    assert r["tipo"] == "completo"


def test_uncommitted_code_is_full(tmp_path):
    repo = make(tmp_path, {"docs/a.md": "2"})
    write(repo, {"app/nuovo.py": "1"})
    assert tg.decide(repo, "main")["tipo"] == "completo"


def test_cli_codes(tmp_path, capsys):
    repo = make(tmp_path, {"docs/a.md": "2"})
    assert tg.main([str(repo), "--base", "main"]) == 0
    assert capsys.readouterr().out.startswith("leggero:")
    assert tg.main([str(repo), "--base", "main", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["tipo"] == "leggero"
    assert tg.main([str(repo), "--base", "inesistente"]) == 2
    assert tg.main([str(tmp_path / "no")]) == 2


def report(tmp_path, **rows):
    """A report file with `key: value` rows."""
    f = tmp_path / "rapporto.txt"
    f.write_text("\n".join(f"{k}: {v}" for k, v in rows.items()) + "\n", encoding="utf-8")
    return f


def test_deploy_accepts_only_full_green_on_exact_commit(tmp_path):
    sha = "a" * 40
    assert tg.check_report(report(tmp_path, tipo="completo", esito="VERDE", commit=sha), sha) == (0, "ok")
    assert tg.check_report(report(tmp_path, tipo="leggero", esito="VERDE", commit=sha), sha)[0] == 3
    assert tg.check_report(report(tmp_path, tipo="completo", esito="VERDE", commit="b" * 40), sha)[0] == 3
    assert tg.check_report(report(tmp_path, tipo="completo", esito="ROSSO", commit=sha), sha)[0] == 3
    assert tg.check_report(report(tmp_path, esito="VERDE", commit=sha), sha)[0] == 0  # senza «tipo:» = completo
    assert tg.main(["--verifica-rapporto", str(report(tmp_path, tipo="leggero", esito="VERDE", commit=sha)),
                    "--commit", sha]) == 3
    assert tg.main(["--verifica-rapporto", str(tmp_path / "manca.txt"), "--commit", sha]) == 3


def test_system_block_is_recognised(tmp_path, capsys):
    for text in ("Un criterio di controllo dell'applicazione ha bloccato il file",
                 "An Application Control policy has blocked this file"):
        msg = tg.system_block(f"pytest\nOSError: {text}: python.exe\n")
        assert msg.startswith("ROSSO per l'ambiente, non per il codice")
        assert "Smart App Control" in msg and "Microsoft-Windows-CodeIntegrity/Operational" in msg
        assert "Controllo app e browser" in msg
    assert tg.system_block("AssertionError: 1 != 2") is None
    log = tmp_path / "log.txt"
    log.write_text("An Application Control policy has blocked this file", encoding="utf-8")
    assert tg.main(["--ambiente", str(log)]) == 0
    assert capsys.readouterr().out.startswith("ROSSO per l'ambiente")
    log.write_text("errore normale", encoding="utf-8")
    assert tg.main(["--ambiente", str(log)]) == 0
    assert capsys.readouterr().out == ""


def test_copies_fresh_old_missing(tmp_path):
    (tmp_path / "PJ-x" / "app" / ".git").mkdir(parents=True)
    assert tg.copies_status(tmp_path) == [{"repo": "PJ-x/app", "stato": "mancante"}]
    tg.write_copies(tmp_path)
    assert tg.copies_status(tmp_path) == [{"repo": "PJ-x/app", "stato": "fresca"}]
    copy = tmp_path / "PJ-x" / "app" / ".metodo" / "tipo_giro.py"
    copy.write_text(copy.read_text(encoding="utf-8") + "# a mano\n", encoding="utf-8")
    assert tg.copies_status(tmp_path)[0]["stato"] == "vecchia"


def test_copy_goes_through_g24(tmp_path):
    (tmp_path / "PJ-x" / "app" / ".git").mkdir(parents=True)
    assert tg.write_copies(tmp_path, source="def pubblica():\n    pass\n") == []
    assert tg.copies_status(tmp_path)[0]["stato"] == "mancante"


def test_g23_rule_g26(tmp_path):
    if not (HERE.parents[1] / "_docs/ACCETTAZIONE-METODO-R01-11_10_2026.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/ACCETTAZIONE-METODO-R01-11_10_2026.md")
    repo = tmp_path / "PJ-x" / "app"
    repo.mkdir(parents=True)
    assert "manca" in rp.check_g26(repo)
    (repo / ".metodo").mkdir()
    (repo / ".metodo" / "tipo_giro.py").write_text(tg.HEADER + Path(tg.__file__).read_text(encoding="utf-8"), encoding="utf-8")
    assert "giro.json" in rp.check_g26(repo)
    (repo / ".metodo" / "giro.json").write_text("{}", encoding="utf-8")
    assert rp.check_g26(repo) is None
    assert "G.26" in [r["id"] for r in rp.REGOLE]
    # repository senza la copia: G.26 compare tra le mancanti (la riga G.26 della lista è provato/verificato)
    (tmp_path / "vuoto").mkdir()
    assert "G.26" in [m["id"] for m in rp.mancanti(tmp_path / "vuoto", rp.ROOT)]
