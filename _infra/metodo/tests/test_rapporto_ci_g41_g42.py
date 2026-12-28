"""G.41 e G.42 (lista METODO): seguiti di G.40 nati dall'allineamento di un progetto (MT.8), approvati dal pilota 08/11 («Sì, approvo»).

G.41 — il rapporto JSON di `rapporto_ci.py` scrive anche il `passo` controllato.
G.42 — `tipo_giro.py --verifica-rapporto` riconosce il rapporto JSON della CI come fa la copia di un progetto, ma senza nomi
di un progetto nel codice: workflow, job obbligatori e passo stanno nel blocco `ci` di `.metodo/giro.json` del progetto.
Senza quel blocco, o con un job rosso, un job obbligatorio assente, un passo diverso o file diversi, il rapporto è rifiutato.
Anche `--prova-deploy <impostazioni.json>` (ci o locale) viene da un progetto.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import rapporto_ci  # noqa: E402
import tipo_giro  # noqa: E402

SHA = "a" * 40


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                       check=True, capture_output=True, text=True)
    return r.stdout.strip()


def run_api(tree="t" * 40):
    return {"id": 7, "name": "Test X", "head_sha": SHA, "status": "completed", "conclusion": "success",
            "created_at": "2026-11-08T10:00:00Z", "head_commit": {"tree_id": tree}}


def job_api(name, suite="success"):
    return {"name": name, "status": "completed", "conclusion": "success", "steps": [{"name": "Suite", "conclusion": suite}]}


# --- G.41 ---

def test_g41_il_rapporto_scrive_il_passo():
    d = rapporto_ci.decide(SHA, None, [run_api()], lambda i: [job_api("test")], workflow="Test X", passo="Suite")
    assert d["prova"] is True and d["passo"] == "Suite"
    assert rapporto_ci.report("o/r", d)["passo"] == "Suite"


def test_g41_il_passo_c_e_anche_senza_prova():
    assert rapporto_ci.decide(SHA, None, [], lambda i: None, passo="Suite")["passo"] == "Suite"


# --- G.42 ---

def project(tmp_path: Path, ci: dict | None) -> tuple[Path, str, str]:
    """A git repository with .metodo/giro.json (with or without the `ci` block); returns (repo, sha, tree)."""
    (tmp_path / ".metodo").mkdir(parents=True)
    giro = {"documenti": ["docs/"]}
    if ci is not None:
        giro["ci"] = ci
    (tmp_path / ".metodo" / "giro.json").write_text(json.dumps(giro), encoding="utf-8")
    git(tmp_path, "init", "-q", "-b", "main")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "-m", "base")
    return tmp_path, git(tmp_path, "rev-parse", "HEAD"), git(tmp_path, "rev-parse", "HEAD^{tree}")


CI = {"workflow": "Test X", "job_obbligatori": ["test", "e2e"], "passo": "Suite"}


def ci_report(tmp_path: Path, sha: str, tree: str, jobs=("test", "e2e"), esito="success", workflow="Test X",
              passo="Suite", prova=True) -> Path:
    rep = {"repository": "o/r", "prova": prova, "sha": sha, "tree": tree, "run_id": 7, "workflow": workflow,
           "passo": passo, "jobs": [{"nome": j, "esito": esito} for j in jobs]}
    path = tmp_path / "rapporto-ci.json"
    path.write_text(json.dumps(rep), encoding="utf-8")
    return path


def test_g42_rapporto_ci_verde_sul_commit_esatto_vale(tmp_path):
    repo, sha, tree = project(tmp_path / "p", CI)
    code, why = tipo_giro.check_report(ci_report(tmp_path, sha, tree), sha, repo)
    assert code == 0, why


def test_g42_stesso_tree_vale_sha_diverso_e_file_diversi_no(tmp_path):
    repo, sha, tree = project(tmp_path / "p", CI)
    assert tipo_giro.check_report(ci_report(tmp_path, "b" * 40, tree), sha, repo)[0] == 0
    assert tipo_giro.check_report(ci_report(tmp_path, "b" * 40, "c" * 40), sha, repo)[0] == tipo_giro.REFUSED_CODE


def test_g42_rifiuti(tmp_path):
    repo, sha, tree = project(tmp_path / "p", CI)
    bad = [ci_report(tmp_path, sha, tree, esito="failure"), ci_report(tmp_path, sha, tree, jobs=("test",)),
           ci_report(tmp_path, sha, tree, workflow="Altro"), ci_report(tmp_path, sha, tree, passo="Altro"),
           ci_report(tmp_path, sha, tree, prova=False)]
    for path in bad:
        assert tipo_giro.check_report(path, sha, repo)[0] == tipo_giro.REFUSED_CODE, path.read_text(encoding="utf-8")


def test_g42_senza_blocco_ci_il_rapporto_json_e_rifiutato(tmp_path):
    repo, sha, tree = project(tmp_path / "p", None)
    code, why = tipo_giro.check_report(ci_report(tmp_path, sha, tree), sha, repo)
    assert code == tipo_giro.REFUSED_CODE and "ci" in why


def test_g42_nessun_nome_di_progetto_nel_codice():
    text = (HERE.parent / "tipo_giro.py").read_text(encoding="utf-8")
    nome = "YU" + "I"  # N.35: il nome del progetto non sta scritto per intero nemmeno nel test
    assert f"Test {nome}" not in text and nome not in text


def test_g42_prova_deploy(tmp_path):
    f = tmp_path / "impostazioni.json"
    f.write_text("{}", encoding="utf-8")
    assert tipo_giro.prova_deploy(f) == "ci"
    f.write_text('{"prova_deploy": "locale"}', encoding="utf-8")
    assert tipo_giro.prova_deploy(f) == "locale"
    f.write_text('{"prova_deploy": "boh"}', encoding="utf-8")
    assert tipo_giro.prova_deploy(f) == "locale"
    assert tipo_giro.prova_deploy(tmp_path / "manca.json") == "locale"


def test_g42_il_vecchio_rapporto_di_testo_vale_come_prima(tmp_path):
    repo, sha, _ = project(tmp_path / "p", CI)
    old = tmp_path / "giro.txt"
    old.write_text(f"tipo: completo\ncommit: {sha}\nesito: VERDE\n", encoding="utf-8")
    assert tipo_giro.check_report(old, sha, repo)[0] == 0
