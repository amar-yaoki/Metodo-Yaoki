"""N.61 (lista METODO): il Metodo si disinstalla con un comando o dal pannello, e il progetto torna com'era prima.

Tutto su progetti finti in cartelle temporanee: anche la cartella di Claude dell'utente (`METODO_CLAUDE_HOME`) e quella delle
copie di sicurezza (`METODO_COPIE_HOME`) sono finte. Un test per ogni caso di sicurezza del criterio, anche il guasto a metà.
"""
import json
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import disinstalla  # noqa: E402
import esporta_metodo  # noqa: E402
import gen_comandi  # noqa: E402
import myaoki  # noqa: E402
import pannello  # noqa: E402
import percorsi  # noqa: E402

LISTA = "docs/internal/ACCETTAZIONE-PROVA-R01-01_01_2026.md"
AUTOCARICATI = ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md", ".claude/**/*")
CITA = re.compile(r"metodo|myaoki|\bregia\b", re.I)


@pytest.fixture(autouse=True)
def cartelle_finte(tmp_path, monkeypatch):
    """The user's folders are never the real ones."""
    monkeypatch.setenv("METODO_CLAUDE_HOME", str(tmp_path / "claude"))
    monkeypatch.setenv("METODO_COPIE_HOME", str(tmp_path / "copie"))


def git(repo: Path, *args: str, ok: bool = True) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert not ok or r.returncode == 0, r.stdout + r.stderr
    return r.stdout.strip()


