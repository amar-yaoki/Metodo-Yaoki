"""N.46 (lista METODO): il pannello più comodo.

In testa il personaggio (se c'è) con «Metodo Yaoki» e la revisione letta da `AGENTS.md` del Metodo (mai scritta a mano), a destra il
cambio di lingua IT/EN (salva la voce `lingua` come il campo del modulo); il riepilogo delle impostazioni in una
fisarmonica chiusa; i nomi delle aree tradotti in IT/EN (es. qualità/quality), nel riepilogo e nei campi.
"""
import json
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import impostazioni  # noqa: E402
import pannello  # noqa: E402

VALORI = {"pilota": "Anna Prova", "progetto": "Prova", "metafore": False, "personaggi": True, "giro_veloce": True,
          "risposte": "easy", "modalita": "standard", "aree": {"qualita": True, "sicurezza": True, "operazioni": False},
          "manuale": "", "lingua": "it", "tetto_spesa_eur_mese": 10, "consigli_risparmio": True, "ia_economica": True}


def make_metodo(tmp_path: Path, revisione: str = "R07") -> Path:
    """Un Metodo finto con il suo AGENTS.md: la revisione del pannello viene da qui."""
    root = tmp_path / "metodo"
    for d in (".metodo", ".claude/commands", ".claude/skills"):
        (root / d).mkdir(parents=True, exist_ok=True)
    (root / ".metodo" / "impostazioni.json").write_text(json.dumps({"progetto": "Metodo Yaoki", "manuale": ""}),
                                                        encoding="utf-8")
    (root / "AGENTS.md").write_text(f"# METODO\n> Metodo Yaoki {revisione} (prima SCA R03), autore Prova.\n",
                                    encoding="utf-8")
    return root


@pytest.fixture()
def avvia(tmp_path, monkeypatch):
    """Avvia un pannello su 127.0.0.1 con le impostazioni date."""
    avviati = []

    def make(lingua: str = "it", revisione: str = "R07"):
        monkeypatch.setattr(pannello, "METODO", make_metodo(tmp_path, revisione))
        monkeypatch.setattr(pannello, "CACHE_DIR", tmp_path / "cache")
        repo = tmp_path / "prog"
        repo.mkdir(exist_ok=True)
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        (repo / ".metodo").mkdir(exist_ok=True)
        (repo / ".metodo" / "impostazioni.json").write_text(json.dumps(dict(VALORI, lingua=lingua), ensure_ascii=False),
                                                            encoding="utf-8")
        p = pannello.Pannello(repo, port=0).start()
        avviati.append(p)
        return repo, p

    yield make
    for p in avviati:
        p.stop()


def get(url: str) -> str:
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode("utf-8")


def post(url: str, fields: dict) -> tuple[int, str]:
    body = urllib.parse.urlencode(fields).encode("utf-8")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, method="POST"), timeout=60) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def parte_alta(page: str) -> str:
    """La testata della pagina (dentro <header>)."""
    return page.split("<header", 1)[1].split("</header>", 1)[0]


def test_in_testa_metodo_yaoki_con_la_revisione_letta_da_agents(avvia):
    _, p = avvia("it", "R07")
    head = parte_alta(get(p.url()))
    assert "Metodo Yaoki R07" in head
    _, p2 = avvia("it", "R09")
    assert "Metodo Yaoki R09" in parte_alta(get(p2.url()))


def test_revisione_senza_agents_non_rompe_la_pagina(avvia):
    _, p = avvia("it")
    (pannello.METODO / "AGENTS.md").unlink()
    head = parte_alta(get(p.url()))
    assert "Metodo Yaoki" in head


def test_il_cambio_di_lingua_sta_in_testa_e_salva_la_voce(avvia):
    repo, p = avvia("it")
    head = parte_alta(get(p.url()))
    assert 'name="lingua" value="en"' in head and 'name="lingua" value="it"' in head
    assert f"/imposta?t={p.secret}" in head
    code, page = post(f"{p.base}/imposta?t={p.secret}", {"azione": "imposta", "lingua": "en"})
    assert code == 200
    salvate = json.loads((repo / ".metodo" / "impostazioni.json").read_text(encoding="utf-8"))
    assert salvate["lingua"] == "en"
    assert salvate["aree"] == VALORI["aree"] and salvate["pilota"] == "Anna Prova"  # il resto non cambia
    assert '<html lang="en">' in page


def test_la_lingua_attiva_e_segnata(avvia):
    _, p = avvia("en")
    head = parte_alta(get(p.url()))
    assert 'value="en" aria-pressed="true"' in head and 'value="it" aria-pressed="false"' in head


def test_il_riepilogo_sta_in_una_fisarmonica_chiusa(avvia):
    _, p = avvia("it")
    page = get(p.url())
    sezione = page.split('id="impostazioni"', 1)[1].split("</section>", 1)[0]
    assert "<details" in sezione and "<details open" not in sezione
    dentro = sezione.split("<details", 1)[1].split("</details>", 1)[0]
    assert "<summary" in dentro and 'class="y-list righe"' in dentro


@pytest.mark.parametrize("lingua, attese, vietate", [
    ("it", ["qualità", "sicurezza", "operazioni"], ["qualita,", ": qualita"]),
    ("en", ["quality", "security", "operations"], ["qualita", "sicurezza", "operazioni"]),
])
def test_i_nomi_delle_aree_sono_tradotti_nel_riepilogo(lingua, attese, vietate):
    righe = dict(impostazioni.summary_easy(VALORI, lingua))
    aree = righe["Aree e fasi" if lingua == "it" else "Areas and phases"]
    for parola in attese:
        assert parola in aree
    for parola in vietate:
        assert parola not in aree


def test_area_sconosciuta_resta_col_suo_nome():
    righe = dict(impostazioni.summary_easy(dict(VALORI, aree={"ui": True}), "en"))
    assert righe["Areas and phases"] == "included: ui"


def test_i_nomi_delle_aree_sono_tradotti_nei_campi(avvia):
    _, p = avvia("en")
    page = get(p.url())
    assert ">Area: quality</label>" in page and ">Area: security</label>" in page
    assert 'name="aree.qualita"' in page  # la chiave salvata non cambia


@pytest.mark.parametrize("da, a", [("it", "en"), ("en", "it")])
def test_dopo_il_cambio_di_lingua_l_esito_e_nella_lingua_nuova(avvia, da, a):
    """Caso del pilota 21/11: premuto EN, il messaggio «Impostazioni scritte…» restava in italiano."""
    _, p = avvia(da)
    code, page = post(f"{p.base}/imposta?t={p.secret}", {"azione": "imposta", "lingua": a})
    assert code == 200
    esito = page.split('id="esito"', 1)[1].split("</section>", 1)[0]
    atteso = pannello.t("settings_saved", a).split("{", 1)[0].strip()
    vecchio = pannello.t("settings_saved", da).split("{", 1)[0].strip()
    assert atteso in esito and vecchio not in esito
