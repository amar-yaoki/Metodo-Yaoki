"""A.7 (lista METODO): registro dei costi dei servizi (_docs/SERVIZI.md) e i suoi avvisi.

Ogni servizio ha piano, soglia, tetto, frequenza e ultimo controllo; il prossimo controllo è calcolato.
Avvisi: senza tetto, vicino alla soglia (percentuale configurata nel registro), controllo scaduto,
non approvato dal pilota. Registro mancante o colonna mancante → avviso chiaro, mai un crash.
"""
import pytest
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piani  # noqa: E402
import gen_piano  # noqa: E402
import servizi  # noqa: E402

OGGI = date(2026, 10, 15)
HEAD = ("| Servizio | Progetto | Piano | Soglia gratuita | Costo oltre | Tetto impostato | Uso all'ultimo controllo "
        "| Frequenza | Ultimo controllo | Approvato | Fonte | Note |\n|---|---|---|---|---|---|---|---|---|---|---|---|\n")
CONF = "> Avviso vicino alla soglia: 80%\n\n"


def riga(servizio="GitHub Actions", progetto="METODO", soglia="2.000 min/mese", tetto="$0", uso="",
         freq="mensile", ultimo="01/10/2026", approvato=None):
    approvato = f"{gen_piano.FIRMA}:15/10" if approvato is None else approvato  # N.35: la firma è il pilota delle impostazioni
    return (f"| {servizio} | {progetto} | Free | {soglia} | a consumo | {tetto} | {uso} | {freq} | {ultimo} "
            f"| {approvato} | https://github.com/pricing | |\n")


def registro(*righe, conf=CONF):
    return servizi.parse("# Registro dei servizi\n\n" + conf + "## Servizi\n\n" + HEAD + "".join(righe))


def motivi(reg, oggi=OGGI):
    return [m for s in servizi.check(reg, oggi) for m in s["motivi"]]


def test_riga_in_regola_nessun_avviso():
    assert servizi.warnings(registro(riga(uso="1.400 min/mese")), OGGI) == []


def test_senza_tetto():
    for tetto in ("", "—", "nessuno"):
        assert any("senza tetto" in m for m in motivi(registro(riga(tetto=tetto))))


def test_vicino_alla_soglia_85_si_70_no():
    assert any("vicino alla soglia" in m for m in motivi(registro(riga(uso="1.700 min/mese"))))
    assert not any("vicino alla soglia" in m for m in motivi(registro(riga(uso="1.400 min/mese"))))
    assert any("vicino alla soglia" in m for m in motivi(registro(riga(uso="85%"))))


def test_soglia_di_avviso_dal_registro_non_dal_codice():
    reg = registro(riga(uso="1.400 min/mese"), conf="> Avviso vicino alla soglia: 60%\n\n")
    assert reg["soglia_avviso"] == 0.6
    assert any("vicino alla soglia" in m for m in motivi(reg))
    senza = registro(riga(uso="1.700 min/mese"), conf="")
    assert any("soglia di avviso" in w for w in servizi.warnings(senza, OGGI))


def test_controllo_mensile_scaduto_o_no():
    assert any("controllo scaduto" in m for m in motivi(registro(riga(ultimo="01/09/2026"))))
    assert not any("controllo scaduto" in m for m in motivi(registro(riga(ultimo="01/10/2026"))))


def test_mai_controllato_e_scaduto():
    assert any("controllo scaduto" in m for m in motivi(registro(riga(ultimo=""))))


def test_frequenze():
    ultimo = date(2026, 1, 31)
    assert servizi.next_check(ultimo, "settimanale") == date(2026, 2, 7)
    assert servizi.next_check(ultimo, "mensile") == date(2026, 2, 28)
    assert servizi.next_check(ultimo, "trimestrale") == date(2026, 4, 30)
    assert servizi.next_check(ultimo, "semestrale") == date(2026, 7, 31)
    assert servizi.next_check(ultimo, "annuale") == date(2027, 1, 31)
    assert servizi.next_check(ultimo, "ogni tanto") is None
    assert any("frequenza" in m for m in motivi(registro(riga(freq="ogni tanto"))))


def test_prossimo_controllo_calcolato():
    s = servizi.check(registro(riga(ultimo="01/10/2026", freq="mensile")), OGGI)[0]
    assert s["prossimo"] == date(2026, 11, 1)


def test_senza_firma_del_pilota_non_approvato():
    assert any("non approvato dal pilota" in m for m in motivi(registro(riga(approvato=""))))
    assert any("non approvato dal pilota" in m for m in motivi(registro(riga(approvato="Regia 15/10"))))


