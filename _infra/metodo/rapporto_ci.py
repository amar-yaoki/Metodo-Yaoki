#!/usr/bin/env python3
"""G.40 — rapporto della CI di GitHub come prova del deploy (Metodo Yaoki R04, impostazione `prova_deploy: "ci"`).

Dato lo sha (o il tree di git) e il repository, legge in SOLA LETTURA con `gh api` i run di Actions e scrive un rapporto JSON:
repository, sha, tree, id del run, esito di ogni job, data. Il rapporto lo genera lo script dal run GitHub: mai una IA a mano.
Prova solo se esiste un run del workflow «Metodo», concluso `success`, sullo stesso sha o con lo stesso tree di git
(file identici, come G.28 e M.18), con TUTTI i job `success` e il passo della suite dei test eseguito (non saltato: una PR di soli
documenti salta la suite e non prova il codice). Nel dubbio (API illeggibile, run assente, job rosso o saltato) niente prova:
si fa il giro pulito locale.
`decide` è pura (nessuna chiamata a `gh`): lo sha, il tree, i run e una funzione run -> job; la chiamata a `gh` sta in `gh_json`.

Uso:
    sh _infra/metodo/lancia.sh _infra/metodo/rapporto_ci.py --repo <proprietario/nome> (--sha <sha> | --tree <tree>) [--workflow Metodo] [--passo "Tests of the Metodo scripts"] [--output <file>]
        --workflow e --passo (G.40): il workflow e il passo della suite da richiedere verdi; i predefiniti sono quelli del Metodo,
        un altro progetto dà i suoi. Il run Windows non conta: decide solo il workflow dato.
        codice 0 = prova (rapporto stampato, e scritto in --output); 3 = nessuna prova (con il motivo); 2 = API non leggibile
        o argomenti sbagliati. Mai scrive niente fuori da --output; mai lancia o rilancia run.
"""
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional

import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
WORKFLOW = "Metodo"
SUITE_STEP = "Tests of the Metodo scripts"  # il nome del passo nei workflow `.github/workflows/metodo*.yml`: cambiano insieme (R.5)
OK = "success"
NO_PROOF_CODE = 3
UNREADABLE_CODE = 2


def gh_json(path: str):
    """The JSON of `gh api <path>` (read only), or None when gh fails or the answer is not JSON."""
    try:
        r = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except json.JSONDecodeError:
        return None


def matches(run, sha: Optional[str], tree: Optional[str]) -> bool:
    """True when the run is on the same sha or, when known, on the same git tree."""
    if not isinstance(run, dict):
        return False
    if sha and run.get("head_sha") == sha:
        return True
    commit = run.get("head_commit")
    return bool(tree) and isinstance(commit, dict) and commit.get("tree_id") == tree


def _msg(key: str, **fields) -> str:
    """R.5: a reason in the language of the root."""
    return testi.messaggio(key, ROOT, **fields)


def judge_jobs(jobs, passo: str = SUITE_STEP) -> str:
    """'' when every job is green and the suite step ran green; otherwise the reason there is no proof."""
    if not isinstance(jobs, list) or not jobs:
        return _msg("script.rapporto_ci.no_jobs")
    red = [j.get("name", "?") for j in jobs if not isinstance(j, dict) or j.get("conclusion") != OK]
    if red:
        return _msg("script.rapporto_ci.red_jobs", jobs=", ".join(map(str, red)))
    steps = [s for j in jobs for s in (j.get("steps") or []) if isinstance(s, dict) and s.get("name") == passo]
    if not steps or any(s.get("conclusion") != OK for s in steps):
        return _msg("script.rapporto_ci.suite_not_green", step=passo)
    return ""


