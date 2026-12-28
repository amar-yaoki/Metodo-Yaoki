"""G.44 (lista METODO): allarme sulla CI ferma.

Criterio approvato dal pilota il 03/12: per ogni progetto con `prova_deploy: "ci"`, se l'ultima esecuzione della CI sul ramo
principale è rossa, o se dopo l'ultimo push non c'è nessuna esecuzione da più di 24 ore, l'apertura della Regia
(`myaoki.py`) e il Piano lo dicono in una riga con progetto, data e link; senza accesso a GitHub lo dicono in una riga,
mai un verde inventato; un test lo prova con un'esecuzione finta rossa, una vecchia e una verde.

Il contratto (questo test; nessuna chiamata vera a GitHub: `gh` è sempre una funzione finta):
- `_infra/metodo/stato_ci.py`, nuovo.
  - `ORE = 24`.
  - `slug(repo) -> str | None`: «proprietario/nome» dall'`origin` di git se è su github.com, altrimenti None.
  - `decide(run, head, now, lingua="it") -> str | None`, pura. `run` è un'esecuzione come la dà l'API di GitHub
    (`status`, `conclusion`, `head_sha`, `created_at`, `html_url`) o None se non ce n'è nessuna; `head` è l'ultimo commit
    del ramo principale, `{"sha", "data"}` (data ISO 8601). Allarme (una riga) quando:
      a) l'esecuzione è conclusa (`status == "completed"`) e non `success`: la riga ha la data dell'esecuzione (gg/mm)
         e il suo `html_url`;
      b) non c'è un'esecuzione sul commit di testa (nessuna, o su un altro sha) e il commit ha più di `ORE` ore;
      c) l'esecuzione sul commit di testa non è conclusa (in coda o in corso) da più di `ORE` ore.
    Nei casi b) e c) la riga ha la data del commit di testa (gg/mm). Altrimenti None.
  - `riga(repo, now=None, gh=None, lingua=None) -> str | None`: None se `prova_deploy` non è "ci" o se il repository
    non è su GitHub (e allora `gh` non si chiama). Altrimenti legge con `gh(percorso)` (predefinito
    `rapporto_ci.gh_json`, sola lettura): `repos/<slug>` (`default_branch`), `repos/<slug>/commits/<ramo>`
    (`sha`, `commit.committer.date`), `repos/<slug>/actions/runs?branch=<ramo>&per_page=1` (`workflow_runs`).
    Se una lettura dà None: una riga che dice che la CI non si può leggere (mai None, mai «verde»).
    Ogni riga ha lo slug; quella dei casi b) e c) ha il link `https://github.com/<slug>/actions`.
    I testi nel dizionario unico `stile/testi.json`, chiavi `cli.ci_…`, con `it` ed `en`.
- `myaoki.py`: `main` mette in `info["ci"]` il risultato di `stato_ci.riga(repo)` e `show` stampa la riga se c'è.
- `gen_piano.py`: `main` aggiunge agli avvisi la riga di `stato_ci.riga(code_dir)` se c'è.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
PIANO = HERE.parent / "piano"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PIANO))

NOW = datetime(2026, 12, 3, 12, 0, tzinfo=timezone.utc)
SLUG = "acme/demo"
HEAD = {"sha": "a" * 40, "data": "2026-12-01T09:00:00Z"}  # 51 ore prima di NOW
FRESH_HEAD = {"sha": "b" * 40, "data": "2026-12-03T10:00:00Z"}  # 2 ore prima di NOW
RUN_URL = "https://github.com/acme/demo/actions/runs/42"


def run(sha: str, status: str = "completed", conclusion: str | None = "success", created: str = "2026-12-01T09:05:00Z") -> dict:
    """Un'esecuzione finta, con i campi dell'API di GitHub."""
    return {"status": status, "conclusion": conclusion, "head_sha": sha, "created_at": created, "html_url": RUN_URL}


def stato_ci():
    """Il modulo sotto prova (importato qui: oggi non esiste e ogni test è rosso da solo)."""
    import stato_ci as modulo
    return modulo


# ---------- 1. decide: la regola, pura ----------

def test_esecuzione_rossa_da_allarme_con_data_e_link():
    """a) l'ultima esecuzione è rossa: una riga con la data dell'esecuzione e il suo link."""
    r = stato_ci().decide(run(HEAD["sha"], conclusion="failure"), HEAD, NOW)
    assert r and RUN_URL in r and "01/12" in r


def test_esecuzione_verde_sul_commit_di_testa_nessun_allarme():
    """Verde sul commit di testa: niente."""
    assert stato_ci().decide(run(HEAD["sha"]), HEAD, NOW) is None


def test_nessuna_esecuzione_dopo_un_push_vecchio_da_allarme():
    """b) l'ultima esecuzione è su un commit vecchio e il commit di testa ha più di 24 ore: CI ferma."""
    r = stato_ci().decide(run("c" * 40), HEAD, NOW)
    assert r and "01/12" in r


