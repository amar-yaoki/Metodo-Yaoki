"""G.45 (lista METODO): minuti di GitHub Actions.

Criterio (il pilota 03/12, con la precisazione della Regia sulla soglia): uno script legge dall'API di fatturazione di GitHub
i minuti di Actions usati nel mese; la soglia gratuita e la percentuale di avviso vengono dal registro dei servizi A.7
(`_docs/SERVIZI.md`: colonna «Soglia gratuita» della riga «GitHub Actions» e riga «Avviso vicino alla soglia: NN%»,
oggi 80%), perché l'API non dà la soglia del piano (misura del 03/12: l'endpoint vecchio dei minuti risponde 410, quello
nuovo dà solo l'uso). L'apertura della Regia e il Piano mostrano il consumo in percentuale e avvisano oltre la soglia;
senza accesso all'API lo dicono in una riga, mai un numero inventato; un test lo prova con risposte finte.

Il contratto (questo test; nessuna chiamata vera a GitHub: `gh` è sempre una funzione finta):
- `_infra/metodo/minuti_actions.py`, nuovo.
  - `SERVIZIO = "GitHub Actions"` (la riga del registro), `AVVISO = 0.8` (se il registro non ha la riga dell'avviso).
  - `minuti(usage) -> float`: la somma di `quantity` delle voci di `usage["usageItems"]` con `product == "actions"` e
    `unitType == "Minutes"` (altre unità e altri prodotti non contano).
  - `decide(usati, soglia, avviso, lingua="it") -> dict` puro: `{"riga", "oltre", "percento"}`. `percento` è
    `round(usati / soglia * 100)`; `oltre` è `usati / soglia >= avviso`; la riga ha «<percento>%» e i minuti, con un
    testo diverso sopra la soglia. `usati` None (API illeggibile) o `soglia` None (registro senza soglia):
    `percento` None, `oltre` False, una riga che lo dice. `avviso` None vale `AVVISO`.
  - `stato(repo, today=None, gh=None, reg=None, lingua=None) -> dict | None`: None se `stato_ci.slug(repo)` è None
    (repository non su GitHub; `gh` non si chiama). Altrimenti `gh("user")["login"]`, poi
    `gh("users/<login>/settings/billing/usage?year=<aaaa>&month=<m>")` del mese di `today`; `gh` predefinito
    `rapporto_ci.gh_json`; `reg` predefinito `servizi.read()` di `_infra/piano/servizi.py`. Restituisce `decide(...)`.
  - I testi nel dizionario unico `stile/testi.json`, chiavi `cli.actions_…`, con `it` ed `en`.
- `myaoki.py`: `main` mette in `info["actions"]` il risultato di `minuti_actions.stato(repo)` e `show` stampa la sua riga.
- `gen_piano.py`: `main` aggiunge agli avvisi la riga di `minuti_actions.stato(code_dir)` se c'è; questo lo prova
  `_infra/piano/tests/test_piano_minuti_g45.py`, che arriva con il commit che tocca `gen_piano.py` (kernel, K.1).
"""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PIANO = HERE.parent / "piano"
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(PIANO))

TODAY = date(2026, 12, 3)
REG = {"soglia_avviso": 0.8, "servizi": [{"servizio": "GitHub Actions", "soglia gratuita": "2.000 min/mese"}], "problemi": []}
USAGE = {"usageItems": [
    {"product": "actions", "unitType": "Minutes", "quantity": 1500.0},
    {"product": "actions", "unitType": "Minutes", "quantity": 200.0},
    {"product": "actions", "unitType": "GigabyteHours", "quantity": 900.0},
    {"product": "packages", "unitType": "Minutes", "quantity": 900.0},
]}


def modulo():
    """Il modulo sotto prova (importato qui: oggi non esiste e ogni test è rosso da solo)."""
    import minuti_actions
    return minuti_actions


# ---------- 1. la regola, pura ----------

def test_minuti_conta_solo_i_minuti_di_actions():
    """Solo `actions` in `Minutes`: 1500 + 200."""
    assert modulo().minuti(USAGE) == 1700.0


def test_sotto_la_soglia():
    """1000 su 2000: 50%, niente avviso."""
    d = modulo().decide(1000.0, 2000.0, 0.8)
    assert d["percento"] == 50 and d["oltre"] is False and "50%" in d["riga"]


def test_oltre_la_soglia_avvisa_con_un_altro_testo():
    """1700 su 2000: 85%, avviso, con un testo diverso da quello sotto la soglia."""
    m = modulo()
    sopra, sotto = m.decide(1700.0, 2000.0, 0.8), m.decide(1000.0, 2000.0, 0.8)
    assert sopra["percento"] == 85 and sopra["oltre"] is True and "85%" in sopra["riga"]
    assert sopra["riga"].replace("85", "#").replace("1700", "#") != sotto["riga"].replace("50", "#").replace("1000", "#")


