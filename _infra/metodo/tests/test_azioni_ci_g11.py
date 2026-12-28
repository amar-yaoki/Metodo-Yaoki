"""G.11 (lista METODO): la CI del Metodo usa versioni delle azioni GitHub senza avviso di Node 20 deprecato.

Trovato in G.9 (15/10): `actions/checkout@v4` e `actions/setup-python@v5` girano su Node 20 e GitHub
annota ogni run con l'avviso. Prime versioni maggiori su Node 24 (action.yml ufficiali, `using: node24`):
checkout v5, setup-python v6.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
WORKFLOWS = [ROOT / ".github" / "workflows" / name for name in ("metodo.yml", "metodo-windows.yml")]  # U.4
FIRST_NODE24 = {"actions/checkout": 5, "actions/setup-python": 6}


def uses() -> list[tuple[str, str]]:
    return [u for wf in WORKFLOWS
            for u in re.findall(r"^\s*-?\s*uses:\s*([\w./-]+)@(\S+)", wf.read_text(encoding="utf-8"), re.M)]


def test_workflow_uses_both_actions():
    assert {name for name, _ in uses()} == set(FIRST_NODE24)


def test_no_action_on_node20():
    for name, ref in uses():
        m = re.fullmatch(r"v(\d+)", ref)
        assert m, f"{name}@{ref}: versione maggiore attesa (vN)"
        assert int(m.group(1)) >= FIRST_NODE24[name], f"{name}@{ref} gira su Node 20"
