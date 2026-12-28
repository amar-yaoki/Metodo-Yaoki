"""M.18 (lista METODO): un push su main con lo stesso tree di una PR già verde non rifà la suite in CI.

`ci_tree_verde.decide` dice «salta» solo se un run di PR concluso `success` ha lo stesso tree di git (file identici,
stesso principio di G.28) del commit di main; in ogni altro caso, dubbio compreso, «esegui».
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import ci_tree_verde as ct  # noqa: E402

TREES = {"pr1": "treeA", "pr2": "treeB", "main1": "treeA", "main2": "treeC"}


def tree_of(sha):
    return TREES.get(sha)


def run(sha, conclusion="success", event="pull_request"):
    return {"head_sha": sha, "conclusion": conclusion, "event": event}


def test_same_tree_as_green_pr_run_skips():
    assert ct.decide("main1", [run("pr1")], tree_of) == ct.SKIP


def test_different_tree_runs():
    assert ct.decide("main2", [run("pr1"), run("pr2")], tree_of) == ct.RUN


def test_empty_or_unreadable_list_runs():
    assert ct.decide("main1", [], tree_of) == ct.RUN
    assert ct.decide("main1", None, tree_of) == ct.RUN
    assert ct.decide("main1", "non una lista", tree_of) == ct.RUN
    assert ct.decide("main1", [None, 3, {}], tree_of) == ct.RUN


def test_red_or_unfinished_pr_run_with_same_tree_runs():
    for conclusion in ("failure", "cancelled", None, "skipped"):
        assert ct.decide("main1", [run("pr1", conclusion)], tree_of) == ct.RUN, conclusion


def test_green_run_that_is_not_a_pr_run_does_not_count():
    assert ct.decide("main1", [run("pr1", event="push")], tree_of) == ct.RUN


def test_unknown_tree_of_main_or_of_run_runs():
    assert ct.decide("sconosciuto", [run("pr1")], tree_of) == ct.RUN
    assert ct.decide("main1", [run("sconosciuto")], tree_of) == ct.RUN


def test_cli_reads_api_json_and_writes_output(tmp_path):
    runs = tmp_path / "runs.json"
    runs.write_text(json.dumps({"workflow_runs": [run("pr1")]}), encoding="utf-8")
    out = tmp_path / "out.txt"
    assert ct.main(["--commit", "main1", "--runs", str(runs), "--output", str(out)], tree_of=tree_of) == 0
    assert out.read_text(encoding="utf-8").strip() == "salta=true"
    runs.write_text("{rotto", encoding="utf-8")
    assert ct.main(["--commit", "main1", "--runs", str(runs), "--output", str(out)], tree_of=tree_of) == 0
    assert out.read_text(encoding="utf-8").strip().splitlines()[-1] == "salta=false"