def foto(folder: Path) -> dict:
    """Every file of the project (not .git) with its bytes."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and ".git" not in p.relative_to(folder).parts}


def scrivi(repo: Path, rel: str, text: str) -> Path:
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")
    return f


def commit(repo: Path, text: str) -> None:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", text)


def progetto(tmp_path: Path, files: dict | None = None) -> Path:
    """A project as it was before the Metodo, with one commit."""
    repo = tmp_path / "prog"
    repo.mkdir()
    git(repo, "init", "-q", "-b", "main")
    for key, value in (("user.name", "Prova"), ("user.email", "prova@example.invalid"), ("core.autocrlf", "false"), ("commit.gpgsign", "false")):
        git(repo, "config", key, value)
    for rel, text in {"src/app.py": "print('ciao')\n", **(files or {})}.items():
        scrivi(repo, rel, text)
    commit(repo, "prima")
    return repo


def installa(repo: Path, salva: bool = True) -> None:
    """The Metodo installed as the documents say: settings, copies, model hooks turned on."""
    assert myaoki.main([str(repo), "--imposta", "lingua=it", "modalita=severa"]) == 0
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    if salva:
        commit(repo, "Metodo")
    git(repo, "config", "core.hooksPath", "deploy/hooks")


def togli(repo: Path, *flags: str) -> int:
    return myaoki.main([str(repo), "--disinstalla", *flags])


# ------------------------------------------------------------------ il progetto torna com'era

def test_install_then_uninstall_gives_back_the_project_as_it_was(tmp_path):
    repo = progetto(tmp_path, {"AGENTS.md": "Le mie regole.\n", "CLAUDE.md": "@AGENTS.md\nUsa i tab.\n", ".husky/pre-commit": "#!/bin/sh\nexit 0\n",
                               ".claude/settings.json": '{\n  "permissions": {"allow": ["Bash(ls)"]}\n}\n'})
    git(repo, "config", "core.hooksPath", ".husky")
    prima = foto(repo)
    installa(repo)
    assert foto(repo) != prima
    assert togli(repo, "--conferma") == 0
    assert foto(repo) == prima
    assert git(repo, "config", "--local", "core.hooksPath") == ".husky"
    assert not (repo / ".metodo").exists() and not (repo / "deploy").exists()


def test_hooks_path_absent_before_is_absent_after(tmp_path):
    repo = progetto(tmp_path)
    installa(repo)
    assert togli(repo, "--conferma") == 0
    assert git(repo, "config", "--local", "core.hooksPath", ok=False) == ""


def test_no_file_the_ai_loads_still_names_the_metodo(tmp_path):
    repo = progetto(tmp_path)
    installa(repo)
    scrivi(repo, "CLAUDE.md", "@AGENTS.md\n\nUsa i tab.\n")
    commit(repo, "CLAUDE.md")
    assert togli(repo, "--conferma") == 0
    caricati = [f for pattern in AUTOCARICATI for f in repo.glob(pattern) if f.is_file()]
    assert [f.name for f in caricati] == ["CLAUDE.md"]
    assert "Usa i tab." in caricati[0].read_text(encoding="utf-8")
    assert not [f for f in caricati if CITA.search(f.read_text(encoding="utf-8")) or "@AGENTS.md" in f.read_text(encoding="utf-8")]


def test_code_list_documents_and_history_are_never_touched(tmp_path):
    miei = {LISTA: "# Lista\n", "docs/nota.md": "Metodo Yaoki\n", "KERNEL.md": "# Kernel\n"}
    repo = progetto(tmp_path, miei)
    installa(repo)
    storia = git(repo, "log", "--format=%H")
    assert togli(repo, "--conferma") == 0
    assert foto(repo) == {"src/app.py": b"print('ciao')\n", **{k: v.encode() for k, v in miei.items()}}
    assert git(repo, "log", "--format=%H") == storia


def test_commit_and_push_work_after_without_the_metodo(tmp_path):
    repo = progetto(tmp_path)
    installa(repo)
    remoto = tmp_path / "remoto.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remoto)], check=True)
    git(repo, "remote", "add", "origin", str(remoto))
    assert togli(repo, "--conferma") == 0
    commit(repo, "senza Metodo")
    git(repo, "push", "-q", "origin", "main")
    assert git(remoto, "rev-parse", "main") == git(repo, "rev-parse", "HEAD")


def test_it_works_without_git(tmp_path):
    repo = tmp_path / "senza"
    scrivi(repo, "nota.txt", "mia\n")
    assert myaoki.main([str(repo), "--imposta", "lingua=it"]) == 0
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    assert togli(repo, "--conferma") == 0
    assert foto(repo) == {"nota.txt": b"mia\n"}


# ------------------------------------------------------------------ sicurezza

def test_preview_shows_and_writes_nothing(tmp_path, capsys):
    repo = progetto(tmp_path, {LISTA: "# Lista\n"})
    installa(repo)
    prima = foto(repo)
    capsys.readouterr()
    assert togli(repo) == 0
    out = capsys.readouterr().out
    assert "AGENTS.md" in out and ".metodo/impostazioni.json" in out and "core.hooksPath" in out and "--conferma" in out
    assert LISTA in out  # cosa lascia
    assert foto(repo) == prima and git(repo, "config", "core.hooksPath") == "deploy/hooks"
    assert not (tmp_path / "copie").exists()


def test_backup_is_named_and_one_command_puts_everything_back(tmp_path, capsys):
    repo = progetto(tmp_path, {"AGENTS.md": "Le mie regole.\n"})
    installa(repo)
    con_metodo = foto(repo)
    capsys.readouterr()
    assert togli(repo, "--conferma") == 0
    copia = next((tmp_path / "copie").iterdir())
    out = capsys.readouterr().out
    assert copia.as_posix() in out and "--rimetti" in out
    assert myaoki.main([str(repo), "--rimetti"]) == 0
    assert foto(repo) == con_metodo
    assert git(repo, "config", "core.hooksPath") == "deploy/hooks"


def test_putting_back_never_overwrites_later_work(tmp_path, capsys):
    repo = progetto(tmp_path)
    installa(repo)
    assert togli(repo, "--conferma") == 0
    scrivi(repo, "AGENTS.md", "scritto dopo\n")
    dopo = foto(repo)
    capsys.readouterr()
    assert myaoki.main([str(repo), "--rimetti"]) == 1
    assert "AGENTS.md" in capsys.readouterr().out
    assert foto(repo) == dopo


def guasto_al(monkeypatch, n: int) -> None:
    """The n-th file operation of the uninstall fails, like a file held open by another program."""
    vero, conta = disinstalla.esegui, {"n": 0}

    def rotto(op):
        conta["n"] += 1
        if conta["n"] == n:
            raise PermissionError("file in uso")
        vero(op)
    monkeypatch.setattr(disinstalla, "esegui", rotto)


@pytest.mark.parametrize("n", [1, 7])
def test_a_fault_halfway_leaves_everything_as_it_was(tmp_path, monkeypatch, capsys, n):
    repo = progetto(tmp_path, {"AGENTS.md": "Le mie regole.\n"})
    installa(repo)
    prima = foto(repo)
    guasto_al(monkeypatch, n)
    capsys.readouterr()
    assert togli(repo, "--conferma") == 1
    assert "file in uso" in capsys.readouterr().out
    assert foto(repo) == prima and git(repo, "config", "core.hooksPath") == "deploy/hooks"


def test_after_a_power_cut_halfway_the_next_run_recovers_and_finishes(tmp_path, monkeypatch):
    repo = progetto(tmp_path, {"AGENTS.md": "Le mie regole.\n"})
    originale = foto(repo)
    installa(repo)
    with monkeypatch.context() as m:
        guasto_al(m, 7)
        m.setattr(disinstalla, "ripristina", lambda *a, **k: ["spento"])  # il PC si spegne: nessuno rimette a posto
        assert togli(repo, "--conferma") == 1
    assert foto(repo) != originale
    assert togli(repo, "--conferma") == 0
    assert foto(repo) == originale


def test_if_the_backup_fails_nothing_is_touched(tmp_path, monkeypatch):
    repo = progetto(tmp_path)
    installa(repo)
    prima = foto(repo)
    scrivi(tmp_path, "copie", "un file al posto della cartella\n")
    assert togli(repo, "--conferma") == 1
    assert foto(repo) == prima and git(repo, "config", "core.hooksPath") == "deploy/hooks"


def test_uncommitted_changes_in_files_to_remove_stop_it(tmp_path, capsys):
    repo = progetto(tmp_path)
    installa(repo)
    scrivi(repo, ".metodo/impostazioni.json", '{"lingua": "it", "pilota": "nuovo"}\n')
    prima = foto(repo)
    capsys.readouterr()
    assert togli(repo, "--conferma") == 1
    assert ".metodo/impostazioni.json" in capsys.readouterr().out
    assert foto(repo) == prima


def test_uncommitted_changes_elsewhere_do_not_stop_it(tmp_path):
    repo = progetto(tmp_path)
    installa(repo)
    scrivi(repo, "src/app.py", "print('in corso')\n")
    assert togli(repo, "--conferma") == 0
    assert (repo / "src/app.py").read_text(encoding="utf-8") == "print('in corso')\n"


def test_never_committed_copies_are_removed_but_never_committed_work_stops_it(tmp_path, capsys):
    repo = progetto(tmp_path)
    prima = foto(repo)
    installa(repo, salva=False)
    scrivi(repo, ".metodo/checklist.json", '{"firme": ["fatte a mano"]}\n')
    capsys.readouterr()
    assert togli(repo, "--conferma") == 1
    assert ".metodo/checklist.json" in capsys.readouterr().out
    (repo / ".metodo/checklist.json").unlink()
    assert togli(repo, "--conferma") == 0
    assert foto(repo) == prima


def test_running_it_again_does_no_harm(tmp_path):
    repo = progetto(tmp_path)
    prima = foto(repo)
    installa(repo)
    assert togli(repo, "--conferma") == 0
    assert togli(repo, "--conferma") == 0
    assert foto(repo) == prima and len(list((tmp_path / "copie").iterdir())) == 1


def test_the_cache_python_leaves_after_a_commit_does_not_stop_it(tmp_path):
    """Found by the CI on 23/12: the hooks run Python, which writes `.metodo/__pycache__`: it is nobody's work."""
    repo = progetto(tmp_path)
    prima = foto(repo)
    installa(repo)
    cache = repo / ".metodo" / "__pycache__" / "guardia.cpython-312.pyc"
    cache.parent.mkdir(exist_ok=True)
    cache.write_bytes(b"cache")
    assert togli(repo, "--conferma") == 0
    assert foto(repo) == prima and not (repo / ".metodo").exists()


