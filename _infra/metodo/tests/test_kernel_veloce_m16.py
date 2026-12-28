"""M.16 (lista METODO): il controllo del Kernel legge la storia di git con pochi comandi, non con uno per commit.

Approvato dal pilota 27/10 («Approvo tutte le proposte della sezione 2»). Misura di partenza: Piano del Metodo 197 s,
di cui 191 s in `check_range` con 5.356 chiamate a git su 867 commit. Stessi avvisi di prima: i test di K.1 e U.5
restano invariati; qui si prova che il numero di comandi non cresce con i commit e che i casi difficili
(merge, invarianti cambiate, KERNEL.md assente nel genitore) danno lo stesso esito.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import controlla_kernel as ck  # noqa: E402
from test_kernel_k1 import AFTER, BEFORE, KERNEL, commit, git  # noqa: E402

MAX_GIT_CALLS = 6


def _count_git_calls(monkeypatch, repo, today):
    """check_range on the repository, with the number of subprocess calls it made."""
    calls = []
    real = subprocess.run

    def counting(*args, **kwargs):
        calls.append(args[0] if args else kwargs.get("args"))
        return real(*args, **kwargs)

    monkeypatch.setattr(ck.subprocess, "run", counting)
    found = ck.check_range(repo, today=today)
    monkeypatch.setattr(ck.subprocess, "run", real)
    return found, len(calls)


def _long_repo(tmp_path, n):
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, {"KERNEL.md": KERNEL, "core/a.py": "0", "db/migrations/1.sql": "1", "tests/t.py": "1"}, "inizio")
    for i in range(n):
        commit(tmp_path, {f"docs/{i}.md": str(i)}, f"documento {i}")
    return tmp_path


def test_git_calls_do_not_grow_with_commits(tmp_path, monkeypatch):
    repo = _long_repo(tmp_path, 25)
    bad = commit(repo, {"core/a.py": "2"}, "cambio senza dichiarazione")
    found, calls = _count_git_calls(monkeypatch, repo, BEFORE)
    assert [c["commit"] for c in found] == [bad]
    assert calls <= MAX_GIT_CALLS, f"{calls} comandi git per 27 commit (massimo {MAX_GIT_CALLS})"


def test_same_result_on_merges_invariants_and_missing_parent_kernel(tmp_path, monkeypatch):
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, {"README.md": "1"}, "prima del kernel")
    commit(tmp_path, {"KERNEL.md": KERNEL, "core/a.py": "1", "db/migrations/1.sql": "1", "tests/t.py": "1"}, "inizio")
    git(tmp_path, "switch", "-q", "-c", "ramo")
    on_branch = commit(tmp_path, {"core/a.py": "2"}, "kernel sul ramo senza test\n\nKernel: prova")
    git(tmp_path, "switch", "-q", "main")
    invariants = commit(tmp_path, {"KERNEL.md": KERNEL.replace("1. ID stabili.", "1. ID stabili.\n2. Nuova."),
                                   "core/b.py": "1", "tests/t.py": "2"}, "invarianti\n\nKernel: nuova")
    git(tmp_path, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff", "-m", "Merge ramo", "ramo")
    found, calls = _count_git_calls(monkeypatch, tmp_path, AFTER)
    by_commit = {c["commit"]: c for c in found}
    assert set(by_commit) == {on_branch, invariants}
    assert any("senza un test" in p for p in by_commit[on_branch]["problemi"])
    assert any("ADR" in p for p in by_commit[invariants]["problemi"])
    assert by_commit[invariants]["blocca"] is True
    assert calls <= MAX_GIT_CALLS
