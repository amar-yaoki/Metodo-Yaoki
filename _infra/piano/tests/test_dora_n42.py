"""N.42 (lista METODO): le 4 misure DORA in versione leggera, da git e dai rapporti dei giri.

Repository finto con deploy di primo genitore su origin/master e giri finti: numeri attesi esatti.
Deploy che rompono e tempo per riparare sono «stima» (parola visibile, IT/EN) finché non c'è il registro.
"""
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "metodo"))
import gen_piani  # noqa: E402
import dora  # noqa: E402

OGGI = date(2026, 11, 30)  # finestra: dal 31/10 al 30/11
METODO = """# ACCETTAZIONE METODO R01

## Rotta — ordine di lavoro

- 1. Prove: P.1

## Fase P — Prove

| ID | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|
| P.1 | il Piano controlla i commit | processo | da fare | 11/10 | criterio | |
"""


def git(repo: Path, *args: str, quando: str | None = None, autore: str | None = None) -> str:
    env = dict(os.environ)
    if quando:
        env["GIT_COMMITTER_DATE"] = quando
        env["GIT_AUTHOR_DATE"] = autore or quando
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-C", str(repo), *args],
                       capture_output=True, text=True, env=env, check=True)
    return r.stdout.strip()


def commit(repo: Path, msg: str, quando: str, autore: str | None = None) -> str:
    git(repo, "commit", "--allow-empty", "-m", msg, quando=quando, autore=autore)
    return git(repo, "rev-parse", "HEAD")


def giro(progetto: Path, sha: str, data: str, esito: str = "VERDE", tipo: str = "completo") -> None:
    (progetto / "giri").mkdir(exist_ok=True)
    (progetto / "giri" / f"{sha}.txt").write_text(
        f"giro pulito\ncommit: {sha}\ndata: {data}\nesito: {esito}\ntipo: {tipo}\ndurata: 100s\n", encoding="utf-8")


def push(app: Path, ramo: str, sha: str, quando: str, motivo: str = "update by push") -> None:
    """Una voce nel reflog di origin/<ramo>, come la scrive git a ogni push (o fetch)."""
    git(app, "update-ref", "-m", motivo, f"refs/remotes/origin/{ramo}", sha, quando=quando)


def make_project(root: Path, nome: str = "PJ-esempio.app", ramo: str = "master", reflog: bool = True) -> Path:
    """Cinque deploy (push) su origin/`ramo` più D0 fuori finestra; D2 porta 3 commit in un solo push."""
    progetto = root / nome
    app = progetto / "app"
    (app / "deploy").mkdir(parents=True)
    (app / "deploy" / "deploy.sh").write_text("#!/bin/bash\n", encoding="utf-8")
    git(app, "init", "-q", "-b", "master")
    d0 = commit(app, "init", "2026-10-01T10:00:00+00:00")  # D0, fuori finestra
    push(app, ramo, d0, "2026-10-01T10:00:00+00:00")
    git(app, "checkout", "-q", "-b", "feat")
    commit(app, "work", "2026-11-01T12:00:00+00:00")  # lavoro entrato con D1
    git(app, "checkout", "-q", "master")
    git(app, "merge", "--no-ff", "-m", "Merge feat", "feat", quando="2026-11-02T12:00:00+00:00")
    d1 = git(app, "rev-parse", "HEAD")
    push(app, ramo, d1, "2026-11-02T12:00:00+00:00")
    giro(progetto, d1, "2026-11-02T14:00:00+00:00")  # produzione 14:00 (giro verde): tempo 26 h
    # D2: tre commit in un solo push (fast-forward), nessun giro: produzione = il push (10/11 09:00);
    # il più vecchio dei tre è del 8/11 09:00: 48 h. Una voce «fetch» in mezzo non è un deploy.
    commit(app, "wip a", "2026-11-08T09:00:00+00:00")
    commit(app, "wip b", "2026-11-09T09:00:00+00:00")
    d2 = commit(app, "add x", "2026-11-10T09:00:00+00:00")
    push(app, ramo, d2, "2026-11-10T09:00:00+00:00")
    push(app, ramo, d2, "2026-11-12T09:00:00+00:00", "fetch origin")
    # D3: giro ROSSO e giro leggero ignorati: produzione = push (15/11 10:00), autore 04:00: 6 h
    d3 = commit(app, "add y", "2026-11-15T10:00:00+00:00", "2026-11-15T04:00:00+00:00")
    push(app, ramo, d3, "2026-11-15T10:00:00+00:00")
    giro(progetto, d3, "2026-11-15T10:30:00+00:00", esito="ROSSO")
    giro(progetto, d3, "2026-11-15T10:40:00+00:00", tipo="leggero")
    d4 = commit(app, "Fix y", "2026-11-15T20:00:00+00:00", "2026-11-15T18:00:00+00:00")  # D4: 2 h
    push(app, ramo, d4, "2026-11-15T20:00:00+00:00")
    d5 = commit(app, "REVERT y", "2026-11-17T08:00:00+00:00", "2026-11-17T07:00:00+00:00")  # D5: 1 h
    push(app, ramo, d5, "2026-11-17T08:00:00+00:00")
    git(app, "reset", "-q", "--hard", d1)  # il master locale resta vecchio: non si legge
    if not reflog:  # macchina nuova: restano i riferimenti ma non il reflog
        (app / ".git" / "logs" / "refs" / "remotes" / "origin" / ramo).unlink()
    return progetto


