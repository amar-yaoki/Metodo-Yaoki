"""R.5 (lista METODO), dopo la seconda lettura: `controlla_inglese.py` vede l'italiano delle righe corte.

(a) nei blocchi recintati dei documenti (alberi, modelli, esempi), nei nomi e negli `echo` dei workflow, nei modelli HTML;
(b) riconosce una parola che sta solo nei testi italiani della copia, senza un elenco scritto a mano;
(c) non scambia per italiano il codice, i commenti dei workflow e il formato della lista ACCETTAZIONE;
(d) il nome del passo della suite cercato da `rapporto_ci.py` è quello scritto in tutti i workflow.
"""
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import controlla_inglese  # noqa: E402
import controlla_traduzione  # noqa: E402
import rapporto_ci  # noqa: E402

WORKFLOWS = sorted((ROOT / ".github" / "workflows").glob("metodo*.yml"))


def copia(tmp_path: Path, rel: str, testo: str) -> Path:
    f = tmp_path / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(testo, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("riga", [
    "├── capitoli/    ← scritti a mano (il perché)",
    "docs/            <- documenti operativi della lista",
    "- Data: 06/10/2026 — Decisore: Tizio — Redatto da: Caio",
    "## Alternative scartate",
    "- Blocco dal: AAAA-MM-GG",
    "| A.1 | Filtro con più tag | Filtro per più tag | ui | da approvare | 27/09 | — | |",
])
def test_vede_le_righe_dei_blocchi(tmp_path, riga):
    root = copia(tmp_path, "_docs/guida.md", f"The guide.\n\n```\n{riga}\n```\n")
    assert controlla_inglese.righe_corte_italiane(root) == {"_docs/guida.md": [riga]}


@pytest.mark.parametrize("riga", [
    "├── chapters/    ← written by hand (the why)",
    "| ID | Titolo | Criterio di accettazione (1 riga) | Tipo | Stato | Data | Prove | Note |",
    "| E.3 | Inline images | I open an email and see it | bug | verificato | 28/09 | criterio · rosso-prima · prod:27/09 | |",
    "async def update(contact_id: int, user: User = Depends(get_user)):",
])
def test_non_vede_inglese_codice_e_formato(tmp_path, riga):
    assert controlla_inglese.righe_corte_italiane(copia(tmp_path, "_docs/guida.md", f"```\n{riga}\n```\n")) == {}


def test_impara_le_parole_dalle_due_lingue(tmp_path):
    root = copia(tmp_path, "_docs/guida.md", "The routes of the server.\n\n```\napi.md   ← rotte server\n```\n")
    assert controlla_inglese.righe_corte_italiane(root) == {}
    copia(tmp_path, "_docs/guida.it.md", "Le rotte del server.\n")
    assert controlla_inglese.righe_corte_italiane(root) == {"_docs/guida.md": ["api.md   ← rotte server"]}


def test_vede_i_workflow_ma_non_i_commenti(tmp_path):
    root = copia(tmp_path, ".github/workflows/ci.yml",
                 "# commento della regola\nname: CI\njobs:\n  a:\n    name: Hook del progetto\n    steps:\n      - name: Run the tests\n"
                 "        run: |\n          # nel dubbio la suite gira\n          echo \"Intervallo: $range\"\n          echo \"documenti=true\" >> \"$OUT\"\n")
    assert controlla_inglese.righe_corte_italiane(root) == {".github/workflows/ci.yml": ["Hook del progetto", "Intervallo: $range"]}


def test_vede_il_testo_dei_modelli_html(tmp_path):
    root = copia(tmp_path, "_infra/piano/x.template.html",
                 "<!-- commento della regola -->\n<script>\n// nota della regola\nx('<p>Dati non caricati: manca il file</p>');\n"
                 "const G = { a: { label: \"Da decidere\" } };\n</script>\n")
    assert controlla_inglese.righe_corte_italiane(root) == {"_infra/piano/x.template.html": ["Dati non caricati: manca il file"]}


def test_i_modelli_nei_blocchi_si_possono_tradurre_ma_il_codice_no():
    italiano = "```\n- Fonte: `a.md`\nx.md   ← indice\nx = registra(1)\n```\n"
    assert controlla_traduzione.confronta(italiano, "```\n- Source: `a.md`\nx.md   ← index\nx = registra(1)\n```\n") == []
    assert controlla_traduzione.confronta(italiano, "```\n- Source: `a.md`\nx.md   ← index\nx = register(1)\n```\n")


def test_il_passo_della_suite_e_lo_stesso_nei_workflow_e_in_rapporto_ci():
    assert WORKFLOWS
    for wf in WORKFLOWS:
        nomi = re.findall(r"^\s*- name:\s*(.+?)\s*$", wf.read_text(encoding="utf-8"), re.M)
        assert nomi.count(rapporto_ci.SUITE_STEP) == 1, wf.name


def test_i_workflow_e_i_modelli_del_metodo_sono_in_inglese():
    """Workflow e modelli HTML hanno una lingua sola: qui sull'originale con l'elenco di parole, sulla copia con il vocabolario."""
    righe = {p.name: controlla_inglese.righe_yaml(p.read_text(encoding="utf-8")) for p in WORKFLOWS}
    for p in [*(ROOT / "_infra" / "piano").glob("*.html"), ROOT / "_infra" / "metodo" / "pannello.html"]:
        righe[p.name] = controlla_inglese.righe_html(p.read_text(encoding="utf-8"))
    assert [(f, r) for f, rr in righe.items() for r in rr if controlla_inglese.riga_italiana(r, set())] == []
