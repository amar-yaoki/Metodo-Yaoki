"""N.17 passo 2 (lista METODO): Metodo portabile, testi e CI.

(a) nei testi ammessi (nucleo, README, moduli e altri `.md` di `_docs` fuori dagli archivi,
    `.claude/commands`, manuale `.tex`) nessuna riga lancia uno script con `py` come comando.
    L'espressione è quella del `git grep` del brief, più `py .metodo/…`, `py {{METODO}}/…` e
    `py $CLAUDE_PROJECT_DIR/…`, perché il pilota ha deciso una sola forma: `sh …/lancia.sh`;
(b) ogni riga col comando nuovo usa il lanciatore (`_infra/metodo/lancia.sh`, con `{{METODO}}/` o
    `$CLAUDE_PROJECT_DIR/` davanti quando c'era prima) e punta a uno script che esiste
    (`_infra/…`, `-m pytest`), oppure a una copia per repository (`.metodo/…`);
(c) `.github/workflows/metodo-macos.yml` esiste, gira su `macos-latest`, ha gli stessi percorsi
    di `metodo-windows.yml`, gli stessi passi di `metodo.yml`, nessun segreto e nessun deploy;
(d) la guardia di `test_portabile_n17.py` vede `os.environ["HOME"]` e `os.getenv("HOME")`,
    e non segnala `percorsi.py` (il solo posto ammesso per la cartella dell'utente).

Eccezioni motivate: nessuna, tranne le righe elencate in `LEFT_ON_PURPOSE` (oggi una sola, in
`CLAUDE.md`): la loro esatta forma è la chiave di riscrittura di `_infra/metodo/esporta_metodo.py`,
un `.py` vietato a questo passo; cambiare solo il testo rende rossi tre test dell'esportazione
(`test_esporta_d6`, `test_metodo_it_en_n34`, `test_suite_copia_n56`). Si tolgono al passo 3,
insieme alla chiave.
"""
import re
import sys
from pathlib import Path

METODO = Path(__file__).resolve().parents[1]
ROOT = METODO.parents[1]
TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(METODO))
sys.path.insert(0, str(TESTS))

ROOT_TEXTS = ("AGENTS.md", "AGENTS.en.md", "CLAUDE.md", "KERNEL.md", "README.md", "README.en.md", "README.it.md")
# In the public copy the English README has the main name (N.56): the lines left on purpose move with it.
COPY_NAMES = {"README.md": "README.it.md", "README.en.md": "README.md"} if (ROOT / "README.it.md").is_file() else {}
SKIP_DIRS = {"archive", "suite", "piano", "proposte"}
# La stessa espressione del brief (`py` seguito da `_infra`, `-3`, `-m`, `-c`, `$`), più il punto
# (`.metodo/…`, `./…`), `{{METODO}}/` e `$CLAUDE_PROJECT_DIR/`: una sola forma, mai due.
PY_COMMAND = re.compile(r"(^|[^a-zA-Z_./-])py +(_infra|-3|-m|-c|\$|\.|\{\{METODO\}\}/|\$CLAUDE_PROJECT_DIR/)")
# Il manuale `.tex` è generato da `gen_manuale.py` e ha i percorsi protetti da LaTeX
# (`\_\allowbreak{}infra/…`, `-\allowbreak{}-`): si tolgono le protezioni prima di leggere.
TEX_ESCAPE = re.compile(r"\\(allowbreak\{\}|[_&%$#{}])")
LAUNCHER = re.compile(r"sh +(\S*lancia\.sh) +(\S+)")
LAUNCHERS = {"_infra/metodo/lancia.sh", "{{METODO}}/_infra/metodo/lancia.sh",
             "$CLAUDE_PROJECT_DIR/_infra/metodo/lancia.sh"}
# Le righe con `py` che restano a questo passo: file -> pezzo che le riconosce. Ognuna ha un motivo
# scritto qui sopra nel docstring; una riga nuova e non elencata fa fallire il test.
LEFT_ON_PURPOSE = {
    "CLAUDE.md": ["Il vecchio CLAUDE.md globale (SCA R03, 178 righe)"],
    # Le due righe del Piano dentro il blocco `<!-- strati:inizio -->…<!-- strati:fine -->`: il testo
    # è scritto in `gen_strati.py` (vietato a questo passo) e i due README devono restare uguali a lui.
    "README.md": ["Il Piano (lo stato dei lavori) si apre con",
                  "Il Piano dei Piani (tutti i progetti, con i costi) si fa con"],
    "README.en.md": ["The Plan (the state of the work) opens with",
                     "The Plan of Plans (all projects, with their costs) is built with"],
    # Le stesse due righe nel manuale generato dai README (italiano soltanto).
    "_docs/manuale/METODO-YAOKI.tex": ["Il Piano (lo stato dei lavori) si apre con",
                                       "Il Piano dei Piani (tutti i progetti, con i costi) si fa con"],
}


def allowed_texts() -> list[Path]:
    """The texts the brief allows: the nucleus, the READMEs, the live `_docs` docs and the command."""
    out = [ROOT / name for name in ROOT_TEXTS]
    for path in sorted((ROOT / "_docs").rglob("*")):
        if path.suffix not in (".md", ".tex"):
            continue
        rel = path.relative_to(ROOT / "_docs")
        if rel.parts and rel.parts[0] in SKIP_DIRS:
            continue
        if path.name.startswith("ACCETTAZIONE-"):
            continue  # la riga della lista la aggiorna la Regia
        out.append(path)
    out += sorted((ROOT / ".claude" / "commands").glob("*.md"))
    return [p for p in out if p.is_file()]