def test_avviso_mancante_vale_ottanta():
    """Registro senza la riga dell'avviso: 80%."""
    m = modulo()
    assert m.AVVISO == 0.8
    assert m.decide(1600.0, 2000.0, None)["oltre"] is True
    assert m.decide(1500.0, 2000.0, None)["oltre"] is False


def test_api_illeggibile_nessun_numero_inventato():
    """Uso non leggibile: una riga, nessuna percentuale, nessun avviso finto."""
    d = modulo().decide(None, 2000.0, 0.8)
    assert d["riga"] and d["percento"] is None and d["oltre"] is False and "%" not in d["riga"]


def test_registro_senza_soglia_lo_dice():
    """Soglia gratuita mancante nel registro: una riga, nessuna percentuale."""
    d = modulo().decide(1700.0, None, 0.8)
    assert d["riga"] and d["percento"] is None and d["oltre"] is False


def test_le_righe_ci_sono_in_tutte_e_due_le_lingue():
    """Le righe in inglese sono diverse dall'italiano e le chiavi `cli.actions_…` hanno `it` ed `en`."""
    m = modulo()
    assert m.decide(1700.0, 2000.0, 0.8, "it")["riga"] != m.decide(1700.0, 2000.0, 0.8, "en")["riga"]
    voci = json.loads((HERE / "stile" / "testi.json").read_text(encoding="utf-8"))
    chiavi = [k for k in voci if k.startswith("cli.actions_")]
    assert chiavi, "mancano le chiavi cli.actions_… nel dizionario unico"
    assert all(voci[k].get("it") and voci[k].get("en") for k in chiavi)


# ---------- 2. stato: il repository e le letture da GitHub ----------

def repo(tmp_path: Path, remote: str | None = "https://github.com/acme/demo.git") -> Path:
    """Un repository finto con le impostazioni e, se dato, un origin."""
    r = tmp_path / "repo"
    (r / ".metodo").mkdir(parents=True)
    (r / ".metodo" / "impostazioni.json").write_text("{}", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    if remote:
        subprocess.run(["git", "-C", str(r), "remote", "add", "origin", remote], check=True)
    return r


def fake_gh(usage: dict | None, calls: list | None = None):
    """`gh(percorso)` finto: le due letture del contratto; `usage=None` = API illeggibile."""
    def gh(path: str):
        if calls is not None:
            calls.append(path)
        if usage is None:
            return None
        if path == "user":
            return {"login": "pilota"}
        if path == "users/pilota/settings/billing/usage?year=2026&month=12":
            return usage
        raise AssertionError(f"lettura fuori dal contratto: {path}")
    return gh


def test_senza_github_nessuna_lettura(tmp_path):
    """Repository non su GitHub: None e nessuna lettura."""
    calls = []
    assert modulo().stato(repo(tmp_path, remote=None), TODAY, fake_gh(USAGE, calls), REG) is None
    assert calls == []


def test_stato_da_github_e_dal_registro(tmp_path):
    """Dall'inizio alla fine: 1700 minuti del mese di dicembre, soglia 2.000 e avviso 80% dal registro."""
    calls = []
    d = modulo().stato(repo(tmp_path), TODAY, fake_gh(USAGE, calls), REG)
    assert d["percento"] == 85 and d["oltre"] is True and "85%" in d["riga"]
    assert calls == ["user", "users/pilota/settings/billing/usage?year=2026&month=12"]


def test_stato_api_illeggibile(tmp_path):
    """GitHub non risponde: una riga, nessuna percentuale."""
    d = modulo().stato(repo(tmp_path), TODAY, fake_gh(None), REG)
    assert d["riga"] and d["percento"] is None


# ---------- 3. dove si vede: apertura della Regia e Piano ----------

FINTO = {"riga": "MINUTI-ACTIONS-G45", "oltre": True, "percento": 85}


def test_myaoki_mostra_il_consumo_all_apertura(tmp_path, monkeypatch, capsys):
    """`myaoki.py <cartella>` stampa la riga e la mette in `info["actions"]` (anche con --json)."""
    m = modulo()
    import myaoki
    r = repo(tmp_path)
    monkeypatch.setattr(m, "stato", lambda *a, **k: FINTO)
    assert myaoki.main([str(r)]) == 0
    assert "MINUTI-ACTIONS-G45" in capsys.readouterr().out
    assert myaoki.main([str(r), "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["actions"]["riga"] == "MINUTI-ACTIONS-G45"
