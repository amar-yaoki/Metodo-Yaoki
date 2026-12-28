"""N.47 (lista METODO): spiegazioni (i) e conferma delle voci critiche nel pannello.

Ogni voce delle impostazioni (aree comprese) ha accanto al nome una (i) che apre sotto una spiegazione breve in IT/EN,
anche da tastiera e da telefono (`<details>`/`<summary>`, niente JavaScript); le spiegazioni lunghe di oggi (giro
leggero, prova del deploy) stanno dentro la loro (i). Un cambio di una voce critica (prova del deploy, giro veloce, aree,
tetto di spesa) non si salva finché il pilota non conferma, con l'elenco «voce: da → a».
"""
import html
import json
import re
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
          "prova_deploy": "ci", "risposte": "easy", "modalita": "standard",
          "aree": {"qualita": True, "sicurezza": True}, "manuale": "", "lingua": "it", "tetto_spesa_eur_mese": 10,
          "consigli_risparmio": True, "ia_economica": True}


def make_metodo(tmp_path: Path) -> Path:
    """Un Metodo finto."""
    root = tmp_path / "metodo"
    for d in (".metodo", ".claude/commands", ".claude/skills"):
        (root / d).mkdir(parents=True, exist_ok=True)
    (root / ".metodo" / "impostazioni.json").write_text(json.dumps({"progetto": "Metodo Yaoki", "manuale": ""}),
                                                        encoding="utf-8")
    return root


@pytest.fixture()
def avvia(tmp_path, monkeypatch):
    """Avvia un pannello su 127.0.0.1."""
    avviati = []

    def make(lingua: str = "it"):
        """Un pannello nuovo con le impostazioni di VALORI."""
        monkeypatch.setattr(pannello, "METODO", make_metodo(tmp_path))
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
    """GET con urllib."""
    with urllib.request.urlopen(url, timeout=30) as r:
        return r.read().decode("utf-8")


def post(url: str, fields: dict) -> tuple[int, str]:
    """POST di un modulo; i codici d'errore tornano come codice."""
    body = urllib.parse.urlencode(fields).encode("utf-8")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data=body, method="POST"), timeout=60) as r:
            return r.status, r.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")


def modulo(**over) -> dict:
    """I campi che manda il modulo della pagina, con i valori di VALORI (sì/no per i booleani)."""
    out = {"azione": "imposta"}
    for key, value in VALORI.items():
        if isinstance(value, bool):
            out[key] = "sì" if value else "no"
        elif isinstance(value, dict):
            out.update({f"aree.{a}": ("sì" if b else "no") for a, b in value.items()})
        else:
            out[key] = str(value)
    out.update(over)
    return out


def campi(page: str) -> list[str]:
    """I blocchi `y-field` della pagina, uno per voce: dal riquadro fino al suo campo (N.48: le voci stanno in due
    sezioni, Base e Avanzate, quindi un riquadro non è sempre seguito da un altro o dal pulsante)."""
    return re.findall(r'<div class="y-field">.*?(?:</select>|<input class="y-input"[^>]*>)', page, flags=re.S)


def salvate(repo: Path) -> dict:
    """Le impostazioni scritte nel file del progetto."""
    return json.loads((repo / ".metodo" / "impostazioni.json").read_text(encoding="utf-8"))


# ---------- (i) per ogni voce ----------

@pytest.mark.parametrize("lingua", ["it", "en"])
def test_ogni_voce_ha_la_sua_i_con_la_spiegazione(avvia, lingua):
    _, p = avvia(lingua)
    blocchi = campi(get(p.url()))
    voci = [k for k in impostazioni.DEFAULTS if k != "aree"] + [f"aree.{a}" for a in VALORI["aree"]]
    assert len(blocchi) == len(voci)
    for blocco in blocchi:
        assert '<details class="y-info">' in blocco and "<summary" in blocco, blocco[:200]
        spiegazione = blocco.split("<details", 1)[1].split("</summary>", 1)[1].split("</details>", 1)[0]
        assert len(re.sub(r"<[^>]+>", "", spiegazione).strip()) > 20, blocco[:200]


def test_la_i_ha_un_nome_accessibile_con_la_voce(avvia):
    _, p = avvia("en")
    page = get(p.url())
    assert re.search(r'<summary[^>]*aria-label="Explanation: Pilot"', page)


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_le_spiegazioni_sono_diverse_per_lingua_e_tutte_nel_dizionario(lingua):
    """Ogni voce (e le aree, con `aree`) ha almeno una spiegazione; italiano e inglese non sono uguali."""
    for key in impostazioni.DEFAULTS:
        assert pannello.HELP[key]
        for chiave in pannello.HELP[key]:
            assert pannello.t(chiave, "it") != pannello.t(chiave, "en")


