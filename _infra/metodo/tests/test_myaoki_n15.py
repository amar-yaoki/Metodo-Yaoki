"""N.15 (lista METODO): `myaoki.py` avvia e allinea un progetto, per qualsiasi IA o persona.

Metodo assente: solo lettura, propone le impostazioni, scrive solo con --imposta. Metodo presente: dice cosa è indietro,
--allinea mostra e non scrive, --allinea --conferma scrive solo le copie del Metodo di quel repository.
Lingua (N.34 con N.49): senza impostazioni i comandi e le copie sono in inglese; il progetto di prova «presente»
dice `lingua: it`, così le righe italiane restano controllate parola per parola.
"""
import pytest
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import myaoki  # noqa: E402


def snapshot(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and ".git" not in p.parts}


def make_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "prog"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    return repo


def make_metodo_repo(tmp_path: Path) -> Path:
    repo = make_repo(tmp_path)
    (repo / ".metodo").mkdir()
    (repo / ".metodo" / "impostazioni.json").write_text(json.dumps({"lingua": "it"}), encoding="utf-8")
    (repo / ".metodo" / "tipo_giro.py").write_text("# vecchia\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text("vecchio nucleo\n", encoding="utf-8")
    return repo


def test_absent_metodo_reads_only_and_proposes(tmp_path, capsys):
    repo = make_repo(tmp_path)
    before = snapshot(repo)
    code = myaoki.main([str(repo)])
    out = capsys.readouterr().out
    assert code == 0 and "Method absent" in out  # no settings: English (N.49)
    assert "ACCEPTANCE list" in out and "pilota" in out and "risposte" in out  # what is missing + proposed settings
    assert snapshot(repo) == before and not (repo / ".metodo").exists()


def test_imposta_writes_only_the_settings_file(tmp_path):
    repo = make_repo(tmp_path)
    assert myaoki.main([str(repo), "--imposta", "pilota=Pilota", "risposte=dettagliate", "tetto_spesa_eur_mese=120", "metafore=no"]) == 0
    assert sorted(snapshot(repo)) == [".metodo/impostazioni.json"]
    got = json.loads((repo / ".metodo" / "impostazioni.json").read_text(encoding="utf-8"))
    assert got["pilota"] == "Pilota" and got["risposte"] == "dettagliate" and got["tetto_spesa_eur_mese"] == 120 and got["metafore"] is False


def test_imposta_refuses_invalid_and_loosening_values_without_writing(tmp_path, capsys):
    repo = make_repo(tmp_path)
    assert myaoki.main([str(repo), "--imposta", "risposte=lunghe"]) == 1
    assert myaoki.main([str(repo), "--imposta", "verificato_da_ia=si"]) == 1
    assert "non si può allentare" in capsys.readouterr().out
    assert snapshot(repo) == {}


def test_missing_folder_exits_2(tmp_path):
    assert myaoki.main([str(tmp_path / "non-esiste")]) == 2


def test_present_and_behind_lists_copies_and_rules_and_does_not_write(tmp_path, capsys):
    if not (ROOT / "_docs/ACCETTAZIONE-METODO-R01-11_10_2026.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/ACCETTAZIONE-METODO-R01-11_10_2026.md")
    repo = make_metodo_repo(tmp_path)
    before = snapshot(repo)
    assert myaoki.main([str(repo)]) == 0
    out = capsys.readouterr().out
    assert "Metodo presente" in out and "AGENTS.md" in out and "vecchia" in out and "G.26" in out and "allineo o lascio così" in out
    assert snapshot(repo) == before


def test_allinea_without_conferma_shows_and_does_not_write(tmp_path, capsys):
    repo = make_metodo_repo(tmp_path)
    before = snapshot(repo)
    assert myaoki.main([str(repo), "--allinea"]) == 0
    out = capsys.readouterr().out
    assert "cambierebbe" in out and "AGENTS.md" in out and "--conferma" in out
    assert snapshot(repo) == before


def test_allinea_conferma_writes_only_metodo_copies(tmp_path, capsys):
    repo = make_metodo_repo(tmp_path)
    (repo / "codice.py").write_text("x = 1\n", encoding="utf-8")
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    assert (repo / "AGENTS.md").read_text(encoding="utf-8").startswith("<!-- GENERATO da AGENTS.md")
    assert (repo / ".claude" / "skills").is_dir()
    assert (repo / ".metodo" / "tipo_giro.py").read_text(encoding="utf-8").startswith("# GENERATO")
    assert (repo / "codice.py").read_text(encoding="utf-8") == "x = 1\n"
    allowed = ("AGENTS.md", ".claude/skills/", ".metodo/", "deploy/hooks/", "codice.py")
    assert all(f.startswith(allowed) for f in snapshot(repo))
    assert not (repo / "KERNEL.md").exists()  # the project's own files are never invented
    capsys.readouterr()
    myaoki.main([str(repo), "--json"])
    data = json.loads(capsys.readouterr().out)
    assert all(c["stato"] == "fresca" for c in data["copie"])


def test_always_prints_the_plan_path(tmp_path, capsys):
    repo = make_metodo_repo(tmp_path)
    myaoki.main([str(repo)])
    assert "Piano" in capsys.readouterr().out


def test_json_output_is_machine_readable(tmp_path, capsys):
    repo = make_metodo_repo(tmp_path)
    myaoki.main([str(repo), "--json"])
    data = json.loads(capsys.readouterr().out)
    assert data["metodo"] == "presente" and any(c["stato"] != "fresca" for c in data["copie"])


def test_command_calls_the_script():
    text = (ROOT / ".claude" / "commands" / "myaoki.md").read_text(encoding="utf-8")
    assert "_infra/metodo/myaoki.py" in text and "--imposta" in text and "{{METODO}}" in text


def test_rules_mention_the_settings():
    for f in ("AGENTS.md", "_docs/metodo/sessione-memoria/SKILL.md", "_docs/metodo/regia/SKILL.md"):
        assert ".metodo/impostazioni.json" in (ROOT / f).read_text(encoding="utf-8"), f


def test_allinea_senza_impostazioni_scrive_in_inglese_e_salva_inglese(tmp_path, capsys):
    """N.34 con N.49: senza impostazioni la lingua è l'inglese, per le copie e per le impostazioni che --allinea crea."""
    repo = make_repo(tmp_path)
    (repo / ".metodo").mkdir()
    (repo / "AGENTS.md").write_text("vecchio nucleo\n", encoding="utf-8")
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    capsys.readouterr()
    assert (repo / "AGENTS.md").read_text(encoding="utf-8").startswith("<!-- GENERATED from AGENTS.md")
    salvate = json.loads((repo / ".metodo" / "impostazioni.json").read_text(encoding="utf-8"))
    assert salvate.get("lingua", "en") == "en", salvate