def lines_of(path: Path) -> list[str]:
    """The lines of a text; in the `.tex` of the manual the LaTeX protections are removed first."""
    lines = path.read_text(encoding="utf-8").splitlines()
    if path.suffix == ".tex":
        lines = [TEX_ESCAPE.sub(lambda m: "" if m.group(1).startswith("allowbreak") else m.group(1), line)
                 for line in lines]
    return lines


def py_commands() -> list[str]:
    """One line per `py` command left in an allowed text."""
    out = []
    for path in allowed_texts():
        for number, line in enumerate(lines_of(path), 1):
            if PY_COMMAND.search(line):
                out.append(f"{path.relative_to(ROOT).as_posix()}:{number}: {line.strip()}")
    return out


def launcher_commands() -> list[tuple[str, int, str, str]]:
    """(file, line, launcher, first argument) for every `sh …lancia.sh …` in an allowed text."""
    out = []
    for path in allowed_texts():
        for number, line in enumerate(lines_of(path), 1):
            for match in LAUNCHER.finditer(line):
                out.append((path.relative_to(ROOT).as_posix(), number,
                            match.group(1), match.group(2).rstrip("`.,;:)}")))
    return out


def allowed_leftovers() -> list[str]:
    """The `py` commands that stay on purpose: for each file, the lines that contain its markers."""
    out = []
    for name, markers in LEFT_ON_PURPOSE.items():
        rel = COPY_NAMES.get(name, name)
        if COPY_NAMES and not (ROOT / rel).is_file():
            continue  # the generated manual is not in the public copy
        for number, line in enumerate(lines_of(ROOT / rel), 1):
            if PY_COMMAND.search(line) and any(m in line for m in markers):
                out.append(f"{rel}:{number}: {line.strip()}")
    return out


def test_a_no_py_command_in_allowed_texts():
    left = sorted(py_commands())
    expected = sorted(allowed_leftovers())
    assert left == expected, {
        "non previste": sorted(set(left) - set(expected)),
        "previste e sparite": sorted(set(expected) - set(left)),
    }


def test_b_launcher_is_the_only_form_and_points_to_a_real_script():
    uses = launcher_commands()
    assert uses, "nessun comando col lanciatore nei testi ammessi"
    bad = []
    for rel, number, launcher, first in uses:
        if launcher not in LAUNCHERS:
            bad.append(f"{rel}:{number}: lanciatore {launcher!r}")
            continue
        if first.startswith("{{METODO}}/"):
            target = first[len("{{METODO}}/"):]
        elif first.startswith("$CLAUDE_PROJECT_DIR/"):
            target = first[len("$CLAUDE_PROJECT_DIR/"):]
        else:
            target = first
        if target.startswith("_infra/"):
            if not (ROOT / target).is_file():
                bad.append(f"{rel}:{number}: script mancante {target}")
        elif first == "-m":
            continue  # `-m pytest`: l'interprete sceglie il modulo, non un percorso
        elif target.startswith(".metodo/"):
            continue  # copia del lanciatore nei repository dei progetti, non in questo
        else:
            bad.append(f"{rel}:{number}: argomento non riconosciuto {first!r}")
    assert bad == []


def test_c_macos_workflow_exists_and_follows_the_rule():
    import test_ci_economica_u4 as ci

    macos = ROOT / ".github" / "workflows" / "metodo-macos.yml"
    assert macos.is_file(), "manca .github/workflows/metodo-macos.yml"
    text = macos.read_text(encoding="utf-8")
    assert "macos-latest" in text and "ubuntu-latest" not in text and "windows-latest" not in text
    assert "secrets." not in text
    assert not re.search(r"(?m)^\s*(deploy):", text), "nessun deploy nella CI macOS"
    on_macos = ci.triggers(text)
    on_windows = ci.triggers(ci.text(ci.WINDOWS))
    for event in ("push", "pull_request"):
        assert ci.listed(on_macos[event], "paths") == ci.listed(on_windows[event], "paths"), event
    assert ci.block(ci.text(ci.LINUX), "steps", 4) == ci.block(text, "steps", 4)


def test_d_guard_sees_home_and_skips_percorsi(tmp_path):
    import test_portabile_n17 as portabile

    for body in ('import os\nfrom pathlib import Path\nHOME = Path(os.environ["HOME"]) / ".claude"\n',
                 'import os\nfrom pathlib import Path\nHOME = Path(os.getenv("HOME")) / ".claude"\n'):
        probe = tmp_path / "prova.py"
        probe.write_text(body, encoding="utf-8")
        assert portabile.user_home_uses(probe), body
    offenders = []
    for path in sorted(portabile.METODO.rglob("*.py")):
        rel = path.relative_to(portabile.METODO).as_posix()
        if rel == "percorsi.py" or rel.startswith("tests/"):
            continue
        if portabile.user_home_uses(path):
            offenders.append(rel)
    assert "percorsi.py" not in offenders
