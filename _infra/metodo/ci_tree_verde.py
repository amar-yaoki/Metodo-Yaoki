#!/usr/bin/env python3
"""M.18 — CI senza suite ripetuta: salta la suite su main se una PR già verde aveva lo stesso tree di git.

Stesso principio di G.28 (tipo_giro.py): stesso tree = file identici = stesso controllo valido.
`decide` è pura: dato il commit di main, i run del workflow (JSON dell'API di Actions) e una funzione sha -> tree,
dice SKIP solo se un run di PR concluso `success` ha lo stesso tree; ogni altro caso, dubbio compreso, è RUN.
CLI (usata dal passo iniziale dei workflow, solo lettura):
  ci_tree_verde.py --commit <sha> --runs <file.json> [--output $GITHUB_OUTPUT]
scrive `salta=true` o `salta=false`; esce sempre 0 (un errore non deve mai impedire la suite).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Callable, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import testi  # noqa: E402

SKIP = "salta"
RUN = "esegui"


def git_tree(sha: str) -> Optional[str]:
    """The git tree of the commit in the current repository, or None when the commit is unknown."""
    try:
        r = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"{sha}^{{tree}}"],
                           capture_output=True, text=True, encoding="utf-8", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    out = r.stdout.strip()
    return out if r.returncode == 0 and out else None


def decide(commit: str, runs, tree_of: Callable[[str], Optional[str]]) -> str:
    """SKIP when a successful pull_request run has the same git tree as `commit`; RUN otherwise."""
    if not isinstance(runs, list):
        return RUN
    tree = tree_of(commit)
    if not tree:
        return RUN
    for item in runs:
        if not isinstance(item, dict):
            continue
        if item.get("event") != "pull_request" or item.get("conclusion") != "success":
            continue
        sha = item.get("head_sha")
        if isinstance(sha, str) and sha and tree_of(sha) == tree:
            return SKIP
    return RUN


def load_runs(path: str):
    """The list of runs from the file written by `gh api`, or None when it is not readable."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    runs = data.get("workflow_runs") if isinstance(data, dict) else None
    return runs if isinstance(runs, list) else None


def main(argv=None, tree_of: Callable[[str], Optional[str]] = git_tree) -> int:
    ap = argparse.ArgumentParser(description=testi.messaggio("script.ci_tree_verde.usage"))
    ap.add_argument("--commit", required=True)
    ap.add_argument("--runs", required=True)
    ap.add_argument("--output", help=testi.messaggio("script.ci_tree_verde.help_output"))
    args = ap.parse_args(argv)
    try:
        verdict = decide(args.commit, load_runs(args.runs), tree_of)
    except Exception:  # noqa: BLE001 - nel dubbio la suite gira
        verdict = RUN
    line = f"salta={'true' if verdict == SKIP else 'false'}"
    print(f"M.18: {verdict} ({line})")
    if args.output:
        with open(args.output, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