def test_nessuna_esecuzione_del_tutto_da_allarme():
    """b) nessuna esecuzione e commit di testa vecchio: CI ferma."""
    assert stato_ci().decide(None, HEAD, NOW)


def test_push_recente_senza_esecuzione_non_da_ancora_allarme():
    """b) il commit di testa ha 2 ore: si aspetta, niente."""
    assert stato_ci().decide(run("c" * 40), FRESH_HEAD, NOW) is None


def test_esecuzione_in_coda_da_piu_di_24_ore_da_allarme():
    """c) in coda da 51 ore (GitHub non avvia i job): CI ferma."""
    r = stato_ci().decide(run(HEAD["sha"], status="queued", conclusion=None), HEAD, NOW)
    assert r and "01/12" in r


def test_esecuzione_in_corso_da_poco_non_da_allarme():
    """c) in corso da 2 ore: niente."""
    r = run(FRESH_HEAD["sha"], status="in_progress", conclusion=None, created="2026-12-03T10:01:00Z")
    assert stato_ci().decide(r, FRESH_HEAD, NOW) is None


def test_le_righe_ci_sono_in_tutte_e_due_le_lingue():
    """La stessa regola in inglese dà una riga diversa dall'italiano (testi del dizionario unico)."""
    rossa = run(HEAD["sha"], conclusion="failure")
    it, en = stato_ci().decide(rossa, HEAD, NOW, "it"), stato_ci().decide(rossa, HEAD, NOW, "en")
    assert it and en and it != en
    voci = json.loads((HERE / "stile" / "testi.json").read_text(encoding="utf-8"))
    chiavi = [k for k in voci if k.startswith("cli.ci_")]
    assert chiavi, "mancano le chiavi cli.ci_… nel dizionario unico"
    assert all(voci[k].get("it") and voci[k].get("en") for k in chiavi)


# ---------- 2. riga: il repository, le impostazioni e la lettura da GitHub ----------

