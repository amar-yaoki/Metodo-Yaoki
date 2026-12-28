"""N.18 (lista METODO): `--allinea` porta le impostazioni del progetto.

Se `.metodo/impostazioni.json` manca, `--allinea` lo elenca tra le cose che scriverebbe e
`--allinea --conferma` lo scrive con i valori predefiniti; se c'è già, resta identico byte per
byte, anche con valori diversi dai predefiniti. `--allinea` senza `--conferma` non scrive niente.
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import impostazioni  # noqa: E402
import myaoki  # noqa: E402

SETTINGS = Path(".metodo") / "impostazioni.json"
CUSTOM = {
    "pilota": "Pilota Uno", "progetto": "Prova", "metafore": False, "risposte": "dettagliate",
    "aree": {"ui": False}, "manuale": "manuale.md", "lingua": "en",
    "tetto_spesa_eur_mese": 42, "consigli_risparmio": False, "ia_economica": False,
}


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
    (repo / ".metodo" / "tipo_giro.py").write_text("# vecchia\n", encoding="utf-8")
    (repo / "AGENTS.md").write_text("vecchio nucleo\n", encoding="utf-8")
    return repo


def write_custom_settings(repo: Path) -> Path:
    """A valid settings file in a compact form: any rewrite would change its bytes."""
    f = repo / SETTINGS
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(CUSTOM, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")
    return f


def fresh_copies_without_settings(tmp_path: Path) -> Path:
    """A Metodo repo whose copies are fresh but whose settings file is missing."""
    repo = make_metodo_repo(tmp_path)
    myaoki.write_copies(repo)
    if (repo / SETTINGS).exists():
        (repo / SETTINGS).unlink()
    return repo


def test_allinea_lists_missing_settings_without_writing(tmp_path, capsys):
    repo = make_metodo_repo(tmp_path)
    before = snapshot(repo)
    assert myaoki.main([str(repo), "--allinea"]) == 0
    out = capsys.readouterr().out
    assert "impostazioni.json" in out
    assert not (repo / SETTINGS).exists()
    assert snapshot(repo) == before


def test_allinea_conferma_writes_default_settings(tmp_path):
    repo = make_metodo_repo(tmp_path)
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    got = repo / SETTINGS
    assert got.is_file()
    assert impostazioni.load(repo) == impostazioni.defaults()
    expected = json.dumps(impostazioni.validate(impostazioni.DEFAULTS), ensure_ascii=False, indent=2) + "\n"
    assert got.read_text(encoding="utf-8") == expected


def test_allinea_lists_missing_settings_when_copies_are_fresh(tmp_path, capsys):
    repo = fresh_copies_without_settings(tmp_path)
    assert myaoki.main([str(repo), "--allinea"]) == 0
    out = capsys.readouterr().out
    assert "impostazioni.json" in out
    assert not (repo / SETTINGS).exists()


def test_allinea_conferma_writes_settings_when_copies_are_fresh(tmp_path):
    repo = fresh_copies_without_settings(tmp_path)
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    assert (repo / SETTINGS).is_file()
    assert impostazioni.load(repo) == impostazioni.defaults()


def test_allinea_conferma_never_touches_existing_settings(tmp_path, capsys):
    repo = make_metodo_repo(tmp_path)
    settings = write_custom_settings(repo)
    before = settings.read_bytes()
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    out = capsys.readouterr().out
    assert "impostazioni.json" not in out
    assert settings.read_bytes() == before


def test_allinea_without_conferma_never_touches_existing_settings(tmp_path, capsys):
    repo = make_metodo_repo(tmp_path)
    settings = write_custom_settings(repo)
    before = settings.read_bytes()
    assert myaoki.main([str(repo), "--allinea"]) == 0
    capsys.readouterr()
    assert settings.read_bytes() == before


def test_allinea_keeps_existing_settings_when_copies_are_fresh(tmp_path, capsys):
    repo = make_metodo_repo(tmp_path)
    settings = write_custom_settings(repo)
    before = settings.read_bytes()
    myaoki.write_copies(repo)
    assert myaoki.main([str(repo), "--allinea", "--conferma"]) == 0
    out = capsys.readouterr().out
    assert "Everything aligned" in out  # CUSTOM says lingua en (N.34 with N.49)
    assert settings.read_bytes() == before
