"""N.19 parte 6: le guardie del Metodo copiate nei progetti.

1. `myaoki.py --allinea --conferma` copia in `.metodo/` le guardie e ciò che serve loro per girare da sole, più i due hook modello
   in `deploy/hooks/` (se il progetto non ha i suoi); le copie vecchie le segnalano myaoki e controlla_generati; le guardie copiate
   bloccano un commit sbagliato e lasciano passare uno giusto, con un repository finto e senza la radice del Metodo.
2. Nella pagella una regola «macchina» da hook è ✓ solo se l'hook installato chiama davvero la copia (prova a secco in una copia
   temporanea): un commento con il nome della guardia non basta.
3. N19.cartelle: `@app/AGENTS.md` (CLAUDE.md in PJ-<nome>/) e `@AGENTS.md` solo se AGENTS.md sta accanto a CLAUDE.md.
"""
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
import controlla_generati  # noqa: E402
import myaoki  # noqa: E402
import regole_progetti as rp  # noqa: E402

PY_COPIES = ["guardia.py", "guardia_prove.py", "guardia_stati.py", "guardia_cartella.py", "non_peggiorare.py", "misura_aree.py", "gen_piano.py"]
DATA_COPIES = ["guardia.json", "stati-patterns.txt", "stati-eccezioni.txt", "secret-patterns.txt"]
HOOK_MODELS = ["deploy/hooks/pre-commit", "deploy/hooks/commit-msg"]
LIST_PATH = "docs/internal/ACCETTAZIONE-PROVA-R01-20_10_2026.md"
LIST_HEAD = "# ACCETTAZIONE PROVA R01\n\n## Fase A\n\n| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|---|\n"


def write(f: Path, text: str) -> None:
    """Write a file with unix line ends, creating its folder."""
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")


def git(repo: Path, *a: str) -> subprocess.CompletedProcess:
    """Run git in repo."""
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True, stdin=subprocess.DEVNULL)


def row(stato: str, prove: str = "criterio") -> str:
    """The only row of the test list."""
    return f"| X.1 | Uno | c | processo | {stato} | 20/10 | {prove} | n |\n"


def write_list(repo: Path, *rows: str) -> None:
    """Write the list with these rows."""
    write(repo / LIST_PATH, LIST_HEAD + "".join(rows))


def commit(repo: Path, message: str) -> subprocess.CompletedProcess:
    """A real `git commit` with the installed hooks, away from the Metodo (no PYTHONPATH) and judged in the far future (blocks, not warns)."""
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["METODO_DATA_COMMIT"] = "2099-01-01"
    git(repo, "add", "-A")
    return subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], capture_output=True, text=True, env=env,
                          encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=180)


_TEMPLATE: dict = {}


def build_project(base: Path) -> Path:
    """<base>/PJ-prova/app: a git repository with a list, aligned with `--allinea --conferma`, hooks on deploy/hooks, first commit done."""
    repo = base / "PJ-prova" / "app"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "t@t")
    git(repo, "config", "user.name", "t")
    write_list(repo, row("da fare"))
    write(repo / "README.md", "Prova\n")
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    git(repo, "config", "core.hooksPath", "deploy/hooks")
    first = commit(repo, "Regia: prova")
    assert first.returncode == 0, first.stderr
    return repo


def new_project(tmp_path: Path) -> Path:
    """A fresh copy of the project built once for the whole file (building it costs a real commit through the hooks)."""
    if "dir" not in _TEMPLATE:
        _TEMPLATE["dir"] = Path(tempfile.mkdtemp(prefix="guardie-n19-"))
        build_project(_TEMPLATE["dir"])
    repo = tmp_path / "PJ-prova" / "app"
    shutil.copytree(_TEMPLATE["dir"] / "PJ-prova" / "app", repo)
    return repo


def teardown_module(module) -> None:
    """Remove the project built once."""
    if "dir" in _TEMPLATE:
        shutil.rmtree(_TEMPLATE["dir"], ignore_errors=True)


def by_id(repo: Path) -> dict:
    """Pagella of the project, indexed by rule id."""
    return {x["id"]: x for x in myaoki.pagella(repo)["regole"]}


# ---------- 1. copie, hook modello, freschezza ----------

def test_allinea_writes_the_guard_copies_and_the_model_hooks(tmp_path):
    repo = tmp_path / "PJ-prova" / "app"
    repo.mkdir(parents=True)
    git(repo, "init", "-q")
    write_list(repo, row("da fare"))
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    for name in PY_COPIES + DATA_COPIES:
        assert (repo / ".metodo" / name).is_file(), name
    for name in PY_COPIES:
        assert (repo / ".metodo" / name).read_text(encoding="utf-8").startswith("# GENERATO"), name
    for hook in HOOK_MODELS:
        text = (repo / hook).read_text(encoding="utf-8")
        assert text.startswith("#!/bin/bash\n# GENERATED") and "DO NOT EDIT" in text  # R.5: no language set = English (N.49)
    assert "guardia.py" in (repo / "deploy/hooks/commit-msg").read_text(encoding="utf-8")
    pre = (repo / "deploy/hooks/pre-commit").read_text(encoding="utf-8")
    assert all(n in pre for n in ("guardia_prove.py", "guardia_stati.py", "guardia_cartella.py", "secret-patterns.txt", "non_peggiorare"))
    assert [c for c in myaoki.copies_status(repo) if c["stato"] != "fresca"] == []