def decide(sha: Optional[str], tree: Optional[str], runs, jobs_of: Callable[[int], Optional[list]], workflow: str = WORKFLOW,
           passo: str = SUITE_STEP) -> dict:
    """{prova, motivo, sha, tree, run_id, workflow, passo, data, jobs}: proof only with a green run and green jobs on the same sha or tree.

    G.41: `passo` is the suite step that was checked, so whoever reads the report sees which step was green.
    """
    out = {"prova": False, "motivo": "", "sha": sha, "tree": tree, "run_id": None, "workflow": workflow, "passo": passo,
           "data": None, "jobs": []}
    if not sha and not tree:
        out["motivo"] = _msg("script.rapporto_ci.no_sha")
        return out
    if not isinstance(runs, list):
        out["motivo"] = _msg("script.rapporto_ci.runs_unreadable")
        return out
    candidates = [r for r in runs if matches(r, sha, tree) and r.get("name") == workflow]
    if not candidates:
        out["motivo"] = _msg("script.rapporto_ci.no_run", workflow=workflow)
        return out
    reasons = []
    for run in sorted(candidates, key=lambda r: str(r.get("created_at") or ""), reverse=True):
        if run.get("status") != "completed" or run.get("conclusion") != OK:
            reasons.append(f"run {run.get('id')}: {run.get('status')}/{run.get('conclusion')}")
            continue
        jobs = jobs_of(run.get("id"))
        why = judge_jobs(jobs, passo)
        if why:
            reasons.append(f"run {run.get('id')}: {why}")
            continue
        out.update(prova=True, motivo=_msg("script.rapporto_ci.green"), run_id=run.get("id"), data=run.get("created_at"),
                   jobs=[{"nome": j["name"], "esito": j["conclusion"]} for j in jobs])
        return out
    out["motivo"] = "; ".join(reasons)
    return out


def report(repository: str, decision: dict) -> dict:
    """The JSON report: the decision with the repository and the time it was written."""
    return {"repository": repository, **decision, "generato": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}


def option(argv: list[str], name: str) -> Optional[str]:
    """The value after `name` in the arguments, or None."""
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else None


def main(argv: list[str]) -> int:
    """Command line: see the module docstring."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    repo, sha, tree = option(argv, "--repo"), option(argv, "--sha"), option(argv, "--tree")
    if not repo or "/" not in repo or not (sha or tree):
        print(_msg("script.rapporto_ci.usage"))
        return UNREADABLE_CODE
    workflow = option(argv, "--workflow") or WORKFLOW
    passo = option(argv, "--passo") or SUITE_STEP
    if sha:  # sha corto o intero → sha intero e tree, dal repository
        commit = gh_json(f"repos/{repo}/commits/{sha}")
        if not isinstance(commit, dict) or not commit.get("sha"):
            print(_msg("script.rapporto_ci.api_unreadable_commit", sha=sha, repo=repo), file=sys.stderr)
            return UNREADABLE_CODE
        sha = commit["sha"]
        tree = tree or (commit.get("commit") or {}).get("tree", {}).get("sha")
    runs = []
    for query in ([f"head_sha={sha}"] if sha else []) + (["status=success"] if tree else []):
        data = gh_json(f"repos/{repo}/actions/runs?{query}&per_page=100")
        if not isinstance(data, dict) or not isinstance(data.get("workflow_runs"), list):
            print(_msg("script.rapporto_ci.api_unreadable_runs", repo=repo), file=sys.stderr)
            return UNREADABLE_CODE
        runs += [r for r in data["workflow_runs"] if r not in runs]

    unreadable = []

    def jobs_of(run_id) -> Optional[list]:
        """The jobs of a GitHub Actions run, or None if the API cannot be read."""
        data = gh_json(f"repos/{repo}/actions/runs/{run_id}/jobs?per_page=100")
        jobs = data.get("jobs") if isinstance(data, dict) else None
        if not isinstance(jobs, list):
            unreadable.append(run_id)
            return None
        return jobs

    rep = report(repo, decide(sha, tree, runs, jobs_of, workflow, passo))
    text = json.dumps(rep, ensure_ascii=False, indent=2)
    out_file = option(argv, "--output")
    if out_file:
        with open(out_file, "w", encoding="utf-8", newline="\n") as f:
            f.write(text + "\n")
    print(text)
    if rep["prova"]:
        return 0
    print(_msg("script.rapporto_ci.no_proof", reason=rep["motivo"]), file=sys.stderr)
    return UNREADABLE_CODE if unreadable else NO_PROOF_CODE


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
