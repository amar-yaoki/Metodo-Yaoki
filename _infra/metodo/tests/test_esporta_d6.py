"""D.6 (lista METODO): esporta il Metodo pubblicabile in una cartella a parte.

Criterio: `sh _infra/metodo/lancia.sh _infra/metodo/esporta_metodo.py --dest <cartella>` copia in <cartella> solo
nucleo, moduli, script e una lista ACCETTAZIONE vuota; niente progetti, clienti o memoria;
la guida `README.md` della copia cita solo percorsi che esistono nella copia.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "_infra" / "metodo" / "esporta_metodo.py"

MUST_HAVE = (
    "AGENTS.md",
    "CLAUDE.md",
    "KERNEL.md",
    "README.md",
    "_docs/metodo/regia/SKILL.md",
    "_infra/metodo/gen_agents.py",
    "_infra/piano/gen_piano.py",
    ".githooks/pre-commit",
    "_docs/ACCETTAZIONE-PROGETTO-R01.md",
)
FORBIDDEN_PREFIXES = ("PJ-", "REF-", "_backup-claude-memory", "_interchange",
                      "_docs/archive", "_docs/proposte", "_docs/piano")
TABLE_HEADER = "| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |"
POINT_ROW = re.compile(r"^\|\s*[A-Z]+\.\d+", re.M)
README_PATH = re.compile(r"`((?:_infra|_docs|\.claude|\.githooks)/[^\s`<>*]+|AGENTS\.md|CLAUDE\.md)`")


def run(*args: str) -> subprocess.CompletedProcess:
    """Esegue lo script con gli argomenti dati (senza farlo se non esiste)."""
    assert SCRIPT.exists(), SCRIPT
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True, text=True)


def export(tmp_path: Path) -> Path:
    """Esporta il Metodo in una cartella temporanea e ritorna la destinazione."""
    dest = tmp_path / "export"
    result = run("--dest", str(dest))
    assert result.returncode == 0, result.stderr
    return dest


def paths(root: Path) -> list[str]:
    """Tutti i percorsi (cartelle e file) della copia, relativi alla radice, con barre dritte."""
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        here = Path(dirpath)
        for name in dirnames + filenames:
            found.append((here / name).relative_to(root).as_posix())
    return found


def test_missing_dest_is_2():
    assert run().returncode == 2


def test_dest_inside_repo_is_2_and_writes_nothing():
    dest = ROOT / "_d6_export_should_not_exist"
    try:
        assert run("--dest", str(dest)).returncode == 2
        assert not dest.exists()
    finally:
        if dest.exists():
            shutil.rmtree(dest)


def test_copy_has_the_allowed_files(tmp_path):
    dest = export(tmp_path)
    missing = [p for p in MUST_HAVE if not (dest / p).exists()]
    assert missing == [], missing


def test_copy_has_no_project_or_private_paths(tmp_path):
    dest = export(tmp_path)
    found = paths(dest)
    assert [p for p in found if p.startswith(FORBIDDEN_PREFIXES)] == []
    assert [p for p in found if "__pycache__" in p.split("/")] == []
    assert [p for p in found if p.startswith(".claude/settings") and p.endswith(".json")] == []
    assert [p for p in found if Path(p).name.startswith(".env")] == []
    lists = sorted(Path(p).name for p in found if Path(p).name.startswith("ACCETTAZIONE-"))
    assert lists == ["ACCETTAZIONE-PROGETTO-R01.md"], lists


def test_empty_list_has_the_table_header_and_no_points(tmp_path):
    dest = export(tmp_path)
    text = (dest / "_docs" / "ACCETTAZIONE-PROGETTO-R01.md").read_text(encoding="utf-8")
    assert TABLE_HEADER in text
    assert POINT_ROW.search(text) is None, POINT_ROW.findall(text)


def test_readme_cites_only_paths_that_exist_in_the_copy(tmp_path):
    dest = export(tmp_path)
    readme = (dest / "README.md").read_text(encoding="utf-8")
    cited = README_PATH.findall(readme)
    assert cited
    missing = [p for p in cited if not (dest / p.rstrip("/")).exists()]
    assert missing == [], missing


# ---- D.6 parte 2: testi pubblicabili ----------------------------------------------------------
import pytest  # noqa: E402

NOME_RX = re.compile("Am" + "ar")
DATE = re.compile(r"\d{1,2}/\d{1,2}")
RULE_FILES = ("AGENTS.md", "_docs/metodo/collaborazione-ia/BRIEF.md")
SCA_PATH = "_docs/" + "SCA.md"
LOCAL_ROOT = re.compile(r"C:(?:\\{1,2}|/)projects", re.I)


def rule_files(root: Path) -> list[str]:
    """AGENTS.md, i moduli SKILL.md e il BRIEF.md di collaborazione-ia, relativi alla radice."""
    found = list(RULE_FILES)
    found += sorted(p.relative_to(root).as_posix() for p in (root / "_docs" / "metodo").glob("*/SKILL.md"))
    return found


def exported_text_files(dest: Path):
    """Coppie (percorso relativo, testo) di tutti i file di testo della copia."""
    for rel in paths(dest):
        p = dest / rel
        if p.is_file():
            try:
                yield rel, p.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue


def amar_is_allowed(line: str, m: re.Match) -> bool:
    """Il nome dell'autore resta solo: nome completo, riga «Pilota: qui <nome>», nota datata (gg/mm vicino)."""
    if line.startswith(" Amoretti", m.end()) or line[max(0, m.start() - 12): m.start()] == "Pilota: qui ":
        return True
    return bool(DATE.search(line[max(0, m.start() - 50): m.end() + 40]))


