"""N.19 parte 3: `myaoki.py --applica` — la pagella regola per regola (✓ / ✗ / «–») e le righe proposte per i ✗.

Progetti finti in tmp_path: uno vuoto, uno completo, uno a metà. Il progetto vero non si tocca mai.
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
import controlla_kernel  # noqa: E402
import controlla_regole  # noqa: E402
import gen_agents  # noqa: E402
import gen_skill  # noqa: E402
import myaoki  # noqa: E402
import tipo_giro  # noqa: E402

REGISTRY = controlla_regole.load_registry(ROOT)


def write(f: Path, text: str) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")


def snapshot(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file() and ".git" not in p.parts}


def empty_project(tmp_path: Path) -> Path:
    r = tmp_path / "PJ-vuoto" / "app"
    r.mkdir(parents=True)
    return r


def half_project(tmp_path: Path) -> Path:
    """AGENTS.md and the skills fresh, one pilot entry signed; nothing else."""
    r = tmp_path / "PJ-meta" / "app"
    write(r / ".metodo" / "impostazioni.json", json.dumps({"lingua": "it"}))  # N.34 with N.49: Italian copies need lingua it
    write(r / "AGENTS.md", gen_agents.render(ROOT, "it"))
    for m in gen_skill.modules(ROOT):
        write(r / gen_skill.SKILLS / m / "SKILL.md", gen_skill.render(m, ROOT, "it"))
    write(r / ".metodo" / "checklist.json", json.dumps({"voci": [{"regola": "sicurezza:1", "data": "2026-10-19", "firma": "pilota:19/10"}]}))
    return r


def complete_project(tmp_path: Path) -> Path:
    """Every rule that a script can look at is satisfied; the pilot and the reviews are signed today."""
    r = half_project(tmp_path)
    p = r.parent
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    write(r / "KERNEL.md", "# Kernel\n## Invarianti\n- uno\n## File del kernel\n- `src/core.py`\n## Test\n- `tests/test_core.py`\n")
    write(r / controlla_kernel.COPY, controlla_kernel.HEADER + (HERE / "controlla_kernel.py").read_text(encoding="utf-8"))
    write(r / tipo_giro.COPY, tipo_giro.HEADER + (HERE / "tipo_giro.py").read_text(encoding="utf-8"))
    write(r / tipo_giro.CONFIG, "{}")
    write(r / ".metodo" / "soglie.json", "{}")
    write(r / ".metodo" / "copie.json", '{"zone": [], "partenza": {"kn7": [], "jscpd": []}}')  # G.43
    write(r / ".github" / "workflows" / "copie.yml", "run: python .metodo/non_copiare.py --jscpd\n")  # G.43: called by CI
    myaoki.write_copies(r)  # the guard copies (non_copiare.py too) and the model hooks (deploy/hooks), as `--allinea --conferma` does
    subprocess.run(["git", "-C", str(r), "config", "core.hooksPath", "deploy/hooks"], check=True)
    write(r / ".claude" / "settings.json", json.dumps({"permissions": {"allow": ["Bash(py deploy/giro_pulito.py:*)"]}}))
    write(r / ".claude" / "launch.json", json.dumps({"configurations": [{"name": "app", "port": 8000}]}))
    write(r / "deploy" / "smoke.sh", "curl -f x")
    write(r / "deploy" / "deploy.sh", "bash deploy/smoke.sh\n")
    write(r / "e2e" / "a11y.spec.mjs", "import AxeBuilder from '@axe-core/playwright'")
    write(p / "CLAUDE.md", "@app/AGENTS.md\n")
    write(p / "docs" / "internal" / "ACCETTAZIONE-X-R01-19_10_2026.md", "# L\n")
    write(p / "docs" / "progettuali" / "PIANO-x.html", "<html>")
    today = date.today().isoformat()
    voci = [{"regola": e["id"], "data": today, "firma": "pilota:19/10"} for e in REGISTRY if e["riscontro"] == "pilota"]
    write(r / ".metodo" / "checklist.json", json.dumps({"voci": voci}))
    rev = [{"regola": e["id"], "data": today, "esito": "ok", "chi": "regia"} for e in REGISTRY if e["riscontro"] == "revisione"]
    write(r / ".metodo" / "revisioni.json", json.dumps({"revisioni": rev}))
    return r


def by_id(pag: dict) -> dict:
    return {x["id"]: x for x in pag["regole"]}


def test_pagella_covers_every_rule_but_definitions(tmp_path):
    pag = myaoki.pagella(empty_project(tmp_path))
    want = {e["id"] for e in REGISTRY if e["riscontro"] != "definizione"}
    assert set(by_id(pag)) == want
    assert pag["conteggio"]["per_riscontro"]["definizione"] == 7


def test_empty_project_has_no_fake_pass(tmp_path):
    r = empty_project(tmp_path)
    write(r / ".metodo" / "impostazioni.json", json.dumps({"lingua": "it"}))  # N.49: the lines follow the settings
    pag = myaoki.pagella(r)
    got = by_id(pag)
    assert [i for i, x in got.items() if x["esito"] == "ok"] == []  # a rule with nothing to check is never a ✓
    for rid in ("documentazione:2", "operazioni:4"):
        assert got[rid]["esito"] == "na" and "non si applica" in got[rid]["motivo"]
    assert all(rid not in " ".join(pag["proposte"]) for rid in ("documentazione:2", "operazioni:4"))
    assert got["nuovo-progetto:5"]["esito"] == "no" and "KERNEL.md" in got["nuovo-progetto:5"]["motivo"]
    assert got["sicurezza:1"]["esito"] == "no"
    assert got["ux:2"]["esito"] == "no" and "mai guardata" in got["ux:2"]["motivo"]
    assert got["nucleo:4.2"]["esito"] == "no"
    assert got["seo:1"]["esito"] == "na"  # no script can run it on the project: not a ✓


def test_empty_project_exit_code_and_output(tmp_path, capsys):
    r = empty_project(tmp_path)
    write(r / ".metodo" / "impostazioni.json", json.dumps({"lingua": "it"}))  # N.49: the lines follow the settings
    code = myaoki.main([str(r), "--applica"])
    out = capsys.readouterr().out
    assert code == 1
    assert "✗ nuovo-progetto:5" in out and "– seo:1" in out and "controllata dal Metodo" in out
    assert "da approvare" in out


def test_complete_project_has_no_cross(tmp_path, capsys):
    r = complete_project(tmp_path)
    pag = myaoki.pagella(r)
    bad = {i: x["motivo"] for i, x in by_id(pag).items() if x["esito"] == "no"}
    assert bad == {}
    assert pag["proposte"] == []
    assert myaoki.main([str(r), "--applica"]) == 0
    capsys.readouterr()


def test_half_project_mixes_results(tmp_path):
    pag = myaoki.pagella(half_project(tmp_path))
    got = by_id(pag)
    assert got["sicurezza:1"]["esito"] == "ok"
    assert got["sicurezza:3"]["esito"] == "no" and "manca la voce" in got["sicurezza:3"]["motivo"]
    assert got["documentazione:6"]["esito"] == "ok"  # skills fresh
    assert got["nuovo-progetto:5"]["esito"] == "no"
    c = pag["conteggio"]
    assert c["per_esito"]["ok"] >= 2 and c["per_esito"]["no"] >= 5 and c["per_esito"]["na"] >= 1


def test_signature_missing_or_expired_is_cross(tmp_path):
    r = half_project(tmp_path)
    voci = [{"regola": "sicurezza:1", "data": "2026-10-19", "firma": ""},
            {"regola": "sicurezza:3", "data": "2020-01-01", "firma": "pilota:01/01", "scadenza": "2021-01-01"}]
    write(r / ".metodo" / "checklist.json", json.dumps({"voci": voci}))
    got = by_id(myaoki.pagella(r))
    assert got["sicurezza:1"]["esito"] == "no" and "firmata" in got["sicurezza:1"]["motivo"]
    assert got["sicurezza:3"]["esito"] == "no" and "scaduta" in got["sicurezza:3"]["motivo"]


def test_old_review_is_cross(tmp_path):
    r = half_project(tmp_path)
    write(r / ".metodo" / "revisioni.json", json.dumps({"revisioni": [{"regola": "ux:2", "data": "2020-01-01", "esito": "ok", "chi": "regia"}]}))
    got = by_id(myaoki.pagella(r))
    assert got["ux:2"]["esito"] == "no" and "giorni" in got["ux:2"]["motivo"]


def cells(row: str) -> list[str]:
    return [c.strip() for c in row.strip().strip("|").split("|")]


def test_proposals_are_grouped_in_list_format(tmp_path):
    pag = myaoki.pagella(half_project(tmp_path))
    crosses = [x for x in pag["regole"] if x["esito"] == "no"]
    rows = pag["proposte"]
    assert 0 < len(rows) < len(crosses)
    for row in rows:
        c = cells(row)
        assert len(c) == 8 and c[0].startswith("AP.") and c[4] == "da approvare"
    pilot = [r for r in rows if "Firma della checklist del pilota" in r]
    review = [r for r in rows if "Prima revisione datata delle regole" in r]
    assert len(pilot) == 1 and len(review) == 1  # one row each, never one per rule
    for x in crosses:
        if x["riscontro"] == "pilota":
            assert x["id"] in pilot[0]
        if x["riscontro"] == "revisione":
            assert x["id"] in review[0]
        assert any(x["id"] in r for r in rows)  # every cross is named in some row


def test_same_hook_control_is_one_row(tmp_path):
    pag = myaoki.pagella(half_project(tmp_path))
    rows = [r for r in pag["proposte"] if "nucleo:1.1" in r]
    assert len(rows) == 1
    for rid in ("nucleo:2.1", "lavoro:1", "regia:4"):  # same hook, same guard: guardia_stati
        assert rid in rows[0]
    assert "nucleo:1.4" not in rows[0]  # another guard: another row


OWN_HOOK = "#!/bin/bash\necho own checks\n"


def test_hooks_in_deploy_hooks_are_seen(tmp_path):
    """A project with its own hooks in deploy/hooks (no .githooks) is not told «manca .githooks/pre-commit»; an own hook that never calls the guard is a cross."""
    r = half_project(tmp_path)
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    write(r / "deploy" / "hooks" / "pre-commit", OWN_HOOK)
    myaoki.write_copies(r)  # the copies of the guards; the own pre-commit is not overwritten
    subprocess.run(["git", "-C", str(r), "config", "core.hooksPath", "deploy/hooks"], check=True)
    assert (r / "deploy" / "hooks" / "pre-commit").read_text(encoding="utf-8") == OWN_HOOK
    got = by_id(myaoki.pagella(r))["nucleo:1.1"]
    assert got["esito"] == "no" and "manca .githooks" not in got["motivo"]
    assert "guardia_stati" in got["motivo"] and "non viene bloccato" in got["motivo"]


def test_hooks_in_deploy_hooks_installed_pass(tmp_path):
    r = half_project(tmp_path)
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    myaoki.write_copies(r)
    for name in ("pre-commit", "commit-msg"):  # installed copy, like `cp deploy/hooks/pre-commit .git/hooks/`
        write(r / ".git" / "hooks" / name, (r / "deploy" / "hooks" / name).read_text(encoding="utf-8"))
        (r / ".git" / "hooks" / name).chmod(0o755)  # `cp` keeps the executable bit; on Linux git ignores a hook without it
    got = by_id(myaoki.pagella(r))
    assert got["nucleo:1.1"]["esito"] == "ok" and got["sicurezza:2"]["esito"] == "ok"


def test_deploy_hooks_not_installed_is_cross(tmp_path):
    r = half_project(tmp_path)
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    myaoki.write_copies(r)
    got = by_id(myaoki.pagella(r))["nucleo:1.1"]
    assert got["esito"] == "no" and "non è installato" in got["motivo"]


def test_json_output(tmp_path, capsys):
    r = empty_project(tmp_path)
    code = myaoki.main([str(r), "--applica", "--json"])
    data = json.loads(capsys.readouterr().out)
    assert code == 1 and {"regole", "proposte", "conteggio"} <= set(data)


def test_scrivi_writes_only_in_the_metodo_proposals_folder(tmp_path, capsys, monkeypatch):
    r = empty_project(tmp_path)
    fake_root = tmp_path / "metodo"
    (fake_root / "_docs" / "proposte").mkdir(parents=True)
    monkeypatch.setattr(myaoki, "PROPOSALS_ROOT", fake_root)
    before = snapshot(r.parent)
    myaoki.main([str(r), "--applica", "--scrivi"])
    capsys.readouterr()
    assert snapshot(r.parent) == before  # the project is never touched
    files = list((fake_root / "_docs" / "proposte").glob("APPLICA-PJ-vuoto-*.md"))
    assert len(files) == 1
    assert "da approvare" in files[0].read_text(encoding="utf-8")


def test_applica_alone_writes_nothing(tmp_path, capsys, monkeypatch):
    r = empty_project(tmp_path)
    fake_root = tmp_path / "metodo"
    (fake_root / "_docs" / "proposte").mkdir(parents=True)
    monkeypatch.setattr(myaoki, "PROPOSALS_ROOT", fake_root)
    before = snapshot(tmp_path)
    myaoki.main([str(r), "--applica"])
    capsys.readouterr()
    assert snapshot(tmp_path) == before


def test_project_folder_outside_the_metodo_finds_its_app_repository(tmp_path):
    """`myaoki.py <PJ-cartella>` for a project that is not inside the Metodo: the repository is its app/, like in the Metodo."""
    r = empty_project(tmp_path)
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    assert myaoki.find_repo(r.parent) == r
    assert myaoki.find_repo(r) == r
    assert myaoki.pagella(r.parent)["repository"] == r.as_posix()


def test_list_in_the_project_folder_counts_for_the_app_repository(tmp_path):
    """The module nuovo-progetto puts the list in PJ-<nome>/docs/internal, outside app/: the Metodo is «presente», not «assente»."""
    r = empty_project(tmp_path)
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    assert myaoki.report(r.parent)["metodo"] == "assente"
    write(r.parent / "docs" / "internal" / "ACCETTAZIONE-X-R01-20_10_2026.md", "# L\n")
    assert myaoki.report(r.parent)["metodo"] == "presente"


def test_proposed_notes_fit_the_list_limit(tmp_path):
    """gen_piano warns on a note over 300 characters: the long list of rule ids goes in the criterion, not in the note."""
    pag = myaoki.pagella(empty_project(tmp_path))
    for row in pag["proposte"]:
        assert len(cells(row)[7]) <= 300
    assert all(x["id"] in " ".join(pag["proposte"]) for x in pag["regole"] if x["esito"] == "no")


# ---------- N.19 parte 6: una riga già in lista non si ripropone ----------

LIST_HEAD = "# ACCETTAZIONE X R01\n\n## Fase A\n\n| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|---|\n"


def with_list(tmp_path: Path, *rows: str) -> Path:
    """An empty project whose list has these rows."""
    r = empty_project(tmp_path)
    write(r / ".metodo" / "impostazioni.json", json.dumps({"lingua": "it"}))  # N.49: the lines follow the settings
    write(r.parent / "docs" / "internal" / "ACCETTAZIONE-X-R01-20_10_2026.md", LIST_HEAD + "".join(rows))
    return r


def test_rule_already_in_the_list_is_not_proposed_again(tmp_path):
    note = "Proposta da myaoki --applica, regola nucleo:4.2 — sicurezza. La approva il pilota."
    r = with_list(tmp_path, f"| AP.7 | Applica nucleo:4.2: segreti | c | processo | da approvare | 20/10 | criterio | {note} |\n")
    pag = myaoki.pagella(r)
    x = by_id(pag)["nucleo:4.2"]
    assert x["esito"] == "no" and "già in lista: AP.7" in x["motivo"]
    assert not [p for p in pag["proposte"] if "nucleo:4.2" in p]
    assert [p for p in pag["proposte"] if "nucleo:3.3" in p]  # the other crosses are still proposed


def test_control_id_in_the_list_counts_as_the_same_rule(tmp_path):
    entry = next(e for e in REGISTRY if e.get("regola_progetto") == ["N19.anteprima"])
    r = with_list(tmp_path, "| P.2 | Anteprima locale | c | processo | in lavorazione | 20/10 | criterio | Si chiude con N19.anteprima. |\n")
    pag = myaoki.pagella(r)
    x = by_id(pag)[entry["id"]]
    assert x["esito"] == "no" and "già in lista: P.2" in x["motivo"]
    assert not [p for p in pag["proposte"] if entry["id"] in p]


def test_a_longer_id_does_not_match_a_shorter_one(tmp_path):
    r = with_list(tmp_path, "| AP.1 | Altro | c | processo | da fare | 20/10 | criterio | Proposta da myaoki --applica, regola nucleo:4.22 — x. |\n")
    assert "già in lista" not in by_id(myaoki.pagella(r))["nucleo:4.2"]["motivo"]


def test_the_id_cell_alone_is_not_a_mention(tmp_path):
    r = with_list(tmp_path, "| K.1 | Altro | c | processo | da fare | 20/10 | criterio | n |\n")
    assert "già in lista" not in by_id(myaoki.pagella(r))["nuovo-progetto:5"]["motivo"]


def test_exit_code_counts_the_crosses_already_in_the_list(tmp_path, capsys):
    r = with_list(tmp_path, "| AP.7 | x | c | processo | da approvare | 20/10 | criterio | regola nucleo:4.2 |\n")
    assert myaoki.main([str(r), "--applica"]) == 1
    assert "già in lista: AP.7" in capsys.readouterr().out

