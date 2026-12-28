"""N.27 (lista METODO): la pagella dice quando è vecchia e che sta lavorando.

Aprire la scheda «Pagella» non ricalcola niente: mostra l'ultima pagella di questo computer con data e ora, letta da
`<cartella temporanea di sistema>/metodo-yaoki/pagella-<nome-progetto>.json` (mai nel repository del progetto né nel
Metodo). «Ricalcola» parte in un thread, una pagella alla volta: un secondo clic non ne avvia un'altra. La rotta
`/stato?t=<segreto>` dice la fase in corso (i nomi di `myaoki.PAGELLA_STEPS`, dati da `pagella(avanzamento=...)`) e il
tempo trascorso; senza segreto è 403. `pagella()` da riga di comando non cambia risultati né comportamento.
"""
import io
import json
import re
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from contextlib import redirect_stdout
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import impostazioni  # noqa: E402
import myaoki  # noqa: E402
import pannello  # noqa: E402


def make_repo(tmp_path: Path, nome: str = "Prova") -> Path:
    """A fake project repository with valid settings and a name (nothing real is touched)."""
    repo = tmp_path / "prog"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / ".metodo").mkdir()
    valori = dict(impostazioni.defaults(), progetto=nome, lingua="it")  # N.49: these checks read the Italian texts
    (repo / ".metodo" / "impostazioni.json").write_text(
        json.dumps(valori, ensure_ascii=False), encoding="utf-8", newline="\n")
    return repo


def get(url: str) -> tuple[int, str]:
    """GET with urllib; 403 and 404 come back as a code, not as an exception (303 is followed)."""
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def post(url: str, fields: dict) -> tuple[int, str]:
    body = urllib.parse.urlencode(fields, doseq=True).encode("utf-8")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, method="POST"), timeout=60) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def saved(text: str = "Pagella di Prova\n✓ una riga", quando: str = "21/10/2026, 09:15", secondi: float = 54.0) -> dict:
    """The content of the file the panel keeps outside the repositories."""
    return {"quando": quando, "secondi": secondi, "progetto": "Prova", "cartella": "C:/altrove/prog", "testo": text}


class FakePagella:
    """Una pagella finta che si ferma a metà: è il test a decidere quando finisce."""

    def __init__(self, monkeypatch, testo: str = "Pagella di Prova"):
        self.calls = 0
        self.fasi = []
        self.started = threading.Event()
        self.release = threading.Event()
        self.testo = testo
        monkeypatch.setattr(myaoki, "pagella", self)
        monkeypatch.setattr(myaoki, "show_pagella", lambda pag: print(pag["testo"]) or 0)

    def __call__(self, folder, today=None, avanzamento=None):
        self.calls += 1
        if avanzamento:
            avanzamento(myaoki.PAGELLA_STEPS[0])
            avanzamento(myaoki.PAGELLA_STEPS[1])
            self.fasi.append(myaoki.PAGELLA_STEPS[1])
        self.started.set()
        self.release.wait(timeout=30)
        return {"testo": self.testo}


@pytest.fixture()
def app(tmp_path, monkeypatch):
    """Il pannello su 127.0.0.1 con l'ultima pagella in una cartella del test (mai nel repository)."""
    monkeypatch.setattr(pannello, "CACHE_DIR", tmp_path / "metodo-yaoki")
    p = pannello.Pannello(make_repo(tmp_path), port=0).start()
    try:
        yield p
    finally:
        p.stop()


def start(p) -> tuple[int, str]:
    return post(p.url().replace("/?", "/pagella?"), {"azione": "pagella"})


def status_url(p) -> str:
    return f"{p.base}/stato?t={p.secret}"


def wait_done(p, seconds: float = 30) -> tuple[int, str]:
    """Aspetta la fine passando dall'indirizzo di stato, come fa il browser."""
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        code, page = get(status_url(p))
        if "La pagella sta girando" not in page:
            return code, page
        time.sleep(0.05)
    raise AssertionError("la pagella non è finita entro il tempo del test")


