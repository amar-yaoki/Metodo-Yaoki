"""K.1 (lista METODO): ogni progetto ha un KERNEL.md; un commit che tocca il kernel lo dichiara e porta un test.

Approvato dal pilota 13/10 con le aggiunte:
1. lo stesso controllo gira in CI e nel Piano (non solo nell'hook locale);
2. nei repository dei progetti una copia GENERATA del controllo, con controllo di freschezza (come AGENTS.md);
3. un percorso del kernel che non trova più file dà un avviso;
4. il Piano elenca i commit «Kernel:» perché il pilota li veda;
5. ADR obbligatorio solo quando cambiano le invarianti;
6. un test nel commit è un freno, non una prova (limite scritto nel modulo).
"""
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "piano"))
import controlla_kernel as ck  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

KERNEL = """# KERNEL — Prova

## Invarianti
1. ID stabili.

## File del kernel
- `core/*.py`
- `db/migrations/**`

## Test
- `tests/**`

## Controllo
- Blocco dal: 2026-10-20
"""
BEFORE, AFTER = date(2026, 10, 19), date(2026, 10, 20)


def check(files, message="fix", kernel=KERNEL, old_kernel=KERNEL, existing=("core/a.py", "db/migrations/1.sql", "tests/t.py"), today=BEFORE):
    return ck.check_commit(kernel, old_kernel, message, list(files), list(existing), today)


def test_parse_sections():
    k = ck.parse_kernel(KERNEL)
    assert k["file"] == ["core/*.py", "db/migrations/**"]
    assert k["test"] == ["tests/**"]
    assert k["blocco_dal"] == date(2026, 10, 20)
    assert "ID stabili" in k["invarianti"]


def test_ordinary_commit_passes():
    assert check(["docs/x.md"]) == {"problemi": [], "avvisi": [], "blocca": False, "kernel": []}


def test_kernel_without_declaration():
    r = check(["core/a.py", "tests/t.py"])
    assert r["kernel"] == ["core/a.py"]
    assert r["problemi"] == ["tocca il kernel (core/a.py) senza la riga «Kernel: <motivo>»"]
    assert r["blocca"] is False


def test_kernel_without_test():
    r = check(["db/migrations/2.sql"], "x\n\nKernel: nuova colonna")
    assert r["problemi"] == ["tocca il kernel senza un test nel commit (percorsi dei test: tests/**)"]


def test_kernel_declared_with_test_passes():
    r = check(["core/a.py", "tests/t.py"], "x\n\nKernel: calcolo corretto")
    assert r["problemi"] == [] and r["kernel"] == ["core/a.py"]


def test_block_after_date():
    assert check(["core/a.py"], today=AFTER)["blocca"] is True
    assert check(["core/a.py"], "x\n\nKernel: m", today=AFTER)["blocca"] is True   # no test
    assert check(["core/a.py", "tests/t.py"], "x\n\nKernel: m", today=AFTER)["blocca"] is False


def test_invariant_change_needs_adr():
    new = KERNEL.replace("1. ID stabili.", "1. ID stabili.\n2. Schema versionato.")
    r = check(["KERNEL.md"], "x", kernel=new)
    assert r["problemi"] == ["cambia le invarianti di KERNEL.md senza un ADR (es. «ADR-012» nel messaggio)"]
    assert check(["KERNEL.md"], "x\n\nADR-012", kernel=new)["problemi"] == []
    # first KERNEL.md: no previous invariants, no ADR needed
    assert check(["KERNEL.md"], "x", kernel=new, old_kernel=None)["problemi"] == []


def test_missing_kernel_md_only_warns():
    r = check(["core/a.py"], kernel=None, old_kernel=None, today=AFTER)
    assert r["avvisi"] == ["il progetto non ha KERNEL.md"]
    assert r["problemi"] == [] and r["blocca"] is False


def test_stale_path_warns():
    r = check(["docs/x.md"], existing=("core/a.py", "tests/t.py"))
    assert r["avvisi"] == ["percorso del kernel senza file: db/migrations/**"]
    assert r["blocca"] is False


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def commit(repo, files, message):
    for name, text in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")
    git(repo, "add", *files)
    git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "--short", "HEAD").strip()


