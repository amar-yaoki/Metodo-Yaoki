"""N.19 parte 2, pezzo 5: le sette regole del gruppo C che chiedono qualcosa ai progetti (`regole_progetti.py`)."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "_infra" / "piano"))

import controlla_regole  # noqa: E402
import regole_progetti as rp  # noqa: E402

IDS = ["N19.giro-pulito", "N19.cartelle", "N19.manuale", "N19.anteprima", "N19.smoke", "N19.limiti", "N19.axe"]


def repo(tmp_path: Path) -> Path:
    """An empty project repository: <tmp>/PJ-x/app."""
    r = tmp_path / "PJ-x" / "app"
    r.mkdir(parents=True)
    return r


def write(f: Path, text: str) -> None:
    """Write a file, creating its folder."""
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")


def check(rid: str, r: Path) -> str | None:
    """Run the check of one rule."""
    return next(x for x in rp.REGOLE if x["id"] == rid)["controllo"](r, rp.ROOT)


def test_all_seven_rules_are_registered():
    assert [x["id"] for x in rp.REGOLE if x["id"] in IDS] == IDS


def test_new_rules_follow_the_state_of_n19():
    assert all(x.get("punto") == "N.19" for x in rp.REGOLE if x["id"] in IDS)


# ---- permesso del giro pulito ----

def test_giro_pulito_permission_missing(tmp_path):
    r = repo(tmp_path)
    write(r / ".claude" / "settings.json", json.dumps({"permissions": {"allow": ["Bash(git status:*)"]}}))
    assert "giro pulito" in check("N19.giro-pulito", r)


def test_giro_pulito_no_settings_at_all(tmp_path):
    assert check("N19.giro-pulito", repo(tmp_path)) is not None


def test_giro_pulito_permission_in_settings(tmp_path):
    r = repo(tmp_path)
    write(r / ".claude" / "settings.json", json.dumps({"permissions": {"allow": ["Bash(py deploy/giro_pulito.py:*)"]}}))
    assert check("N19.giro-pulito", r) is None


def test_giro_pulito_permission_in_local_settings(tmp_path):
    r = repo(tmp_path)
    write(r / ".claude" / "settings.local.json", json.dumps({"permissions": {"allow": ["Bash(py deploy/giro_pulito.py:*)"]}}))
    assert check("N19.giro-pulito", r) is None


def test_giro_pulito_in_deny_does_not_count(tmp_path):
    r = repo(tmp_path)
    write(r / ".claude" / "settings.json", json.dumps({"permissions": {"deny": ["Bash(py deploy/giro_pulito.py:*)"]}}))
    assert check("N19.giro-pulito", r) is not None


# ---- cartelle e CLAUDE.md ----

def test_cartelle_all_missing(tmp_path):
    assert check("N19.cartelle", repo(tmp_path)) is not None


def test_cartelle_complete(tmp_path):
    r = repo(tmp_path)
    write(r.parent / "CLAUDE.md", "@app/AGENTS.md\n")
    write(r / "AGENTS.md", "x\n")
    write(r.parent / "docs" / "internal" / "ACCETTAZIONE-X-R01-19_10_2026.md", "# L\n")
    write(r.parent / "docs" / "progettuali" / "PIANO-x.html", "<html>")
    assert check("N19.cartelle", r) is None


def test_cartelle_claude_md_without_import(tmp_path):
    r = repo(tmp_path)
    write(r.parent / "CLAUDE.md", "# Solo testo\n")
    write(r.parent / "docs" / "internal" / "ACCETTAZIONE-X-R01-19_10_2026.md", "# L\n")
    write(r.parent / "docs" / "progettuali" / "PIANO-x.html", "<html>")
    assert "AGENTS.md" in check("N19.cartelle", r)


def test_cartelle_claude_md_in_repo_is_fine(tmp_path):
    r = repo(tmp_path)
    write(r / "CLAUDE.md", "@AGENTS.md\n")
    write(r / "AGENTS.md", "x\n")
    write(r.parent / "docs" / "internal" / "ACCETTAZIONE-X-R01-19_10_2026.md", "# L\n")
    write(r.parent / "docs" / "progettuali" / "PIANO-x.html", "<html>")
    assert check("N19.cartelle", r) is None


# ---- manuale tecnico ----

def test_manuale_not_required_for_small_projects(tmp_path):
    assert check("N19.manuale", repo(tmp_path)) is None


def test_manuale_required_for_big_projects(tmp_path):
    r = repo(tmp_path)
    write(r / ".metodo" / "impostazioni.json", json.dumps({"grande": True}))
    assert "Manuale" in check("N19.manuale", r)
    write(r / "docs" / "manuale" / "MANUALE-TECNICO-X.tex", "\\documentclass{article}")
    assert check("N19.manuale", r) is None


# ---- anteprima locale ----

def test_anteprima_missing_and_present(tmp_path):
    r = repo(tmp_path)
    assert check("N19.anteprima", r) is not None
    write(r / ".claude" / "launch.json", json.dumps({"configurations": []}))
    assert check("N19.anteprima", r) is not None
    write(r / ".claude" / "launch.json", json.dumps({"configurations": [{"name": "app", "port": 8000}]}))
    assert check("N19.anteprima", r) is None


# ---- smoke check ----

def test_smoke_script_missing(tmp_path):
    assert check("N19.smoke", repo(tmp_path)) is not None


def test_smoke_script_not_called_by_deploy(tmp_path):
    r = repo(tmp_path)
    write(r / "deploy" / "smoke.sh", "curl -f x")
    write(r / "deploy" / "deploy.sh", "rsync")
    assert "chiamato" in check("N19.smoke", r)


def test_smoke_script_called_by_deploy(tmp_path):
    r = repo(tmp_path)
    write(r / "deploy" / "smoke.sh", "curl -f x")
    write(r / "deploy" / "deploy.sh", "rsync\nbash deploy/smoke.sh\n")
    assert check("N19.smoke", r) is None


# ---- limiti di risorse ----

COMPOSE_OK = """services:
  api:
    image: x
    # 4 worker ≈ 420 MB a riposo
    mem_limit: 512m
  db:
    image: y
    # indici in memoria
    deploy:
      resources:
        limits:
          memory: 1g