def test_a_generated_file_changed_by_hand_stays_and_is_listed(tmp_path, capsys):
    repo = progetto(tmp_path)
    installa(repo)
    mano = repo / ".claude/skills/lavoro/SKILL.md"
    mano.write_text(mano.read_text(encoding="utf-8") + "\nRiga mia.\n", encoding="utf-8", newline="\n")
    commit(repo, "a mano")
    testo = mano.read_bytes()
    capsys.readouterr()
    assert togli(repo, "--conferma") == 0
    assert ".claude/skills/lavoro/SKILL.md" in capsys.readouterr().out
    assert mano.read_bytes() == testo and not (repo / ".claude/skills/regia").exists()


def test_claude_settings_lose_only_what_belongs_to_the_metodo(tmp_path):
    mio = {"type": "command", "command": "echo mio"}
    suo = {"type": "command", "command": 'sh "$CLAUDE_PROJECT_DIR/_infra/metodo/lancia.sh" controlla_sigle_chat.py'}
    prima = {"permissions": {"allow": ["Bash(ls)", "Bash(sh _infra/metodo/lancia.sh _infra/metodo/suite.py)"], "deny": ["Read(.env)"]},
             "hooks": {"Stop": [{"hooks": [suo]}, {"hooks": [mio, suo]}], "PreToolUse": [{"matcher": "Bash", "hooks": [suo]}]}}
    repo = progetto(tmp_path, {".claude/settings.json": json.dumps(prima, indent=2) + "\n"})
    installa(repo)
    assert togli(repo, "--conferma") == 0
    assert json.loads((repo / ".claude/settings.json").read_text(encoding="utf-8")) == {
        "permissions": {"allow": ["Bash(ls)"], "deny": ["Read(.env)"]}, "hooks": {"Stop": [{"hooks": [mio]}]}}


