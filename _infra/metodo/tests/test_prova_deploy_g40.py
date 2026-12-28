"""G.40 (lista METODO): CI verde come prova del deploy.

Criterio: la voce `prova_deploy` (ci|locale) delle impostazioni, predefinita «ci», ha etichetta e aiuto IT/EN nel pannello;
`rapporto_ci.decide()` dà prova solo con un run verde e tutti i job verdi sullo stesso sha o tree (niente prova con job rosso,
run assente, tree diverso, API illeggibile); i workflow saltano la suite sulle PR di soli documenti (G.26), mai il passo degli hook.
Il test legge il testo dei workflow: in CI c'è solo pytest, niente PyYAML.
"""
import html
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "piano"))
import impostazioni  # noqa: E402
import pannello  # noqa: E402
import rapporto_ci  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

WF_DIR = ROOT / ".github" / "workflows"
LINUX = WF_DIR / "metodo.yml"
WINDOWS = WF_DIR / "metodo-windows.yml"
SHA, TREE = "a" * 40, "t" * 40


def run(id=1, sha=SHA, tree=TREE, conclusion="success", name="Metodo", status="completed"):
    """A run as the Actions API gives it (only the fields the script reads)."""
    return {"id": id, "name": name, "head_sha": sha, "status": status, "conclusion": conclusion,
            "created_at": "2026-11-08T10:00:00Z", "head_commit": {"tree_id": tree}}


def job(name="Metodo hooks (ubuntu-latest)", conclusion="success", suite="success"):
    """A job with its suite step, as the jobs API gives it."""
    return {"name": name, "status": "completed", "conclusion": conclusion,
            "steps": [{"name": rapporto_ci.SUITE_STEP, "conclusion": suite}]}


def decide(runs, jobs=None, sha=SHA, tree=TREE):
    return rapporto_ci.decide(sha, tree, runs, lambda run_id: [job()] if jobs is None else jobs)


def test_prova_deploy_e_una_voce_ci_o_locale_predefinita_ci():
    assert impostazioni.DEFAULTS["prova_deploy"] == "ci"
    assert impostazioni.validate({})["prova_deploy"] == "ci"
    assert impostazioni.validate({"prova_deploy": "locale"})["prova_deploy"] == "locale"
    with pytest.raises(impostazioni.ImpostazioniError):
        impostazioni.validate({"prova_deploy": "forse"})


@pytest.mark.parametrize("lingua,etichetta", [("it", "Prova del deploy"), ("en", "Deploy proof")])
def test_il_pannello_ha_etichetta_e_aiuto_in_it_en(lingua, etichetta):
    assert pannello.LABELS["prova_deploy"] == "label_prova_deploy"
    assert pannello.t("label_prova_deploy", lingua) == etichetta
    assert len(pannello.t("help_prova_deploy", lingua)) > 40
    campo = pannello.field_html("prova_deploy", impostazioni.defaults(), lingua)
    assert etichetta in campo and html.escape(pannello.t("help_prova_deploy", lingua)) in campo
    assert etichetta in dict(impostazioni.summary_easy(impostazioni.defaults(), lingua))


def test_decide_da_prova_con_run_verde_e_job_verdi_sullo_stesso_sha():
    out = decide([run()])
    assert out["prova"] is True and out["run_id"] == 1 and out["sha"] == SHA


def test_decide_da_prova_con_lo_stesso_tree_su_un_altro_sha():
    out = decide([run(sha="b" * 40)])
    assert out["prova"] is True


@pytest.mark.parametrize("runs,jobs", [
    ([], None),                                           # run assente
    ([run(conclusion="failure")], None),                  # run rosso
    ([run(status="in_progress", conclusion=None)], None),  # non finito
    ([run(sha="b" * 40, tree="x" * 40)], None),           # altro sha e altro tree
    ([run()], [job(conclusion="failure")]),               # job rosso
    ([run()], [job(), job("altro", conclusion="failure")]),
    ([run()], [job(conclusion="skipped")]),               # job saltato: niente prova
    ([run()], [job(suite="skipped")]),                    # suite non girata (PR di soli documenti)
    ([run()], []),                                        # nessun job letto
    ([run(name="Altro")], None),                          # run di un altro workflow
    ("non una lista", None),                              # API illeggibile
])
def test_decide_non_da_prova(runs, jobs):
    out = decide(runs, jobs)
    assert out["prova"] is False and out["motivo"]


def test_decide_senza_jobs_leggibili_non_da_prova():
    assert rapporto_ci.decide(SHA, TREE, [run()], lambda run_id: None)["prova"] is False


def test_il_rapporto_ha_repository_sha_tree_run_job_e_data():
    rep = rapporto_ci.report("proprietario/metodo", decide([run()]))
    assert {"repository", "sha", "tree", "run_id", "jobs", "data", "prova"} <= set(rep)
    assert rep["jobs"] == [{"nome": "Metodo hooks (ubuntu-latest)", "esito": "success"}]


def test_api_illeggibile_esce_con_codice_diverso_da_zero(monkeypatch, capsys):
    monkeypatch.setattr(rapporto_ci, "gh_json", lambda *a, **k: None)
    assert rapporto_ci.main(["--repo", "o/r", "--sha", SHA]) != 0


# --- workflow (testo) ---

def steps(path: Path) -> dict[str, str]:
    """name -> text of every step of the job."""
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^      - ", text.split("    steps:\n", 1)[1], flags=re.M)[1:]
    return {re.search(r"name:\s*(.+)", p).group(1).strip(): p for p in parts if "name:" in p}