def test_le_spiegazioni_lunghe_stanno_dentro_la_loro_i(avvia):
    _, p = avvia("it")
    page = get(p.url())
    for key, chiave in (("giro_veloce", "help_light_run"), ("prova_deploy", "help_prova_deploy")):
        blocco = next(b for b in campi(page) if f'name="{key}"' in b)
        dentro = blocco.split('<details class="y-info">', 1)[1].split("</details>", 1)[0]
        assert html.escape(pannello.t(chiave, "it")) in dentro
        assert html.escape(pannello.t(chiave, "it")) not in blocco.split("</details>", 1)[1]


# ---------- conferma delle voci critiche ----------

@pytest.mark.parametrize("over, voce", [
    ({"prova_deploy": "locale"}, "prova_deploy"),
    ({"giro_veloce": "no"}, "giro_veloce"),
    ({"aree.sicurezza": "no"}, "aree"),
    ({"tetto_spesa_eur_mese": "50"}, "tetto_spesa_eur_mese"),
])
def test_una_voce_critica_non_si_salva_senza_conferma(avvia, over, voce):
    repo, p = avvia("it")
    prima = salvate(repo)
    code, page = post(f"{p.base}/imposta?t={p.secret}", modulo(**over))
    assert code == 200
    assert salvate(repo) == prima  # niente scritto
    esito = page.split('id="esito"', 1)[1].split("</section>", 1)[0]
    assert 'name="conferma" value="sì"' in esito
    assert "→" in esito


def test_l_elenco_dice_voce_da_e_a(avvia):
    _, p = avvia("en")
    code, page = post(f"{p.base}/imposta?t={p.secret}", modulo(prova_deploy="locale", lingua="en"))
    esito = page.split('id="esito"', 1)[1].split("</section>", 1)[0]
    assert "Deploy proof" in esito and "GitHub CI → local run" in esito


def test_con_la_conferma_si_salva_tutto(avvia):
    repo, p = avvia("it")
    code, page = post(f"{p.base}/imposta?t={p.secret}",
                      modulo(prova_deploy="locale", pilota="Bea", **{"aree.sicurezza": "no", "conferma": "sì"}))
    assert code == 200
    s = salvate(repo)
    assert s["prova_deploy"] == "locale" and s["pilota"] == "Bea" and s["aree"]["sicurezza"] is False
    assert "conferma" not in s


def test_il_modulo_di_conferma_porta_tutti_i_campi(avvia):
    repo, p = avvia("it")
    _, page = post(f"{p.base}/imposta?t={p.secret}", modulo(prova_deploy="locale", pilota="Bea"))
    esito = page.split('id="esito"', 1)[1].split("</section>", 1)[0]
    nascosti = dict(re.findall(r'<input type="hidden" name="([^"]+)" value="([^"]*)">', esito))
    assert nascosti["pilota"] == "Bea" and nascosti["prova_deploy"] == "locale" and nascosti["conferma"] == "sì"
    assert f"/imposta?t={p.secret}" in esito
    code, _ = post(f"{p.base}/imposta?t={p.secret}", nascosti)
    assert code == 200 and salvate(repo)["prova_deploy"] == "locale"


def test_una_voce_non_critica_si_salva_subito(avvia):
    repo, p = avvia("it")
    code, _ = post(f"{p.base}/imposta?t={p.secret}", modulo(pilota="Bea", metafore="sì"))
    assert code == 200
    assert salvate(repo)["pilota"] == "Bea" and salvate(repo)["metafore"] is True


def test_il_cambio_di_lingua_in_testa_non_chiede_conferma(avvia):
    repo, p = avvia("it")
    code, _ = post(f"{p.base}/imposta?t={p.secret}", {"azione": "imposta", "lingua": "en"})
    assert code == 200 and salvate(repo)["lingua"] == "en"


def test_un_valore_sbagliato_resta_errore_e_non_chiede_conferma(avvia):
    repo, p = avvia("it")
    prima = salvate(repo)
    code, _ = post(f"{p.base}/imposta?t={p.secret}", modulo(tetto_spesa_eur_mese="tanto"))
    assert code == 400 and salvate(repo) == prima