"""
COMPOSE_NO_LIMIT = "services:\n  api:\n    image: x\n"
COMPOSE_NO_COMMENT = "services:\n  api:\n    image: x\n    mem_limit: 512m\n"


def test_limiti_no_compose_is_not_applicable(tmp_path):
    assert check("N19.limiti", repo(tmp_path)) is None


def test_limiti_ok(tmp_path):
    r = repo(tmp_path)
    write(r / "docker-compose.yml", COMPOSE_OK)
    assert check("N19.limiti", r) is None


def test_limiti_service_without_limit(tmp_path):
    r = repo(tmp_path)
    write(r / "docker-compose.yml", COMPOSE_NO_LIMIT)
    assert "api" in check("N19.limiti", r)


def test_limiti_without_comment(tmp_path):
    r = repo(tmp_path)
    write(r / "docker-compose.yml", COMPOSE_NO_COMMENT)
    assert "commento" in check("N19.limiti", r)


# ---- accessibilità ----

def test_axe_missing_and_present(tmp_path):
    r = repo(tmp_path)
    write(r / "e2e" / "login.spec.mjs", "test('x', () => {})")
    assert check("N19.axe", r) is not None
    write(r / "e2e" / "a11y.spec.mjs", "import AxeBuilder from '@axe-core/playwright'")
    assert check("N19.axe", r) is None


def test_axe_ignores_node_modules(tmp_path):
    r = repo(tmp_path)
    write(r / "node_modules" / "p" / "x.mjs", "axe-core")
    assert check("N19.axe", r) is not None


# ---- registro ----

def test_registry_group_c_points_to_these_rules():
    by_id = {e["id"]: e for e in controlla_regole.load_registry()}
    wanted = {"nuovo-progetto:2": "N19.cartelle", "documentazione:2": "N19.manuale", "lavoro:4": "N19.anteprima",
              "operazioni:2": "N19.smoke", "operazioni:4": "N19.limiti", "ux:6": "N19.axe"}
    for rid, rule in wanted.items():
        assert by_id[rid]["riscontro"] == "progetto" and rule in by_id[rid]["regola_progetto"], rid
