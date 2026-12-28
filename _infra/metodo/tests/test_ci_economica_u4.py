"""U.4 (lista METODO, urgenza): la CI del Metodo consuma poco.

Trovato il 15/10: 1.800 minuti Actions su 2.000 del mese; 73 run del Metodo in un giorno. Ogni push su un ramo
con PR aperta partiva due volte (push + pull_request), sempre su Ubuntu e Windows (i minuti Windows contano il doppio).
Regola: push solo su `main` (i rami passano dalla PR); Ubuntu sempre; Windows (secondo workflow) solo quando cambiano
script, hook o CI; un run alla volta per ramo o PR. Passi, permessi e azioni restano quelli di G.9 e G.11.
Forma unita con la PR #15 (il pilota 15/10, assorbe test_minuti_ci.py): su main un run non si annulla mai (un run annullato
lascerebbe commit dell'intervallo before..after mai controllati), si annulla solo il run superato di una PR;
workflow_dispatch per lanciarla a mano.
Il test legge il testo dei workflow: in CI c'è solo pytest, niente PyYAML.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WF_DIR = ROOT / ".github" / "workflows"
LINUX = WF_DIR / "metodo.yml"
WINDOWS = WF_DIR / "metodo-windows.yml"
WINDOWS_PATHS = ["_infra/**", ".githooks/**", ".github/**"]


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def block(wf: str, key: str, indent: int) -> str:
    """The lines under `key:` at the given indent, up to the next key at the same or lower indent."""
    m = re.search(rf"^{' ' * indent}{key}:[^\n]*\n((?:(?:{' ' * (indent + 1)}[^\n]*|[ \t]*)\n)*)", wf, re.M)
    assert m, f"{key}: non trovato"
    return m.group(1)


def triggers(wf: str) -> dict[str, str]:
    on = block(wf, "on", 0)
    return {m.group(1): block(on, m.group(1), 2) for m in re.finditer(r"^  (\w+):", on, re.M)}


def listed(yaml_block: str, key: str) -> list[str]:
    inner = block(yaml_block, key, 4)
    return [v.strip().strip("\"'") for v in re.findall(r"^\s*-\s*(\S+)", inner, re.M)]


def test_push_only_on_main_and_pull_request_for_branches():
    for wf in (LINUX, WINDOWS):
        on = triggers(text(wf))
        assert set(on) == {"push", "pull_request", "workflow_dispatch"}, (wf.name, set(on))
        assert listed(on["push"], "branches") == ["main"], wf.name


def test_linux_always_runs_windows_only_for_scripts_hooks_ci():
    linux, windows = text(LINUX), text(WINDOWS)
    assert "paths" not in block(linux, "on", 0)  # Ubuntu: ogni PR e ogni push su main
    assert "ubuntu-latest" in linux and "windows-latest" not in linux
    assert "windows-latest" in windows and "ubuntu-latest" not in windows
    on = triggers(windows)
    for event in ("push", "pull_request"):
        assert listed(on[event], "paths") == WINDOWS_PATHS, event


def test_one_run_at_a_time_per_branch_or_pr_never_cancelled_on_main():
    for wf in (LINUX, WINDOWS):
        conc = block(text(wf), "concurrency", 0)
        cancel = re.search(r"^\s*cancel-in-progress:\s*(.+?)\s*$", conc, re.M)
        assert cancel and cancel.group(1) == "${{ github.event_name == 'pull_request' }}", wf.name
        group = re.search(r"^\s*group:\s*(.+)$", conc, re.M)
        assert group and "github.workflow" in group.group(1) and "github.ref" in group.group(1), wf.name


def test_same_steps_rights_and_actions_on_both():
    linux, windows = text(LINUX), text(WINDOWS)
    assert block(linux, "steps", 4) == block(windows, "steps", 4)
    for wf in (linux, windows):
        # M.18: solo lettura; actions: read serve a leggere i run verdi delle PR (repository privato)
        assert re.findall(r"^\s+(\w+): (\w+)", block(wf, "permissions", 0), re.M) == [("contents", "read"), ("actions", "read")]
        assert "secrets." not in wf
        assert "ci_metodo.py" in wf and "pytest -q _infra/metodo/tests _infra/piano/tests" in wf
        assert set(re.findall(r"uses:\s*(\S+)", wf)) == {"actions/checkout@v7", "actions/setup-python@v7"}