def repo(tmp_path: Path, prova: str = "ci", remote: str | None = "https://github.com/acme/demo.git") -> Path:
    """Un repository finto con le impostazioni e, se dato, un origin."""
    r = tmp_path / "repo"
    (r / ".metodo").mkdir(parents=True)
    (r / ".metodo" / "impostazioni.json").write_text(json.dumps({"prova_deploy": prova}), encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    if remote:
        subprocess.run(["git", "-C", str(r), "remote", "add", "origin", remote], check=True)
    return r


def fake_gh(runs: list | None, head: dict = HEAD, calls: list | None = None):
    """`gh(percorso)` finto: le tre letture del contratto; `runs=None` = API illeggibile."""
    def gh(path: str):
        if calls is not None:
            calls.append(path)
        if runs is None:
            return None
        if path == f"repos/{SLUG}":
            return {"default_branch": "main"}
        if path == f"repos/{SLUG}/commits/main":
            return {"sha": head["sha"], "commit": {"committer": {"date": head["data"]}}}
        if path.startswith(f"repos/{SLUG}/actions/runs"):
            assert "branch=main" in path
            return {"workflow_runs": runs}
        raise AssertionError(f"lettura fuori dal contratto: {path}")
    return gh


def test_slug_dall_origin_di_github(tmp_path):
    """Lo slug viene dall'origin su github.com (https o ssh); un altro servizio dà None."""
    m = stato_ci()
    assert m.slug(repo(tmp_path)) == SLUG
    ssh = repo(tmp_path / "s", remote="git@github.com:acme/demo.git")
    assert m.slug(ssh) == SLUG
    assert m.slug(repo(tmp_path / "g", remote="https://gitlab.com/acme/demo.git")) is None


def test_con_prova_locale_non_si_legge_github(tmp_path):
    """`prova_deploy: "locale"`: nessuna riga e nessuna lettura."""
    calls = []
    assert stato_ci().riga(repo(tmp_path, prova="locale"), NOW, fake_gh([], calls=calls)) is None
    assert calls == []


def test_senza_github_nessuna_riga(tmp_path):
    """Nessun origin su GitHub: nessuna riga e nessuna lettura."""
    calls = []
    assert stato_ci().riga(repo(tmp_path, remote=None), NOW, fake_gh([], calls=calls)) is None
    assert calls == []


def test_api_illeggibile_lo_dice_mai_verde(tmp_path):
    """GitHub non risponde: una riga con lo slug, mai None."""
    r = stato_ci().riga(repo(tmp_path), NOW, fake_gh(None))
    assert r and SLUG in r


def test_riga_rossa_da_github(tmp_path):
    """Dall'inizio alla fine: esecuzione rossa letta da GitHub → riga con slug, data e link."""
    r = stato_ci().riga(repo(tmp_path), NOW, fake_gh([run(HEAD["sha"], conclusion="failure")]))
    assert r and SLUG in r and RUN_URL in r and "01/12" in r


def test_riga_ferma_da_github_con_il_link_delle_actions(tmp_path):
    """Nessuna esecuzione dopo un push vecchio → riga con slug, data e link alle Actions."""
    r = stato_ci().riga(repo(tmp_path), NOW, fake_gh([]))
    assert r and SLUG in r and "01/12" in r and f"https://github.com/{SLUG}/actions" in r


def test_riga_verde_da_github_niente(tmp_path):
    """Verde sul commit di testa → nessuna riga."""
    assert stato_ci().riga(repo(tmp_path), NOW, fake_gh([run(HEAD["sha"])])) is None


# ---------- 3. dove si vede: apertura della Regia e Piano ----------

def test_myaoki_mostra_la_riga_all_apertura(tmp_path, monkeypatch, capsys):
    """`myaoki.py <cartella>` stampa la riga di `stato_ci.riga` e la mette in `info["ci"]` (anche con --json)."""
    m = stato_ci()
    import myaoki
    r = repo(tmp_path)
    monkeypatch.setattr(m, "riga", lambda *a, **k: "ALLARME-CI-G44")
    assert myaoki.main([str(r)]) == 0
    assert "ALLARME-CI-G44" in capsys.readouterr().out
    assert myaoki.main([str(r), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["ci"] == "ALLARME-CI-G44"


LISTA = """# ACCETTAZIONE PROVA R01 — 20/10/2026

## Fase A — Prima fase

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| A.1 | Primo punto | fatto | processo | da fare | 11/10 | criterio | |
"""


def test_il_piano_ha_la_riga_negli_avvisi(tmp_path, monkeypatch):
    """Il Piano mette la riga di `stato_ci.riga` fra gli avvisi."""
    m = stato_ci()
    import gen_piano
    monkeypatch.setattr(m, "riga", lambda *a, **k: "ALLARME-CI-G44")
    lista = tmp_path / "ACCETTAZIONE-PROVA-R01-20_10_2026.md"
    lista.write_text(LISTA, encoding="utf-8")
    assert gen_piano.main(["--lista", str(lista)]) == 0
    data = json.loads((tmp_path / "piano" / "PIANO-PROVA.json").read_text(encoding="utf-8"))
    assert "ALLARME-CI-G44" in data["avvisi"]