def test_le_quattro_misure_esatte(tmp_path):
    m = dora.misure(make_project(tmp_path), OGGI)
    assert m["deploy"] == 5
    assert abs(m["frequenza_settimana"] - 5 * 7 / 30) < 1e-9
    assert m["fonte"] == "push"
    assert m["tempo_al_deploy_ore"] == 6.0  # mediana di 26, 48, 6, 2, 1
    assert m["stima"]["rotti"] == 2 and abs(m["stima"]["quota_rotti"] - 0.4) < 1e-9  # D3 (da D4) e D4 (da D5)
    assert m["stima"]["tempo_riparare_ore"] == 23.0  # mediana di 10 h e 36 h


def test_un_push_con_piu_commit_e_un_solo_deploy(tmp_path):
    m = dora.misure(make_project(tmp_path), OGGI)
    assert m["deploy"] == 5  # D2 porta 3 commit; la voce «fetch» non conta


def test_senza_reflog_si_ripiega_sui_merge_e_tutto_e_stima(tmp_path):
    m = dora.misure(make_project(tmp_path, reflog=False), OGGI)
    assert m["fonte"] == "merge" and m["deploy"] == 7  # storia di primo genitore: i commit di D2 contano uno a uno
    righe = dora.righe("x", m)
    assert "(stima)" in righe[1] and "(stima)" in righe[2]  # frequenza e tempo al deploy


def test_la_fonte_e_scritta_in_it_e_en(tmp_path):
    for sub in ("it", "en"):
        (tmp_path / sub).mkdir()
    assert "push su master registrati da git" in pagina_con_progetto(tmp_path / "it")[1]
    assert "pushes to master recorded by git" in pagina_con_progetto(tmp_path / "en", "en")[1]
    assert "push su master registrati da git" in dora.righe("x", dora.misure(make_project(tmp_path / "x"), OGGI))[0]


def test_funziona_anche_con_origin_main(tmp_path):
    m = dora.misure(make_project(tmp_path, ramo="main"), OGGI)
    assert m["deploy"] == 5


def test_finestra_di_30_giorni(tmp_path):
    progetto = make_project(tmp_path)
    assert dora.misure(progetto, date(2026, 11, 3))["deploy"] == 1  # solo D1; D0 (1/10) è fuori
    assert dora.misure(progetto, date(2027, 3, 1))["deploy"] == 0


def test_senza_deploy_sh_nessuna_misura(tmp_path):
    progetto = make_project(tmp_path)
    (progetto / "app" / "deploy" / "deploy.sh").unlink()
    assert dora.misure(progetto, OGGI) is None


def test_nessun_fetch_nel_codice():
    testo = Path(dora.__file__).read_text(encoding="utf-8")
    assert "fetch" not in testo and "requests" not in testo and "urllib" not in testo


def pagina_con_progetto(tmp_path, lingua="it"):
    (tmp_path / "_docs").mkdir()
    (tmp_path / "_docs" / "ACCETTAZIONE-METODO-R01-11_10_2026.md").write_text(METODO, encoding="utf-8")
    progetto = make_project(tmp_path)
    internal = progetto / "docs" / "internal"
    internal.mkdir(parents=True)
    (internal / "ACCETTAZIONE-ALFA-R03-09_10_2026.md").write_text(METODO.replace("METODO", "ALFA"), encoding="utf-8")
    progetti = gen_piani.collect(tmp_path, today=OGGI)
    return progetti, gen_piani.render(progetti, tmp_path / "_docs" / "piano", "x", lingua)


def test_il_piano_dei_piani_mostra_la_riga_solo_per_il_progetto_in_produzione(tmp_path):
    progetti, pagina = pagina_con_progetto(tmp_path)
    assert progetti[0]["dora"] is None and progetti[1]["dora"]["deploy"] == 5
    assert pagina.count('class="dora') == 1
    assert "(stima)" in pagina and "40%" in pagina


def test_la_parola_stima_in_it_e_en(tmp_path):
    for sub in ("it", "en"):
        (tmp_path / sub).mkdir()
    assert "stima" in pagina_con_progetto(tmp_path / "it")[1]
    assert "estimate" in pagina_con_progetto(tmp_path / "en", "en")[1]
