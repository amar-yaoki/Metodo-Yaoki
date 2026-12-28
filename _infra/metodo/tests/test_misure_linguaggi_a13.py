"""A.13 (lista METODO): misure del codice per ogni linguaggio.

`misura_aree.py` conta solo i file seguiti da git, mai quelli generati, e per ogni linguaggio che trova dice i file e la
misura del suo strumento; se lo strumento manca dice quale, mai una riga vuota.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "_infra" / "metodo"))
import misura_aree  # noqa: E402

FILES = {
    "app/a.php": "<?php\nfunction a() { return 1; }\n", "app/b.vue": "<style>a{color:#fff}</style>\n",
    "app/c.py": "x = 1\n", "app/d.c": "int d(void) { return 1; }\n", "app/e.cpp": "int e() { return 1; }\n",
    "app/f.rb": "def f\n  1\nend\n", "app/g.ex": "defmodule G do\nend\n", "docs/h.md": "# h\n",
    "generato/i.js": "const i = '#123456';\n", ".gitattributes": "generato/** linguist-generated\n",
    ".gitignore": "public/build/\n",
}


def project(tmp_path: Path, git: bool = True) -> Path:
    for rel, text in FILES.items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text(text, encoding="utf-8")
    if git:
        subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
        subprocess.run(["git", "-C", str(tmp_path), "add", "-A"], check=True, capture_output=True)
    built = tmp_path / "public" / "build"
    built.mkdir(parents=True)
    (built / "app.js").write_text("const c = '#abcdef'; try { x() } catch (e) {}\n", encoding="utf-8")
    return tmp_path


def values(root: Path) -> dict[str, tuple[str, str]]:
    return {name: (val, how) for name, val, how in misura_aree.rows(root)}


def test_solo_i_file_di_git_mai_i_generati(tmp_path):
    got = values(project(tmp_path))
    assert got["colori fissi"][0] == "1"
    assert got["catch vuoti"][0] == "0"


def test_un_progetto_con_il_repository_in_una_sottocartella(tmp_path):
    """PJ-<nome>/app ha il suo git: misurare PJ-<nome> non dà zero file."""
    project(tmp_path / "app-repo")
    assert values(tmp_path)["colori fissi"][0] == "1"


def test_senza_git_si_leggono_i_file(tmp_path):
    assert values(project(tmp_path, git=False))["colori fissi"][0] == "3"


def test_ogni_linguaggio_ha_la_sua_riga(tmp_path, monkeypatch):
    monkeypatch.setattr(misura_aree, "tool", lambda cmd, root: None)
    got = values(project(tmp_path))
    rows = {name.split(" ", 1)[1]: v for name, v in got.items() if name.startswith("language ")}
    assert set(rows) == {"PHP", "Vue", "Python", "C", "C++", "Ruby", "Elixir"}
    for language, (value, how) in rows.items():
        assert value.strip() and how.strip(), language
        assert not value.isdigit(), f"{language}: uno strumento che manca non è un numero"
    assert "lizard" in rows["PHP"][0] and "lizard" in rows["Ruby"][0] and "radon" in rows["Python"][0]
    assert "Elixir" in rows["Elixir"][0], "un linguaggio senza strumento conosciuto si dice, non si salta"


def test_con_lo_strumento_c_e_il_numero(tmp_path, monkeypatch):
    calls = []

    def fake(cmd, root):
        calls.append(cmd)
        return "a.php:2: warning: a has 1 NLOC, 12 CCN\n" if cmd[0] == "lizard" and "php" in cmd else ""
    monkeypatch.setattr(misura_aree, "tool", fake)
    got = values(project(tmp_path))
    assert got["language PHP"][0] == "1" and got["language Ruby"][0] == "0"
    assert not any("public" in part for cmd in calls for part in cmd)