def test_registro_mancante(tmp_path):
    reg = servizi.read(tmp_path / "SERVIZI.md")
    ws = servizi.warnings(reg, OGGI)
    assert len(ws) == 1 and "registro dei servizi" in ws[0] and "non trovato" in ws[0]


def test_colonna_mancante():
    md = ("> Avviso vicino alla soglia: 80%\n\n| Servizio | Progetto | Piano |\n|---|---|---|\n"
          "| GitHub | METODO | Free |\n")
    ws = servizi.warnings(servizi.parse(md), OGGI)
    assert any("colonna" in w and "Tetto impostato" in w for w in ws)


def test_avviso_nomina_servizio_e_progetto():
    ws = servizi.warnings(registro(riga(servizio="Sentry", progetto="PROD", tetto="")), OGGI)
    assert ws and "Sentry" in ws[0] and "PROD" in ws[0] and "senza tetto" in ws[0]


def test_costi_per_progetto():
    reg = registro(riga(progetto="METODO"), riga(servizio="Sentry", progetto="PROD", tetto=""),
                   riga(servizio="VPS", progetto="prod"))
    c = servizi.by_project(reg, OGGI)
    assert c["METODO"] == {"servizi": 1, "con_avvisi": 0, "motivi": {}}
    assert c["PROD"]["servizi"] == 2 and c["PROD"]["con_avvisi"] == 1
    assert c["PROD"]["motivi"] == {"senza tetto": 1}


def test_piano_dei_piani_riga_costi(tmp_path):
    reg = registro(riga(servizio="Sentry", progetto="METODO", tetto=""))
    p = {"nome": "Metodo Yaoki", "sigla": "METODO", "fonte": "x.md", "piano": tmp_path / "PIANO-METODO.html",
         "gruppi": {"urgenze": [], "verificare": [], "in_corso": []}, "prossimo": None, "rotta_msg": "",
         "colore": gen_piani.colour(0)}
    p["costi"] = servizi.by_project(reg, OGGI).get("METODO")
    page = gen_piani.render([p], tmp_path, "15/10/2026")
    assert "Costi" in page and "1 servizio" in page and "senza tetto" in page
    p["costi"] = None
    assert "nessun servizio registrato" in gen_piani.render([p], tmp_path, "15/10/2026")


def test_registro_vero_si_legge():
    if any(m in servizi.REGISTRO.read_text(encoding="utf-8").lower() for m in ("modello vuoto", "empty template")):
        pytest.skip("solo nel banco di lavoro: _docs/SERVIZI.md")
    """Il registro del repo si legge senza problemi di forma (i vuoti diventano avvisi, non errori)."""
    reg = servizi.read(servizi.REGISTRO)
    assert reg["problemi"] == [] and reg["servizi"] and reg["soglia_avviso"] is not None


# Giro 2 (il pilota 15/10): riquadro «Costi dei servizi» aperto in cima al Piano del Metodo.
import gen_piano  # noqa: E402


def test_voci_del_riquadro_costi():
    reg = registro(riga(uso="1.400 min/mese"), riga(servizio="Sentry", progetto="PROD", tetto=""))
    assert servizi.entries(reg, OGGI) == [{"servizio": "Sentry", "progetto": "PROD", "motivi": ["senza tetto"]}]
    assert servizi.entries(registro(riga(uso="1.400 min/mese")), OGGI) == []


def test_registro_rotto_e_una_voce_del_riquadro(tmp_path):
    voci = servizi.entries(servizi.read(tmp_path / "SERVIZI.md"), OGGI)
    assert len(voci) == 1 and voci[0]["servizio"] == "Registro dei servizi" and "non trovato" in voci[0]["motivi"][0]


def test_costi_fuori_dalle_cose_da_sistemare():
    data = {"avvisi": ["X.1: nota lunga"]}
    gen_piano.add_costs(data, registro(riga(servizio="Sentry", tetto="")), OGGI)
    assert data["avvisi"] == ["X.1: nota lunga"]
    assert data["costi"][0]["servizio"] == "Sentry" and data["costi"][0]["motivi"] == ["senza tetto"]


def test_riquadro_costi_in_cima_e_messaggio_vuoto():
    page = gen_piano.TEMPLATE.read_text(encoding="utf-8")
    assert page.index('id="attention"') < page.index('id="costi"') < page.index('aria-label="Riepilogo"')
    assert "Costi dei servizi" in page and "Nessun avviso sui costi" in page
    assert "costi dei servizi</small>" not in page  # non più tra le «cose da sistemare»