def test_l_ultima_pagella_si_legge_dal_file_temporaneo_e_si_vede_con_data_e_ora(app, monkeypatch):
    """Il file sta in `<temporanea>/metodo-yaoki/pagella-<nome-progetto>.json`: la scheda lo mostra con data e ora."""
    p = app
    fake = FakePagella(monkeypatch)
    f = pannello.CACHE_DIR / "pagella-Prova.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(saved(), ensure_ascii=False), encoding="utf-8")
    code, page = get(p.url())
    assert code == 200
    assert "Pagella di Prova" in page
    assert "Pagella del 21/10/2026, 09:15" in page
    assert "non è ancora stata calcolata" not in page
    assert "Ricalcola la pagella" in page
    assert fake.calls == 0  # aprire la scheda non ricalcola niente


def test_il_file_dell_ultima_pagella_sta_nella_cartella_temporanea_del_sistema(tmp_path):
    """Il percorso è quello del brief: temporanea di sistema, non `%LOCALAPPDATA%` né il repository."""
    temporanea = Path(tempfile.gettempdir()) / "metodo-yaoki"
    assert pannello.CACHE_DIR == temporanea
    p = pannello.Pannello(make_repo(tmp_path))
    try:
        assert p.cache_path() == temporanea / "pagella-Prova.json"
    finally:
        p.stop()


def test_lo_stato_senza_segreto_e_403(app):
    """`/stato` risponde solo al segreto di questo avvio: senza, 403."""
    p = app
    assert get(f"{p.base}/stato")[0] == 403
    assert get(f"{p.base}/stato?t=sbagliato")[0] == 403


def test_lo_stato_dice_la_fase_in_corso_e_il_tempo_trascorso(app, monkeypatch):
    """Mentre gira: 200 con la fase vera (dalla `avanzamento` di `pagella`) e i secondi trascorsi; finita, il risultato."""
    p = app
    fake = FakePagella(monkeypatch)
    code, page = start(p)
    assert code == 200 and "La pagella sta girando" in page
    assert fake.started.wait(5)
    assert fake.fasi == [myaoki.PAGELLA_STEPS[1]]  # la fase arriva da `myaoki.pagella(avanzamento=...)`
    code, page = get(status_url(p))
    assert code == 200
    assert "Fase 2 di 4" in page and myaoki.PAGELLA_STEPS[1] in page
    assert re.search(r"Tempo trascorso: <strong>\d+:\d\d</strong>", page)
    assert 'http-equiv="refresh" content="1;url=/stato?t=' in page
    assert "Pagella di Prova" not in page  # il risultato non c'è ancora
    fake.release.set()
    code, page = wait_done(p)
    assert code == 200 and "Pagella di Prova" in page
    assert re.search(r"Pagella del \d\d/\d\d/\d{4}, \d\d:\d\d", page)


def test_un_secondo_clic_non_avvia_una_seconda_pagella(app, monkeypatch):
    """Due «Ricalcola» di fila: una sola pagella (una alla volta per progetto)."""
    p = app
    fake = FakePagella(monkeypatch)
    start(p)
    assert fake.started.wait(5)
    code, page = start(p)
    assert code == 200 and "La pagella sta girando" in page
    assert fake.calls == 1
    fake.release.set()
    wait_done(p)


def test_pagella_da_riga_di_comando_da_lo_stesso_risultato(tmp_path, monkeypatch):
    """`pagella()` senza `avanzamento` fa lo stesso lavoro e dà lo stesso testo di prima (le fasi si possono solo guardare)."""
    repo = make_repo(tmp_path)
    monkeypatch.setattr(myaoki, "prefetch_hooks", lambda r, cache, progress=None: None)
    monkeypatch.setattr(myaoki, "rule_result", lambda *a, **k: ("ok", "finto"))
    monkeypatch.setattr(myaoki, "upstream_status", lambda r: {"commit": 0, "remoto": "origin/main", "motivo": ""})

    def testo(pag: dict) -> str:
        buf = io.StringIO()
        with redirect_stdout(buf):
            myaoki.show_pagella(pag)
        return buf.getvalue()

    senza = myaoki.pagella(repo)
    fasi = []
    con = myaoki.pagella(repo, avanzamento=fasi.append)
    assert con == senza
    assert testo(con) == testo(senza)
    assert fasi == list(myaoki.PAGELLA_STEPS)  # una chiamata per fase, in ordine, con il nome della fase
