"""N.19 parte 2, pezzo 4: i controlli del gruppo B (regole che una macchina del Metodo controlla).

  stati fuori elenco (nucleo:2.1, lavoro:1)   guardia_stati.py
  generati freschi (nucleo:1.3)               controlla_generati.py
  consumo di contesto (nucleo:5.4)            misura_contesto.py
  chiusura con riassunto (nucleo:5.5)         controlla_chiusura.py
  attribuzione IA (collaborazione-ia:7)       controlla_attribuzione.py
  Urgenze, Rotta, Obiettivo (regia:5,7,8)     gen_piano.py
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "_infra" / "piano"))

import controlla_attribuzione  # noqa: E402
import controlla_chiusura  # noqa: E402
import controlla_generati  # noqa: E402
import gen_piano  # noqa: E402
import guardia_stati  # noqa: E402
import misura_contesto  # noqa: E402

OGGI = date(2026, 10, 19)
LIST_HEAD = ("# ACCETTAZIONE X R01\n\n## Fase A\n\n| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n"
             "|---|---|---|---|---|---|---|---|\n")


def git(repo: Path, *a: str, env: dict | None = None) -> None:
    """Run git in repo."""
    subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, env=env)


def init_repo(path: Path) -> Path:
    """An empty git repository."""
    git(path, "init", "-q")
    git(path, "config", "user.email", "t@t")
    git(path, "config", "user.name", "t")
    return path


# ---------- stati fuori elenco: guardia_stati ----------

def stage_list(repo: Path, rows: str) -> None:
    """Write a list with the given rows and stage it."""
    f = repo / "_docs" / "ACCETTAZIONE-X-R01-19_10_2026.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(LIST_HEAD + rows, encoding="utf-8")
    git(repo, "add", "-A")


def test_unknown_state_in_a_new_row_warns(tmp_path):
    repo = init_repo(tmp_path)
    stage_list(repo, "| X.1 | Uno | c | processo | boh | 19/10 | criterio | n |\n")
    d = guardia_stati.check_staged(repo, {"blocco_dal": "2026-12-31"}, OGGI)
    assert d.action == "avvisa" and "X.1" in d.reason and "boh" in d.reason


def test_unknown_state_blocks_after_block_date(tmp_path):
    repo = init_repo(tmp_path)
    stage_list(repo, "| X.1 | Uno | c | processo | boh | 19/10 | criterio | n |\n")
    assert guardia_stati.check_staged(repo, {"blocco_dal": "2026-10-01"}, OGGI).action == "blocca"


def test_known_state_is_allowed(tmp_path):
    repo = init_repo(tmp_path)
    stage_list(repo, "| X.1 | Uno | c | processo | da fare | 19/10 | criterio | n |\n| X.2 | Due | c | processo | provato | 19/10 | criterio | n |\n")
    assert guardia_stati.check_staged(repo, {"blocco_dal": "2026-10-01"}, OGGI).action == "consenti"


def test_old_unknown_state_row_does_not_block(tmp_path):
    repo = init_repo(tmp_path)
    stage_list(repo, "| X.1 | Uno | c | processo | boh | 19/10 | criterio | n |\n")
    git(repo, "commit", "-q", "-m", "init")
    stage_list(repo, "| X.1 | Uno | c | processo | boh | 19/10 | criterio | n |\n| X.2 | Due | c | processo | da fare | 19/10 | criterio | n |\n")
    assert guardia_stati.check_staged(repo, {"blocco_dal": "2026-10-01"}, OGGI).action == "consenti"


# ---------- generati freschi ----------

def test_generated_all_fresh(monkeypatch):
    monkeypatch.setattr(controlla_generati, "manuale_vecchio", lambda root: False)
    monkeypatch.setattr(controlla_generati, "STATUS", [lambda root: [{"repo": "a", "stato": "fresca"}]])
    assert controlla_generati.problemi(Path(".")) == []


def test_generated_old_or_missing(monkeypatch):
    monkeypatch.setattr(controlla_generati, "manuale_vecchio", lambda root: False)
    monkeypatch.setattr(controlla_generati, "STATUS", [
        lambda root: [{"repo": "a", "stato": "vecchia"}], lambda root: [{"repo": "b", "modulo": "m", "stato": "mancante"}]])
    out = controlla_generati.problemi(Path("."))
    assert len(out) == 2 and "vecchia" in out[0] and "mancante" in out[1]


def test_manual_not_fresh(tmp_path):
    out = tmp_path / "_docs" / "manuale"
    out.mkdir(parents=True)
    (out / "METODO-YAOKI.tex").write_text("vecchio", encoding="utf-8")
    assert controlla_generati.manuale_vecchio(tmp_path, lambda root: "nuovo") is True
    (out / "METODO-YAOKI.tex").write_text("nuovo", encoding="utf-8")
    assert controlla_generati.manuale_vecchio(tmp_path, lambda root: "nuovo") is False


def test_generated_real_root_runs():
    assert isinstance(controlla_generati.problemi(controlla_generati.ROOT), list)


# ---------- consumo di contesto ----------

CONFIG = {"finestra_token": 200000, "soglia_percento": 50}


def test_profile_over_threshold_fails():
    result = {"profili": {"sempre": {"stima_token": 90000}, "regia": {"stima_token": 120000}}}
    out = misura_contesto.sopra_soglia(result, CONFIG)
    assert len(out) == 1 and "regia" in out[0] and "60" in out[0]


def test_profiles_under_threshold_pass():
    assert misura_contesto.sopra_soglia({"profili": {"sempre": {"stima_token": 90000}}}, CONFIG) == []


def test_session_usage_over_threshold_fails():
    result = {"profili": {}}
    assert misura_contesto.sopra_soglia(result, CONFIG, usato=110000) != []
    assert misura_contesto.sopra_soglia(result, CONFIG, usato=100000) == []


def test_config_has_threshold():
    cfg = misura_contesto.load_config(misura_contesto.CONFIG)
    assert cfg["soglia_percento"] == 50 and cfg["finestra_token"] > 0


def test_main_controlla_exit_code(tmp_path, capsys):
    cfg = tmp_path / "c.json"
    cfg.write_text(json.dumps({"car_per_token": 1, "lista": "l.md", "profili": {"sempre": {"ingressi": ["CLAUDE.md"]}},
                               "finestra_token": 100, "soglia_percento": 50}), encoding="utf-8")
    (tmp_path / "CLAUDE.md").write_text("x" * 80, encoding="utf-8")
    assert misura_contesto.main(["--radice", str(tmp_path), "--config", str(cfg), "--controlla"]) == 1
    assert misura_contesto.main(["--radice", str(tmp_path), "--config", str(cfg)]) == 0


# ---------- chiusura con riassunto ----------

def commit(repo: Path, msg: str, day: str) -> None:
    """An empty commit with the given message and date."""
    env = {**__import__("os").environ, "GIT_AUTHOR_DATE": f"{day}T10:00:00", "GIT_COMMITTER_DATE": f"{day}T10:00:00"}
    git(repo, "commit", "-q", "--allow-empty", "-m", msg, env=env)


def test_regia_commit_without_summary(tmp_path):
    repo = init_repo(tmp_path)
    commit(repo, "Regia: metodo — qualcosa", "2026-10-19")
    out = controlla_chiusura.problemi(repo, "2026-10-01")
    assert out == ["2026-10-19"]


def test_regia_commit_with_summary(tmp_path):
    repo = init_repo(tmp_path)
    commit(repo, "Regia: metodo — qualcosa", "2026-10-19")
    d = repo / "_backup-claude-memory" / "sessioni"
    d.mkdir(parents=True)
    (d / "SESSIONE-2026-10-19-metodo-regia-10.md").write_text("x", encoding="utf-8")
    assert controlla_chiusura.problemi(repo, "2026-10-01") == []


def test_other_commits_and_old_days_do_not_count(tmp_path):
    repo = init_repo(tmp_path)
    commit(repo, "Metodo: G.1 qualcosa", "2026-10-19")
    commit(repo, "Regia: metodo — vecchio", "2026-09-01")
    assert controlla_chiusura.problemi(repo, "2026-10-01") == []


def test_summary_of_another_day_is_not_enough(tmp_path):
    repo = init_repo(tmp_path)
    commit(repo, "Regia: Prodotto — x", "2026-10-19")
    d = repo / "_backup-claude-memory" / "sessioni"
    d.mkdir(parents=True)
    (d / "SESSIONE-2026-10-18-prodotto-regia-9.md").write_text("x", encoding="utf-8")
    assert controlla_chiusura.problemi(repo, "2026-10-01") == ["2026-10-19"]


# ---------- attribuzione IA ----------

def fake_metodo(tmp_path: Path, prove: str) -> Path:
    """A root with a Metodo list (point D.1 with the given prove) and a delivery note for D.1."""
    (tmp_path / "_docs").mkdir()
    (tmp_path / "_docs" / "ACCETTAZIONE-METODO-R01-11_10_2026.md").write_text(
        LIST_HEAD + f"| D.1 | Manuale | c | processo | provato | 19/10 | {prove} | n |\n", encoding="utf-8")
    (tmp_path / "_interchange").mkdir()
    (tmp_path / "_interchange" / "CONSEGNA-METODO-D.1-deepseek-v4.1-flash.md").write_text("x", encoding="utf-8")
    return tmp_path


def test_delivery_without_ia_tag(tmp_path):
    root = fake_metodo(tmp_path, "criterio · rosso-prima")
    out = controlla_attribuzione.problemi(root)
    assert len(out) == 1 and "D.1" in out[0]


def test_delivery_with_ia_tag(tmp_path):
    root = fake_metodo(tmp_path, "criterio · ia:deepseek-v4.1-flash")
    assert controlla_attribuzione.problemi(root) == []


def test_delivery_of_unknown_list_is_skipped(tmp_path):
    root = fake_metodo(tmp_path, "criterio")
    (root / "_interchange" / "CONSEGNA-ALFA-O.13-deepseek-v4.1-flash.md").write_text("x", encoding="utf-8")
    out = controlla_attribuzione.problemi(root)
    assert all("ALFA" not in p for p in out)


# ---------- gen_piano: Urgenze, Rotta, Obiettivo ----------

def section(title: str, scorecard: list | None = None) -> dict:
    """A parsed section with no items."""
    return {"title": title, "notes": [], "items": [], "bullets": [], "scorecard": scorecard or []}


def full_sections(measured: str = "(misurato l'11/10)") -> list[dict]:
    """The three sections the rules ask for."""
    card = [{"area": "Codice", "oggi": "6", "obiettivo": "8", "come si misura": "misura"}]
    return [section(f"Obiettivo 8+ — voto per area {measured}", card), section("Rotta — ordine di lavoro"), section("Urgenze")]


def only_regia(data: dict) -> list[str]:
    """The warnings about the sections of the Regia."""
    return [w for w in gen_piano.warnings(data, OGGI) if "Urgenze" in w or "Rotta" in w or "Obiettivo" in w]


def test_all_sections_present_no_warning():
    assert only_regia({"sections": full_sections()}) == []


def test_missing_urgenze():
    data = {"sections": [s for s in full_sections() if not s["title"].startswith("Urgenze")]}
    out = only_regia(data)
    assert len(out) == 1 and "Urgenze" in out[0]


def test_missing_rotta():
    data = {"sections": [s for s in full_sections() if not s["title"].startswith("Rotta")]}
    out = only_regia(data)
    assert len(out) == 1 and "Rotta" in out[0]


def test_obiettivo_measure_too_old():
    out = only_regia({"sections": full_sections("(misurato il 10/09)")})
    assert len(out) == 1 and "Obiettivo" in out[0]


def test_obiettivo_measure_dated_inside_the_table_counts():
    secs = full_sections("(senza data)")
    secs[0]["scorecard"][0]["come si misura"] = "19/10: 5 punti"
    assert only_regia({"sections": secs}) == []


def test_obiettivo_missing():
    data = {"sections": [s for s in full_sections() if not s["scorecard"]]}
    out = only_regia(data)
    assert len(out) == 1 and "Obiettivo" in out[0]


def test_year_wraps():
    secs = full_sections("(misurato il 28/12)")
    assert [w for w in gen_piano.warnings({"sections": secs}, date(2027, 1, 5)) if "Obiettivo" in w] == []