def test_a_hook_of_the_project_that_calls_the_guards_stops_it_and_says_the_line(tmp_path, capsys):
    repo = progetto(tmp_path, {"deploy/hooks/pre-commit": "#!/bin/sh\necho mio\npython .metodo/guardia_prove.py || exit 1\n"})
    installa(repo)
    prima = foto(repo)
    capsys.readouterr()
    assert togli(repo, "--conferma") == 1
    assert "deploy/hooks/pre-commit:3" in capsys.readouterr().out
    assert foto(repo) == prima


def test_a_link_that_leads_outside_the_project_stops_it(tmp_path):
    repo = progetto(tmp_path)
    installa(repo)
    fuori = scrivi(tmp_path, "fuori.json", "{}\n")
    try:
        (repo / ".metodo/fuori.json").symlink_to(fuori)
    except OSError:
        pytest.skip("Windows senza il permesso di creare collegamenti")
    assert togli(repo, "--conferma") == 1
    assert fuori.is_file() and (repo / "AGENTS.md").is_file()


def test_the_root_of_the_metodo_is_refused():
    assert togli(ROOT) == 1
    assert (ROOT / "AGENTS.md").is_file()


# ------------------------------------------------------------------ il modo di lavorare: memoria, comando, file sopra il progetto

def memoria(repo: Path) -> Path:
    cartella = percorsi.memoria() / re.sub(r"[^A-Za-z0-9]", "-", str(repo.resolve())) / "memory"
    scrivi(cartella, "feedback_easy.md", "Con il Metodo Yaoki si risponde in modo Easy.\n")
    scrivi(cartella, "user_gusti.md", "Preferisce i tab.\n")
    scrivi(cartella, "MEMORY.md", "# Memory\n- [Easy](feedback_easy.md) — modo\n- [Gusti](user_gusti.md) — tab\n")
    return cartella


