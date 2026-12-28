"""P.12 (lista METODO): cruscotto a colpo d'occhio nei Piani dei progetti.

4 riquadri (Qualità del codice, UX, Sicurezza, SEO): area dalla prova `area:` o dedotta dal tipo,
voto dalla tabella dei voti del progetto, punti per stato. Tabella «chi ha lavorato»: modello dai
commit (Co-Authored-By o riga «IA: modello · potenza»; `ia:` per le IA esterne), durata stimata
tra i commit del punto senza le pause oltre 2 ore, data, chi ha verificato (pilota:, review:).
"""
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano  # noqa: E402

LIST = """# ACCETTAZIONE PROVA R01

## Obiettivo 8+

| Area | Oggi | Obiettivo | Punti che portano a 8 | Come si misura |
|---|---|---|---|---|
| Sicurezza | 5 | 8 | S.1 | x |
| Qualità del codice | 5 | 8 | C.10 | x |
| SEO e sito pubblico | 3 | 8 | W.1 | x |
| UX e accessibilità | 5 | 8 | U.1 | x |

## Fase C

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| C.1 | vecchio | bug | verificato | 10/10 | criterio · pilota:11/10 | |
| C.10 | import CSV | feature | provato | 12/10 | criterio | |
| U.1 | menu | ui | da fare | 12/10 | criterio | |
| S.1 | segreti | processo | in lavorazione | 12/10 | criterio · area:sicurezza | |
| W.1 | sitemap | feature | da fare | 12/10 | criterio · area:seo | |
| E.1 | lavoro esterno | feature | provato | 12/10 | criterio · ia:deepseek-v4 · review:claude-opus-5-5 | |
| D.1 | decisione | decisione | da fare | 12/10 | criterio | |
| C-10 | altra serie di punti | verifica | da approvare | 27/09 | — | |
"""


def commit(repo: Path, when: str, msg: str) -> None:
    """An empty commit at a given ISO time."""
    env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when}
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "--allow-empty", "-m", msg], check=True, env=env, capture_output=True)


def repo(tmp_path: Path) -> Path:
    """A code repo whose commits mention C.1 and C.10."""
    run = lambda *a: subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)
    run("init", "-q")
    run("config", "user.email", "t@t")
    run("config", "user.name", "t")
    coauth = "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
    commit(tmp_path, "2026-10-12T12:00:00+02:00", "test(c10): import, red first" + coauth + "\nIA: claude-opus-5-5 · alta")
    commit(tmp_path, "2026-10-12T12:20:00+02:00", "feat(c10): universal CSV import" + coauth)
    commit(tmp_path, "2026-10-12T19:00:00+02:00", "fix(c10): phone without spaces" + coauth)
    commit(tmp_path, "2026-10-12T19:05:00+02:00", "docs(manuale): stato dei lavori rigenerato (C.10)" + coauth)
    commit(tmp_path, "2026-10-10T09:00:00+02:00", "fix: trash keeps mails (C.1)\n\nCo-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>")
    # Not work on the item: list bookkeeping, an old plan's «C1», a mention in the body only.
    commit(tmp_path, "2026-10-12T20:00:00+02:00", "docs(manual): stato dei lavori - C.10 provato" + coauth)
    commit(tmp_path, "2026-09-07T10:00:00+02:00", "feat: subscription C1 status management" + coauth)
    commit(tmp_path, "2026-10-11T10:00:00+02:00", "fix: unrelated\n\nNext: C.10 and C.1 later" + coauth)
    return tmp_path


def data_for(tmp_path: Path) -> dict:
    """Parsed list with areas, tiles and work log."""
    data = gen_piano.parse(LIST.replace("pilota:", gen_piano.FIRMA + ":"))  # N.35: firma = pilota delle impostazioni
    gen_piano.assign_areas(data)
    gen_piano.work_log(data, gen_piano.read_commits(repo(tmp_path)))
    return data


def item(data: dict, pid: str) -> dict:
    """One item by id."""
    return next(i for s in data["sections"] for i in s["items"] if i["id"] == pid)


def test_area_from_tag_or_type(tmp_path):
    d = data_for(tmp_path)
    assert (item(d, "S.1")["area"], item(d, "S.1")["area_dedotta"]) == ("sicurezza", False)
    assert (item(d, "W.1")["area"], item(d, "W.1")["area_dedotta"]) == ("seo", False)
    assert (item(d, "C.10")["area"], item(d, "C.10")["area_dedotta"]) == ("codice", True)
    assert item(d, "U.1")["area"] == "ux"
    assert item(d, "D.1")["area"] is None


def test_tiles_take_score_and_count_states(tmp_path):
    tiles = {t["key"]: t for t in gen_piano.area_tiles(data_for(tmp_path))}
    assert [t for t in tiles] == ["codice", "ux", "sicurezza", "seo"]
    assert (tiles["seo"]["voto"], tiles["seo"]["obiettivo"]) == ("3", "8")
    assert tiles["codice"]["stati"] == {"verificato": 1, "provato": 2}
    assert tiles["sicurezza"]["stati"] == {"in_lavorazione": 1}


def test_work_log_model_power_duration_verifier(tmp_path):
    d = data_for(tmp_path)
    w = item(d, "C.10")["lavoro"]
    assert w["modelli"] == ["Claude Opus 5.5"] and w["potenza"] == "alta"
    assert w["durata_min"] == 20          # 12:00→12:20 counts, 12:20→19:00 is a pause, the docs regeneration is excluded
    assert w["commit"] == 3 and w["data"] == "12/10" and w["verificato"] is None
    v = item(d, "C.1")["lavoro"]
    assert v["modelli"] == ["Claude Opus 4.6"] and v["verificato"] == "Pilota 11/10"


def test_dash_ids_are_another_series(tmp_path):
    assert "lavoro" not in item(data_for(tmp_path), "C-10")


def test_external_ai_and_review(tmp_path):
    w = item(data_for(tmp_path), "E.1")["lavoro"]
    assert w["esterna"] is True and w["modelli"] == ["deepseek-v4"] and w["review"] == ["claude-opus-5-5"]


def test_template_has_the_dashboard():
    page = gen_piano.TEMPLATE.read_text(encoding="utf-8")
    assert 'id="cruscotto"' in page and "function renderCruscotto" in page
    # C.10 and C-10 must get different anchors, or a click opens the wrong item.
    assert r'id.replace(/\./g, "_")' in page
