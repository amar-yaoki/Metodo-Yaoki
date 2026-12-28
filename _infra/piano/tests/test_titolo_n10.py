"""N.10 (lista METODO): ogni punto si cita come «ID — titolo breve»; il Piano mostra il titolo accanto alla sigla.

La colonna «Titolo» è facoltativa e si trova per nome dell'intestazione, in qualsiasi posizione.
Senza colonna tutto resta come prima; con la colonna, un punto senza titolo dà un avviso.
Le guardie G.1 e P.10 leggono una lista con la colonna come oggi (stesse regole, stessi esiti).
"""
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE.parents[2] / "metodo"))
import gen_piani  # noqa: E402
import gen_piano  # noqa: E402
import guardia  # noqa: E402
import guardia_prove  # noqa: E402

CON = """# ACCETTAZIONE PROVA R01

## Rotta — ordine di lavoro

- 1. Fase A: A.1 → A.2

## Fase A

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| A.1 | Sigla sempre con titolo | ogni punto si cita con il titolo | processo | provato | 15/10 | criterio · test:x.py | |
| A.2 | | punto ancora senza titolo | processo | in lavorazione | 15/10 | criterio | |
"""

SENZA = """# ACCETTAZIONE PROVA R01

## Rotta — ordine di lavoro

- 1. Fase A: A.1 → A.2

## Fase A

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| A.1 | ogni punto si cita con il titolo | processo | provato | 15/10 | criterio · test:x.py | |
| A.2 | punto ancora senza titolo | processo | in lavorazione | 15/10 | criterio | |
"""

SPOSTATA = """# ACCETTAZIONE PROVA R01

## Fase A

| ID | Criterio | Tipo | Stato | Data | Prove | Note | Titolo |
|---|---|---|---|---|---|---|---|
| A.1 | ogni punto si cita con il titolo | processo | provato | 15/10 | criterio · test:x.py | nota | Sigla sempre con titolo |
"""


def items(md: str) -> dict:
    return {it["id"]: it for sec in gen_piano.parse(md)["sections"] for it in sec["items"]}


def test_title_column_gives_id_dash_title():
    it = items(CON)["A.1"]
    assert it["titolo"] == "Sigla sempre con titolo"
    assert it["etichetta"] == "A.1 — Sigla sempre con titolo"
    assert it["criterio"] == "ogni punto si cita con il titolo" and it["stato"] == "provato"


def test_list_without_column_is_read_as_today():
    it = items(SENZA)
    assert it["A.1"]["titolo"] is None and it["A.1"]["etichetta"] == "A.1"
    assert it["A.1"]["criterio"] == "ogni punto si cita con il titolo"
    assert it["A.1"]["prove"] == ["criterio", "test:x.py"]
    assert not any("senza titolo" in w for w in gen_piano.warnings(gen_piano.parse(SENZA)))


def test_column_found_by_name_in_any_position():
    it = items(SPOSTATA)["A.1"]
    assert it["etichetta"] == "A.1 — Sigla sempre con titolo"
    assert it["note"] == "nota" and it["prove"] == ["criterio", "test:x.py"]


def test_missing_title_warns_only_in_lists_with_the_column():
    w = gen_piano.warnings(gen_piano.parse(CON))
    assert any(x.startswith("A.2: punto senza titolo") for x in w)
    assert not any(x.startswith("A.1") and "senza titolo" in x for x in w)


def test_piano_template_shows_the_label_wherever_an_id_appears():
    page = gen_piano.TEMPLATE.read_text(encoding="utf-8")
    # «Ti serve decidere», «Attendono la tua verifica», «Chi ha lavorato»: «ID — Titolo»
    assert page.count("esc(lab(i))") >= 3
    assert "const lab = i => i.etichetta || i.id" in page
    # each item: the ID in its column, the title right next to it (start of the text)
    assert '<span class="id">${esc(i.id)}</span>' in page
    assert re.search(r'<span class="crit">\$\{i\.titolo \? `<b class="ttl">— \$\{esc\(i\.titolo\)\}</b>', page)


def test_piano_dei_piani_shows_id_dash_title(tmp_path):
    (tmp_path / "_docs").mkdir()
    (tmp_path / "_docs" / "ACCETTAZIONE-METODO-R01-11_10_2026.md").write_text(CON, encoding="utf-8")
    page = gen_piani.render(gen_piani.collect(tmp_path), tmp_path / "_docs" / "piano", "oggi")
    assert "A.1 — Sigla sempre con titolo" in page
    assert re.search(r'class="id">A\.2</span>', page)  # no title: the bare ID


# --- the guards read a list with the column exactly as today ---

PATH = "_docs/ACCETTAZIONE-PROVA-R01-12_10_2026.md"


def git(repo: Path, *a: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *a], check=True, capture_output=True, text=True).stdout


def repo(tmp_path: Path, text: str) -> Path:
    tmp_path.mkdir(parents=True, exist_ok=True)
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "t@t")
    git(tmp_path, "config", "user.name", "t")
    (tmp_path / "x.py").write_text("", encoding="utf-8")
    f = tmp_path / PATH
    f.parent.mkdir(parents=True)
    f.write_text(text, encoding="utf-8")
    git(tmp_path, "add", "-A")
    git(tmp_path, "commit", "-q", "--no-gpg-sign", "-m", "base")
    return tmp_path


def stage(r: Path, old: str, new: str) -> None:
    f = r / PATH
    f.write_text(f.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
    git(r, "add", PATH)


def test_g1_same_verdict_with_the_column(tmp_path):
    conf, today = {"blocco_dal": "2026-10-01"}, date(2026, 10, 20)
    for name, text in (("con_colonna", CON), ("senza_colonna", SENZA)):
        r = repo(tmp_path / name, text)
        stage(r, "| in lavorazione | 15/10 |", "| provato | 16/10 |")
        assert guardia.check_commit(r, "x\n\nPunto: A.2\n", conf, today).action == "consenti"
        d = guardia.check_commit(r, "x\n\nPunto: A.1\n", conf, today)
        assert d.action == "blocca" and "A.2" in d.reason


def test_p10_same_verdict_with_the_column(tmp_path):
    for name, text in (("con_colonna", CON), ("senza_colonna", SENZA)):
        r = repo(tmp_path / name, text)
        stage(r, "| in lavorazione | 15/10 | criterio |", "| provato | 16/10 | criterio · test:manca.py · giro:prova |")
        blocks, _ = guardia_prove.check_staged(r, fetch=lambda run_id: None)
        assert len(blocks) == 1 and "A.2" in blocks[0] and "test:manca.py" in blocks[0]
