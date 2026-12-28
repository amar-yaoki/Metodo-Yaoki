"""N.9 (lista METODO): Supervisore → una Regia per progetto → sessioni di lavoro.

Il modulo regia contiene la regola del Supervisore con i suoi limiti (si apre a richiesta, legge solo il Piano
dei Piani, porta le richieste tra progetti alla Regia giusta come punto «da approvare», non scrive nelle liste,
non apre sessioni) e la convenzione dei nomi delle sessioni. Il nucleo dice dove sta la regola.
Il limite delle sessioni accese è scritto una volta sola, nel nucleo, con la formula per progetto.
"""
import re
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]
REGIA = originali.percorso(ROOT, "_docs/metodo/regia/SKILL.md", "it")
AGENTS = originali.percorso(ROOT, "AGENTS.md", "it")
LIVE = ["AGENTS.md", "CLAUDE.md", "_docs/PROMPT-OPENCODE.md", *sorted(
    str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "_docs" / "metodo").glob("*/SKILL.md"))]


def supervisor_rule() -> str:
    """The text of the Supervisore rule in the regia module, from its heading to the next one."""
    text = REGIA.read_text(encoding="utf-8")
    match = re.search(r"^## Regola \d+ — Supervisore.*?(?=^## |^---)", text, re.S | re.M)
    assert match, "manca la regola «Supervisore» nel modulo regia"
    return match.group(0)


def test_regia_module_stays_short():
    assert len(REGIA.read_text(encoding="utf-8").splitlines()) <= 150


def test_supervisor_limits():
    rule = supervisor_rule()
    assert "a richiesta" in rule
    assert "PIANO-DEI-PIANI.html" in rule and re.search(r"(?i)legge solo il Piano dei Piani", rule)
    assert re.search(r"(?i)alla Regia giusta", rule) and "`da approvare`" in rule
    assert re.search(r"(?i)non scrive nelle liste", rule)
    assert re.search(r"(?i)non apre sessioni", rule)
    assert re.search(r"(?i)non tiene stati", rule)


def test_cross_project_requests_never_written_directly():
    assert re.search(r"(?i)mai scritta direttamente nella lista", supervisor_rule())


def test_session_names():
    rule = supervisor_rule()
    for name in ("«Supervisore»", "«<Progetto> — Regia»", "«<Progetto> — <ID>»"):
        assert name in rule, name


def test_no_forks():
    assert re.search(r"(?i)niente fork", supervisor_rule())


def test_nucleus_points_to_the_rule():
    agents = AGENTS.read_text(encoding="utf-8")
    line = next((l for l in agents.splitlines() if "Supervisore" in l), "")
    assert "_docs/metodo/regia/SKILL.md" in line
    assert len(agents.splitlines()) <= 50


def test_session_limit_is_written_once_per_project():
    found = [f for f in LIVE if originali.percorso(ROOT, f, "it").exists() and re.search(r"(?i)sessioni accese", originali.percorso(ROOT, f, "it").read_text(encoding="utf-8"))]
    assert found == ["AGENTS.md"]
    line = next(l for l in AGENTS.read_text(encoding="utf-8").splitlines() if "sessioni accese" in l.lower())
    assert "2–3" not in line
    assert re.search(r"(?i)per progetto", line) and "Supervisore" in line