def test_dry_run_writes_nothing(tmp_path, capsys):
    repo = tmp_path / "PJ-prova" / "app"
    repo.mkdir(parents=True)
    git(repo, "init", "-q")
    write_list(repo, row("da fare"))
    assert myaoki.main([str(repo), "--allinea"]) == 0
    assert not (repo / ".metodo" / "guardia.py").exists() and "deploy/hooks/pre-commit" in capsys.readouterr().out


def test_own_hooks_are_never_overwritten_and_the_missing_calls_are_said(tmp_path, capsys):
    repo = tmp_path / "PJ-prova" / "app"
    repo.mkdir(parents=True)
    git(repo, "init", "-q")
    write_list(repo, row("da fare"))
    write(repo / "deploy/hooks/pre-commit", "#!/bin/bash\n# hook del progetto\nexit 0\n")
    write(repo / "deploy/hooks/commit-msg", "#!/bin/bash\n\"$PY\" .metodo/guardia.py \"$1\"\n")
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    out = capsys.readouterr().out
    assert (repo / "deploy/hooks/pre-commit").read_text(encoding="utf-8") == "#!/bin/bash\n# hook del progetto\nexit 0\n"
    assert not myaoki.is_generated((repo / "deploy/hooks/commit-msg").read_text(encoding="utf-8"))
    assert "deploy/hooks/pre-commit: add " in out and "guardia_prove.py" in out
    assert not [l for l in out.splitlines() if "commit-msg" in l and ": add " in l and ".metodo/guardia.py" in l]
    assert (repo / ".metodo" / "guardia_prove.py").is_file()  # the copies are written anyway


def test_old_or_missing_guard_copy_is_reported_by_myaoki_and_controlla_generati(tmp_path):
    repo = new_project(tmp_path)
    (repo / ".metodo" / "guardia_stati.py").write_text("# vecchia\n", encoding="utf-8")
    (repo / ".metodo" / "secret-patterns.txt").unlink()
    states = {c["file"]: c["stato"] for c in myaoki.copies_status(repo)}
    assert states[".metodo/guardia_stati.py"] == "vecchia" and states[".metodo/secret-patterns.txt"] == "mancante"
    bad = controlla_generati.copie_guardie_vecchie([repo])
    assert any("guardia_stati.py" in b and "vecchia" in b for b in bad) and any("secret-patterns.txt" in b for b in bad)


def test_controlla_generati_ignores_a_repository_without_guard_copies(tmp_path):
    repo = tmp_path / "PJ-x" / "app"
    repo.mkdir(parents=True)
    assert controlla_generati.copie_guardie_vecchie([repo]) == []


def test_copied_guards_let_a_right_commit_pass(tmp_path):
    repo = new_project(tmp_path)
    write(repo / "src" / "ok.txt", "tutto bene\n")
    assert commit(repo, "Cambio normale").returncode == 0
    write_list(repo, row("in lavorazione"))
    assert commit(repo, "Punto: X.1").returncode == 0


def test_copied_guards_block_a_false_proof(tmp_path):
    repo = new_project(tmp_path)
    write_list(repo, row("provato", "criterio · commit:docs@0000000"))
    r = commit(repo, "Regia: prova")
    assert r.returncode != 0 and "P.10" in r.stderr


def test_copied_guards_block_a_list_commit_without_declaration(tmp_path):
    repo = new_project(tmp_path)
    write_list(repo, row("in lavorazione"))
    r = commit(repo, "Cambio la lista senza dire chi sono")
    assert r.returncode != 0 and "G.1" in r.stderr


def test_copied_guards_block_a_secret(tmp_path):
    repo = new_project(tmp_path)
    write(repo / "src" / "conf.txt", "chiave = " + "AKIA" + "0123456789ABCDEF" + "\n")
    r = commit(repo, "Cambio normale")
    assert r.returncode != 0 and "secret" in r.stderr.lower() + r.stdout.lower()


def test_copied_guards_block_a_stale_state(tmp_path):
    repo = new_project(tmp_path)
    with (repo / "AGENTS.md").open("a", encoding="utf-8", newline="\n") as f:
        f.write("\nIl progetto è COMPLETATO.\n")
    r = commit(repo, "Cambio normale")
    assert r.returncode != 0 and "G.7" in r.stderr


def test_copied_guards_block_a_commit_on_a_branch_in_the_main_folder(tmp_path):
    repo = new_project(tmp_path)
    git(repo, "checkout", "-q", "-b", "lavoro")
    write(repo / "src" / "ok.txt", "tutto bene\n")
    r = commit(repo, "Cambio normale")
    assert r.returncode != 0 and "G.25" in r.stderr