def test_range_lists_kernel_commits(tmp_path):
    git(tmp_path, "init", "-q")
    commit(tmp_path, {"KERNEL.md": KERNEL, "core/a.py": "1", "db/migrations/1.sql": "1", "tests/t.py": "1"}, "inizio")
    commit(tmp_path, {"docs/x.md": "1"}, "documenti")
    bad = commit(tmp_path, {"core/a.py": "2"}, "cambio senza dichiarazione")
    good = commit(tmp_path, {"core/a.py": "3", "tests/t.py": "2"}, "calcolo\n\nKernel: arrotondamento")
    found = ck.check_range(tmp_path, today=BEFORE)
    assert [c["commit"] for c in found] == [bad, good]
    assert found[0]["problemi"] and found[1]["problemi"] == []
    assert found[1]["motivo"] == "arrotondamento"


def test_generated_copy_freshness(tmp_path):
    repo = tmp_path / "PJ-x" / "app"
    (repo / ".git").mkdir(parents=True)
    assert ck.copies_status(tmp_path) == [{"repo": "PJ-x/app", "stato": "mancante"}]
    ck.write_copies(tmp_path)
    assert ck.copies_status(tmp_path) == [{"repo": "PJ-x/app", "stato": "fresca"}]
    copy = repo / ".metodo" / "controlla_kernel.py"
    copy.write_text(copy.read_text(encoding="utf-8") + "# a mano\n", encoding="utf-8")
    assert ck.copies_status(tmp_path)[0]["stato"] == "vecchia"


def test_projects_repo_has_its_kernel():
    text = (ck.ROOT / "KERNEL.md").read_text(encoding="utf-8")
    k = ck.parse_kernel(text)
    existing = [p.relative_to(ck.ROOT).as_posix() for p in ck.ROOT.rglob("*") if p.is_file() and ".git" not in p.parts]
    assert k["file"] and k["test"] and k["blocco_dal"]
    assert ck.stale_paths(k, existing) == []


def test_piano_shows_kernel_commits():
    import gen_piano
    data = {"sections": [], "kernel": [
        {"commit": "abc1234", "data": "2026-10-13", "titolo": "t", "motivo": "arrotondamento", "problemi": []},
        {"commit": "def5678", "data": "2026-10-13", "titolo": "u", "motivo": "", "problemi": ["p"]}]}
    out = gen_piano.warnings(data)
    assert any("KERNEL abc1234" in w and "arrotondamento" in w and "da vedere" in w for w in out)
    assert any("KERNEL def5678" in w and "p" in w for w in out)


def test_module_states_the_limit():
    text = originali.percorso(ck.ROOT, "_docs/metodo/kernel-fla/SKILL.md", "it").read_text(encoding="utf-8")
    assert "un freno, non una prova" in text
    assert "## File del kernel" in text and "Blocco dal" in text
    assert len(text.splitlines()) <= 150


def _merged_repo(tmp_path):
    """main with KERNEL.md; a branch that changes the kernel properly (declared, with test); main moves on."""
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, {"KERNEL.md": KERNEL, "core/a.py": "1", "db/migrations/1.sql": "1", "tests/t.py": "1"}, "inizio")
    git(tmp_path, "switch", "-q", "-c", "ramo")
    commit(tmp_path, {"docs/r.md": "1"}, "lavoro sul ramo")
    git(tmp_path, "switch", "-q", "main")
    commit(tmp_path, {"core/a.py": "2", "tests/t.py": "2", "KERNEL.md": KERNEL.replace("## Invarianti", "## Invarianti\n- nuova")},
           "calcolo\n\nKernel: arrotondamento ADR-012")
    git(tmp_path, "switch", "-q", "ramo")
    return tmp_path


def test_merge_commit_bringing_checked_kernel_is_not_reported(tmp_path):
    # U.5: merging main (already checked commits) into a branch is not a kernel change of the merge itself
    r = _merged_repo(tmp_path)
    git(r, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff", "-m", "Merge main", "main")
    merge = git(r, "rev-parse", "--short", "HEAD").strip()
    assert merge not in [c["commit"] for c in ck.check_range(r, today=AFTER)]


def test_merge_in_progress_hook_ignores_files_from_the_other_parent(tmp_path):
    r = _merged_repo(tmp_path)
    git(r, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff", "--no-commit", "main")
    res = ck.staged_result(r, "Merge main", AFTER)
    assert res["problemi"] == [] and res["kernel"] == []


def test_merge_that_changes_the_kernel_itself_is_still_checked(tmp_path):
    r = _merged_repo(tmp_path)
    git(r, "-c", "user.name=t", "-c", "user.email=t@t", "merge", "-q", "--no-ff", "--no-commit", "main")
    (r / "core" / "a.py").write_text("3", encoding="utf-8")
    git(r, "add", "core/a.py")
    res = ck.staged_result(r, "Merge main", AFTER)
    assert any("senza la riga" in p for p in res["problemi"])