def test_amar_only_in_author_pilot_line_or_dated_notes(tmp_path):
    dest = export(tmp_path)
    bad = []
    for rel, text in exported_text_files(dest):
        for n, line in enumerate(text.splitlines(), 1):
            if any(not amar_is_allowed(line, m) for m in NOME_RX.finditer(line)):
                bad.append(f"{rel}:{n}")
    assert bad == [], bad


def test_copy_has_no_local_root_path_and_no_sca(tmp_path):
    dest = export(tmp_path)
    assert not (dest / "_docs" / ("SCA" + ".md")).exists()
    bad = [rel for rel, text in exported_text_files(dest) if LOCAL_ROOT.search(text) or SCA_PATH in text]
    assert bad == [], bad


def client_names() -> set[str]:
    """Nomi dei clienti, ricavati a ogni lancio dal checkout principale: cartelle PJ-*/REF-* e tabella PROGETTI.md."""
    out = subprocess.run(["git", "rev-parse", "--git-common-dir"], capture_output=True, text=True, cwd=ROOT)
    main = (ROOT / out.stdout.strip()).resolve().parent
    names = set()
    for d in list(main.glob("PJ-*")) + list(main.glob("REF-*")):
        rest = d.name.split("-", 1)[1]
        names.add(rest.split(".")[0])
        names.update(re.split(r"[-_.]", rest)[:1])
    registry = main / "_docs" / "PROGETTI.md"
    if registry.is_file():
        for line in registry.read_text(encoding="utf-8").splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if line.startswith("|") and len(cells) > 2 and not set(cells[0]) <= set("-: "):
                names.add(re.sub(r"\s*\(.*?\)", "", cells[1]).strip())
                if len(cells) > 3 and re.match(r"`?(PJ|REF)-", cells[3]):
                    names.add(re.split(r"[-_.]", cells[3].strip("`").split("-", 1)[1])[0])
    own = {"yaoki", NOME_RX.pattern.lower(), "progetto", "sigla"}  # N.35: the pilot's name is not written in clear in the code
    return {n for n in names if len(n) >= 4 and re.fullmatch(r"[A-Za-z][A-Za-z .]*", n) and n.lower() not in own}


def test_copy_has_no_client_names(tmp_path):
    names = client_names()
    if not names:
        pytest.skip("nessuna cartella PJ-*/REF-* nel checkout principale")
    dest = export(tmp_path)
    pattern = re.compile("|".join(re.escape(n) for n in names), re.I)
    bad = sorted({rel for rel, text in exported_text_files(dest) if pattern.search(text)})
    assert bad == [], bad


def test_copy_has_license_with_author_and_both_licenses(tmp_path):
    dest = export(tmp_path)
    text = (dest / "LICENSE").read_text(encoding="utf-8")
    assert "Amar Amoretti" in text and "CC BY 4.0" in text and "MIT License" in text
    assert "LICENSE" in (dest / "README.md").read_text(encoding="utf-8")


def test_nucleo_ingresso_e_skill_citano_solo_percorsi_che_esistono_nella_copia(tmp_path):
    """N.35: il repository pubblico basta a se stesso: ogni percorso citato da AGENTS.md, CLAUDE.md e dalle skill c'è."""
    dest = export(tmp_path)
    files = [dest / "AGENTS.md", dest / "CLAUDE.md", *sorted((dest / "_docs" / "metodo").glob("*/SKILL.md"))]
    cited = {}
    for f in files:
        for p in re.findall(r"`((?:_infra|_docs|\.claude|\.githooks|_backup-claude-memory)/[^\s`<>*]+)`", f.read_text(encoding="utf-8")):
            cited.setdefault(p.rstrip("/"), f.name)
    assert len(cited) > 10
    # Percorsi che le skill citano come file del progetto dell'utente o prodotti da uno script: nella copia non si spediscono.
    altrove = {".claude/CLAUDE.md", ".claude/settings.json", "_backup-claude-memory/sessioni/INDEX.md",
               "_docs/piano/PIANO-DEI-PIANI.html", "_docs/proposte"}
    missing = sorted(p for p in cited if p not in altrove and not (dest / p).exists())
    assert missing == [], missing