def test_memory_is_listed_and_not_touched_without_a_yes(tmp_path, capsys):
    repo = progetto(tmp_path)
    installa(repo)
    prima = foto(memoria(repo))
    capsys.readouterr()
    assert togli(repo, "--conferma") == 0
    out = capsys.readouterr().out
    assert "feedback_easy.md" in out and "user_gusti.md" not in out and "--memoria" in out
    assert foto(memoria(repo)) == prima


def test_memory_with_a_yes_loses_only_the_rules_of_the_metodo_and_can_come_back(tmp_path):
    repo = progetto(tmp_path)
    installa(repo)
    cartella = memoria(repo)
    prima = foto(cartella)
    assert togli(repo, "--conferma", "--memoria=feedback_easy.md") == 0
    assert foto(cartella) == {"user_gusti.md": prima["user_gusti.md"], "MEMORY.md": "# Memory\n- [Gusti](user_gusti.md) — tab\n".encode()}
    assert myaoki.main([str(repo), "--rimetti"]) == 0
    assert foto(cartella) == prima


def test_a_wrong_memory_name_stops_it(tmp_path):
    repo = progetto(tmp_path)
    installa(repo)
    memoria(repo)
    prima = foto(repo)
    assert togli(repo, "--conferma", "--memoria=user_gusti.md") == 1
    assert foto(repo) == prima


@pytest.mark.parametrize("altri, resta", [([], False), (["altro"], True)])
def test_the_command_goes_only_when_no_other_project_uses_it(tmp_path, monkeypatch, altri, resta):
    repo = progetto(tmp_path)
    installa(repo)
    gen_comandi.write(percorsi.comandi())
    monkeypatch.setattr(disinstalla, "altri_progetti", lambda r: altri)
    assert togli(repo, "--conferma") == 0
    assert (percorsi.comandi() / "myaoki.md").is_file() is resta


def test_a_metodo_above_the_project_is_told(tmp_path, capsys):
    scrivi(tmp_path, "CLAUDE.md", "# Metodo Yaoki\n@AGENTS.md\n")
    repo = progetto(tmp_path)
    installa(repo)
    capsys.readouterr()
    assert togli(repo, "--conferma") == 0
    assert (tmp_path / "CLAUDE.md").as_posix() in capsys.readouterr().out
    assert (tmp_path / "CLAUDE.md").is_file()


# ------------------------------------------------------------------ dal pannello, e scritto nel README

def manda(url: str, fields: dict) -> tuple[int, str]:
    try:
        with urllib.request.urlopen(url, data=urllib.parse.urlencode(fields).encode(), timeout=60) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


def test_from_the_panel_preview_then_confirm_with_the_same_result(tmp_path):
    repo = progetto(tmp_path, {"AGENTS.md": "Le mie regole.\n"})
    originale = foto(repo)
    installa(repo)
    con_metodo = foto(repo)
    p = pannello.Pannello(repo)
    p.start()
    try:
        indirizzo = p.url().replace("/?", "/disinstalla?")
        assert manda(p.base + "/disinstalla", {"azione": "conferma"})[0] == 403
        assert 'action="/disinstalla?t=' in p.render("")
        code, page = manda(indirizzo, {"azione": "anteprima"})
        assert code == 200 and ".metodo/impostazioni.json" in page and foto(repo) == con_metodo
        assert manda(indirizzo, {"azione": "conferma"})[0] == 200 and foto(repo) == originale
        assert manda(indirizzo, {"azione": "rimetti"})[0] == 200 and foto(repo) == con_metodo
    finally:
        p.stop()


@pytest.mark.parametrize("lingua, titolo", [("it", "## Disinstallare"), ("en", "## Uninstall")])
def test_the_readme_explains_it(lingua, titolo):
    text = (ROOT / esporta_metodo.readme(ROOT)[lingua]).read_text(encoding="utf-8")
    assert titolo in text
    sezione = text.split(titolo, 1)[1].split("\n## ", 1)[0]
    assert "--disinstalla --conferma" in sezione and "--rimetti" in sezione and "--memoria" in sezione
