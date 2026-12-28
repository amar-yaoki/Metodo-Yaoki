"""M.1 (lista METODO): misura_contesto misura i caratteri di regole caricati (sempre / lavoro / Regia) e i permessi.

Albero finto: CLAUDE.md importa un file → «sempre» li conta tutti e due; un import mancante dà un avviso,
non un errore; il profilo lavoro contiene tutto «sempre»; la lista conta per intero o una riga sola;
i permessi finti sono contati giusti; --json è JSON valido.
"""
import pytest
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import misura_contesto as mc  # noqa: E402

LIST = "| ID | Criterio |\n|----|----|\n| A.1 | uno |\n| A.2 | due due due due |\n"


def tree(tmp_path: Path, claude: str = "# Ingresso\n@NUCLEO.md\n") -> Path:
    """A fake repository: CLAUDE.md importing NUCLEO.md, two modules, a list and a config."""
    (tmp_path / "CLAUDE.md").write_text(claude, encoding="utf-8")
    (tmp_path / "NUCLEO.md").write_text("Nucleo è qui. Scrivi a nome@example.com\n", encoding="utf-8")
    (tmp_path / "mod").mkdir()
    (tmp_path / "mod" / "lavoro.md").write_text("Lavoro: prove.\n", encoding="utf-8")
    (tmp_path / "mod" / "regia.md").write_text("Regia: brief.\n", encoding="utf-8")
    (tmp_path / "LISTA.md").write_text(LIST, encoding="utf-8")
    config = {
        "car_per_token": 3.5,
        "lista": "LISTA.md",
        "profili": {
            "sempre": {"ingressi": ["CLAUDE.md"], "obiettivo": 10},
            "lavoro": {"base": "sempre", "file": ["mod/lavoro.md"], "lista": "riga", "obiettivo": 20000},
            "regia": {"base": "sempre", "file": ["mod/regia.md", "mod/lavoro.md"], "lista": "intera"},
        },
    }
    (tmp_path / "conf.json").write_text(json.dumps(config), encoding="utf-8")
    return tmp_path / "conf.json"


def chars(tmp_path: Path, *names: str) -> int:
    return sum(len((tmp_path / n).read_text(encoding="utf-8")) for n in names)


def test_always_follows_imports(tmp_path):
    result = mc.measure(tmp_path, mc.load_config(tree(tmp_path)))
    always = result["profili"]["sempre"]
    assert [f["percorso"] for f in always["file"]] == ["CLAUDE.md", "NUCLEO.md"]
    assert always["caratteri"] == chars(tmp_path, "CLAUDE.md", "NUCLEO.md")
    assert always["stima_token"] == round(always["caratteri"] / 3.5)
    assert always["entro_obiettivo"] is False and result["avvisi"] == []


def test_missing_import_is_a_warning(tmp_path):
    conf = tree(tmp_path, "# Ingresso\n@NUCLEO.md\n@manca/FILE.md\n")
    result = mc.measure(tmp_path, mc.load_config(conf))
    assert any("manca/FILE.md" in a for a in result["avvisi"])
    assert result["profili"]["sempre"]["caratteri"] == chars(tmp_path, "CLAUDE.md", "NUCLEO.md")


def test_imports_in_code_are_not_followed(tmp_path):
    conf = tree(tmp_path, "# Ingresso\n@NUCLEO.md\n`@mod/regia.md`\n```\n@mod/lavoro.md\n```\n")
    result = mc.measure(tmp_path, mc.load_config(conf))
    assert [f["percorso"] for f in result["profili"]["sempre"]["file"]] == ["CLAUDE.md", "NUCLEO.md"]


def test_work_contains_always_and_one_list_row(tmp_path):
    result = mc.measure(tmp_path, mc.load_config(tree(tmp_path)))
    always, work = result["profili"]["sempre"], result["profili"]["lavoro"]
    paths = [f["percorso"] for f in work["file"]]
    assert set(f["percorso"] for f in always["file"]) <= set(paths)
    longest = "| A.2 | due due due due |\n"
    header = "| ID | Criterio |\n|----|----|\n"
    assert work["caratteri"] == always["caratteri"] + chars(tmp_path, "mod/lavoro.md") + len(header + longest)
    assert work["entro_obiettivo"] is True


def test_work_row_of_a_given_point(tmp_path):
    result = mc.measure(tmp_path, mc.load_config(tree(tmp_path)), punto="A.1")
    work = result["profili"]["lavoro"]
    row = [f for f in work["file"] if f["percorso"].startswith("LISTA.md")][0]
    assert row["caratteri"] == len("| ID | Criterio |\n|----|----|\n| A.1 | uno |\n")


def test_direction_reads_whole_list_once(tmp_path):
    result = mc.measure(tmp_path, mc.load_config(tree(tmp_path)))
    direction = result["profili"]["regia"]
    assert direction["caratteri"] == chars(tmp_path, "CLAUDE.md", "NUCLEO.md", "mod/regia.md", "mod/lavoro.md", "LISTA.md")
    assert direction["obiettivo"] is None and direction["entro_obiettivo"] is None


def test_permissions_counted(tmp_path):
    f = tmp_path / "settings.json"
    f.write_text(json.dumps({"permissions": {
        "allow": ["Bash(git status*)", "Bash(git push *)", "Bash(git add *)"],
        "deny": ["Bash(*--no-verify*)"], "ask": ["Bash(rm *)", "Bash(mv *)"]}}), encoding="utf-8")
    p = mc.permissions(f)
    assert (p["consenti"], p["nega"], p["chiedi"]) == (3, 1, 2)
    assert p["pericolosi"] == 2


def test_permissions_missing_file(tmp_path):
    assert mc.permissions(tmp_path / "manca.json")["presente"] is False


def test_json_output_is_valid(tmp_path, capsys):
    conf = tree(tmp_path)
    assert mc.main(["--radice", str(tmp_path), "--config", str(conf), "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert set(data["profili"]) == {"sempre", "lavoro", "regia"}
    assert data["permessi"][0]["presente"] is False


def test_text_output_in_italian(tmp_path, capsys):
    conf = tree(tmp_path)
    assert mc.main(["--radice", str(tmp_path), "--config", str(conf)]) == 0
    out = capsys.readouterr().out
    assert "sempre" in out and "caratteri" in out and "stima" in out and "ESITO" in out


def test_real_config_has_the_three_profiles():
    if not (mc.ROOT / "_docs/ACCETTAZIONE-METODO-R01-11_10_2026.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/ACCETTAZIONE-METODO-R01-11_10_2026.md")
    config = mc.load_config(mc.CONFIG)
    assert set(config["profili"]) == {"sempre", "lavoro", "regia"}
    result = mc.measure(mc.ROOT, config)
    assert result["profili"]["sempre"]["caratteri"] > 0 and result["avvisi"] == []