@pytest.mark.parametrize("wf", [LINUX, WINDOWS], ids=["linux", "windows"])
def test_suite_saltata_sulle_pr_di_soli_documenti_mai_gli_hook(wf):
    s = steps(wf)
    tipo = next(p for n, p in s.items() if "tipo_giro.py" in p)
    assert "pull_request" in tipo and "--json" in tipo and "id: tipo" in tipo
    suite = s["Tests of the Metodo scripts"]
    assert "steps.salto.outputs.salta != 'true'" in suite and "steps.tipo.outputs.documenti != 'true'" in suite
    hook = s["Hooks on every commit of the push or the PR"]
    assert "if:" not in hook and "ci_metodo.py" in hook
    assert "M.18" in wf.read_text(encoding="utf-8") and "ci_tree_verde.py" in s["Suite already green on a PR with the same tree (M.18)"]


# --- aggiunte della Regia (08/11): push su main, --workflow/--passo, giro.json ---

def test_passo_e_workflow_si_possono_dare_a_decide():
    """Un progetto ha un altro workflow e un altro passo della suite: i valori di oggi restano i predefiniti."""
    altro = job(suite="success")
    altro["steps"] = [{"name": "Giro e2e", "conclusion": "success"}]
    runs = [run(name="Prodotto CI")]
    assert rapporto_ci.decide(SHA, TREE, runs, lambda i: [altro], workflow="Prodotto CI", passo="Giro e2e")["prova"] is True
    assert rapporto_ci.decide(SHA, TREE, runs, lambda i: [altro], workflow="Prodotto CI")["prova"] is False  # passo di default assente
    assert rapporto_ci.decide(SHA, TREE, runs, lambda i: [altro], passo="Giro e2e")["prova"] is False  # workflow di default assente


def test_main_passa_workflow_e_passo_a_decide(monkeypatch, capsys):
    visto = {}

    def finto(sha, tree, runs, jobs_of, workflow=rapporto_ci.WORKFLOW, passo=rapporto_ci.SUITE_STEP):
        visto.update(workflow=workflow, passo=passo)
        return {"prova": False, "motivo": "x", "sha": sha, "tree": tree, "run_id": None, "workflow": workflow, "data": None, "jobs": []}

    def gh(path):
        return {"sha": SHA, "commit": {"tree": {"sha": TREE}}} if "/commits/" in path else {"workflow_runs": []}

    monkeypatch.setattr(rapporto_ci, "gh_json", gh)
    monkeypatch.setattr(rapporto_ci, "decide", finto)
    rapporto_ci.main(["--repo", "o/r", "--sha", SHA, "--workflow", "Prodotto CI", "--passo", "Giro e2e"])
    assert visto == {"workflow": "Prodotto CI", "passo": "Giro e2e"}
    rapporto_ci.main(["--repo", "o/r", "--sha", SHA])
    assert visto == {"workflow": "Metodo", "passo": "Tests of the Metodo scripts"}


@pytest.mark.parametrize("wf", [LINUX, WINDOWS], ids=["linux", "windows"])
def test_il_tipo_di_giro_vale_anche_per_il_push_su_main(wf):
    tipo = next(p for p in steps(wf).values() if "tipo_giro.py" in p)
    cond = re.search(r"^\s+if:\s*(.+)$", tipo, re.M).group(1)
    assert "pull_request" in cond and "push" in cond
    assert "github.event.before" in tipo and "github.event.before" in re.search(r"env:\n((?:\s+\w+:.*\n)+)", tipo).group(1)
    # nel dubbio (before tutto zeri) la suite gira
    assert "0000000000000000000000000000000000000000" in tipo


def test_giro_json_del_repository_ha_solo_percorsi_sicuri():
    if not (ROOT / ".metodo/giro.json").exists():
        pytest.skip("solo nel banco di lavoro: .metodo/giro.json")
    import json
    import tipo_giro
    elenco = json.loads((ROOT / ".metodo" / "giro.json").read_text(encoding="utf-8"))["documenti"]
    assert elenco and all(p.endswith("/") for p in elenco)
    for vietato in ("AGENTS.md", "CLAUDE.md", "_docs/metodo/", "_docs/manuale/", "_backup-claude-memory/", "_infra/", ".github/", ".githooks/"):
        assert not any(vietato.startswith(p) or p.startswith(vietato) for p in elenco), vietato
    assert tipo_giro.in_list("_docs/suite/SUITE-x.json", elenco) and tipo_giro.in_list("_docs/proposte/APPLICA-x.md", elenco)
    assert not tipo_giro.in_list("_infra/metodo/rapporto_ci.py", elenco) and not tipo_giro.in_list("AGENTS.md", elenco)


def test_il_nucleo_dice_la_prova_dalla_ci():
    """il pilota 08/11 («Sì, approvo»): le righe «Ordine fisso» e «Produzione» del nucleo citano la prova dalla CI e il tetto."""
    righe = originali.percorso(Path(__file__).resolve().parents[3], "AGENTS.md", "it").read_text(encoding="utf-8").splitlines()
    ordine = next(r for r in righe if r.startswith("- Ordine fisso:"))
    produzione = next(r for r in righe if r.startswith("- Produzione: un solo comando"))
    assert "la CI verde (rapporto_ci.py), o il giro locale pulito se la CI manca" in ordine
    assert "`_infra/metodo/rapporto_ci.py`" in produzione and "`prova_deploy`" in produzione
    assert "max 2 giri locali rossi per l'ambiente per commit" in produzione
    assert len(righe) <= 50