def test_a_master_project_may_commit_on_master(tmp_path):
    repo = tmp_path / "PJ-prova" / "app"
    repo.mkdir(parents=True)
    git(repo, "init", "-q", "-b", "master")
    git(repo, "config", "user.email", "t@t")
    git(repo, "config", "user.name", "t")
    write_list(repo, row("da fare"))
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "Regia: inizio")  # the branch exists (an unborn branch does not say which one is the principal)
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    git(repo, "config", "core.hooksPath", "deploy/hooks")
    assert commit(repo, "Regia: prova").returncode == 0


# ---------- 2. la pagella: l'hook deve girare davvero ----------

HOOK_RULES = {"nucleo:1.1": "stati", "nucleo:1.4": "prove", "regia:2": "cartella", "nucleo:3.3": "guardia", "nucleo:4.2": "segreti"}


def test_pagella_real_hooks_are_ticked(tmp_path):
    got = by_id(new_project(tmp_path))
    for rid in HOOK_RULES:
        assert got[rid]["esito"] == "ok", (rid, got[rid]["motivo"])


def test_pagella_comment_with_the_guard_name_is_not_enough(tmp_path):
    repo = new_project(tmp_path)
    write(repo / "deploy/hooks/pre-commit", "#!/bin/bash\n# guardia_prove.py guardia_stati.py guardia_cartella.py secret-patterns.txt\nexit 0\n")
    got = by_id(repo)
    for rid in ("nucleo:1.1", "nucleo:1.4", "regia:2", "nucleo:4.2"):
        assert got[rid]["esito"] == "no", rid
    assert got["nucleo:3.3"]["esito"] == "ok"  # commit-msg untouched


def test_pagella_hook_in_git_hooks_folder_counts(tmp_path):
    repo = new_project(tmp_path)
    git(repo, "config", "--unset", "core.hooksPath")
    for name in ("pre-commit", "commit-msg"):
        shutil.copy(repo / "deploy/hooks" / name, repo / ".git" / "hooks" / name)
    got = by_id(repo)
    assert all(got[rid]["esito"] == "ok" for rid in HOOK_RULES), {r: got[r]["motivo"] for r in HOOK_RULES}


def test_pagella_hook_not_installed_is_a_cross(tmp_path):
    repo = new_project(tmp_path)
    git(repo, "config", "--unset", "core.hooksPath")
    got = by_id(repo)
    assert got["nucleo:1.4"]["esito"] == "no" and "hook" in got["nucleo:1.4"]["motivo"]


def test_pagella_missing_or_old_copy_is_a_cross(tmp_path):
    repo = new_project(tmp_path)
    (repo / ".metodo" / "guardia_prove.py").unlink()
    (repo / ".metodo" / "guardia.py").write_text("# vecchia\n", encoding="utf-8")
    got = by_id(repo)
    assert got["nucleo:1.4"]["esito"] == "no" and "guardia_prove.py" in got["nucleo:1.4"]["motivo"]
    assert got["nucleo:3.3"]["esito"] == "no" and "guardia.py" in got["nucleo:3.3"]["motivo"]


def test_pagella_hook_that_calls_but_never_blocks_is_a_cross(tmp_path):
    repo = new_project(tmp_path)
    text = (repo / "deploy/hooks/pre-commit").read_text(encoding="utf-8").replace("exit 1", "true")
    write(repo / "deploy/hooks/pre-commit", text)
    assert by_id(repo)["nucleo:1.4"]["esito"] == "no"


# ---------- 3. N19.cartelle ----------

def cartelle(tmp_path: Path, claude_at: str, text: str, agents_at: str | None) -> str | None:
    """Result of N19.cartelle with a CLAUDE.md at <claude_at> (project folder or app) and an AGENTS.md at <agents_at>."""
    r = tmp_path / "PJ-x" / "app"
    r.mkdir(parents=True)
    base = {"progetto": r.parent, "app": r}
    write(base[claude_at] / "CLAUDE.md", text)
    if agents_at:
        write(base[agents_at] / "AGENTS.md", "x\n")
    write(r.parent / "docs" / "internal" / "ACCETTAZIONE-X-R01-19_10_2026.md", "# L\n")
    write(r.parent / "docs" / "progettuali" / "PIANO-x.html", "<html>")
    return next(x for x in rp.REGOLE if x["id"] == "N19.cartelle")["controllo"](r, rp.ROOT)


def test_cartelle_app_agents_from_the_project_folder(tmp_path):
    assert cartelle(tmp_path, "progetto", "@app/AGENTS.md\n", "app") is None


def test_cartelle_plain_agents_beside_claude_md(tmp_path):
    assert cartelle(tmp_path, "app", "@AGENTS.md\n", "app") is None


def test_cartelle_plain_agents_without_the_file_beside_it_is_a_cross(tmp_path):
    problem = cartelle(tmp_path, "progetto", "@AGENTS.md\n", "app")
    assert problem and "AGENTS.md" in problem and "non esiste" in problem


def test_cartelle_call_to_a_missing_file_is_a_cross(tmp_path):
    problem = cartelle(tmp_path, "progetto", "@app/AGENTS.md\n", None)
    assert problem and "non esiste" in problem


def test_cartelle_no_import_is_a_cross(tmp_path):
    assert "non importa" in cartelle(tmp_path, "progetto", "# Solo testo\n", "app")
