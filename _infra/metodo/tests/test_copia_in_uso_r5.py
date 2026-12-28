"""R.5 (lista METODO), dopo la quarta lettura: gli script lanciati dentro la copia pubblica vera, letti da ciò che stampano.

Leggere il codice non bastava: nomi di regole e di profili, valori interni (`completo`, `vecchia`, `macchina`), messaggi degli hook
nelle prove del pilota e numeri all'italiana si vedono solo in uso. Nel banco di lavoro le stesse uscite restano italiane.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from test_copie_da_sole_r5 import HERE, run

ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(HERE.parent / "piano")]
import controlla_generati  # noqa: E402
import controlla_inglese  # noqa: E402
import controlla_regole  # noqa: E402
import gen_manuale  # noqa: E402
import gen_piano  # noqa: E402
import misura_contesto  # noqa: E402
import misura_sessioni  # noqa: E402
import originali  # noqa: E402
import testi  # noqa: E402
import tipo_giro  # noqa: E402

VOCI = testi.VOCI


@pytest.fixture(scope="module")
def copia(tmp_path_factory) -> Path:
    """The public copy as the export writes it (read only: a test that writes makes its own)."""
    dest = tmp_path_factory.mktemp("copia") / "m"
    r = run(HERE / "esporta_metodo.py", "--dest", str(dest), cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr
    return dest


def lancia(root: Path, script: str, *args: str) -> subprocess.CompletedProcess:
    # the time is not under test: with the whole suite around, a proof with real commits goes from 7 to more than 33 seconds
    r = run(root / "_infra" / script, *args, cwd=root, timeout=180)
    assert "Traceback" not in r.stderr, r.stderr
    return r


@pytest.fixture()
def inglese(monkeypatch):
    """The scripts imported here speak the language of the public copy."""
    monkeypatch.setattr(originali, "lingua_scelta", lambda root=None: "en")


# ---- gli script nella copia

@pytest.mark.parametrize("script, visto", [
    ("metodo/controlla_doppioni.py", "never «git add -A» → nowhere"),
    ("metodo/controlla_regole.py", "machine"),
    ("metodo/controlla_mappa.py", "skipped"),
    ("metodo/controlla_generati.py", "ESITO:"),
    ("metodo/controlla_revisioni.py", "never reviewed"),
    ("metodo/controlla_coerenza.py", "ESITO:"),
    ("metodo/prova_doppioni.py", "ESITO:"),
    ("metodo/misura_contesto.py", "always:"),
])
def test_lo_script_nella_copia_parla_inglese(copia, script, visto):
    out = lancia(copia, script).stdout
    assert visto in out, out
    italiane = [r for r in out.splitlines() if controlla_inglese.messaggio_italiano(r)
                or re.search(r"\b(macchina|progetto|pilota|revisione|definizione|solo-testo|da-decidere|sempre|lavoro|regia)\s*:?\s+\d", r)]
    assert italiane == []


@pytest.mark.parametrize("script, italiano", [
    ("prova_doppioni.py", r"\bcopia in\b"),
    ("prova_kernel.py", r"cambio|arrotondamento|invarianti|cifre"),
    ("prova_letto.py", r"rimandato|fatto|grazie"),
    ("prova_consumo.py", r"lunga"),
    ("prova_stati.py", r"verdi"),
])
def test_le_frasi_di_esempio_delle_prove_del_pilota(copia, script, italiano, tmp_path, monkeypatch):
    monkeypatch.setenv("USERPROFILE", str(tmp_path))  # an empty home: not the real session logs of who runs the test
    monkeypatch.setenv("HOME", str(tmp_path))
    out = lancia(copia, f"metodo/{script}").stdout
    assert out and not re.findall(italiano, out), out


def test_piano_e_sempre_nei_testi_inglesi():
    assert [k for k, v in VOCI.items() if re.search(r"\b(Piano|Piani)\b|«sempre»", v["en"])] == []


def test_la_mappa_nella_copia_non_e_un_errore_ma_nel_banco_si(copia, tmp_path):
    assert lancia(copia, "metodo/controlla_mappa.py").returncode == 0
    import controlla_mappa
    with pytest.raises(FileNotFoundError):
        controlla_mappa.check(HERE / "mappa_nucleo.json", tmp_path)


@pytest.mark.parametrize("script", ["prova_guardia.py", "prova_prove.py", "prova_stati.py"])
def test_i_messaggi_degli_hook_nelle_prove_del_pilota(copia, script):
    out = lancia(copia, f"metodo/{script}").stdout
    motivi = re.findall(r"^ +message: ?(.*)$", out, re.M)
    assert motivi and not [m for m in motivi if re.search(r"\b(AVVISO|BLOCCATO|PROVA FALSA|ATTENZIONE|riga|della|nella|senza)\b", m)], out


def test_la_prova_della_guardia_mostra_il_motivo_della_guardia():
    out = lancia(ROOT, "metodo/prova_guardia.py").stdout
    motivi = re.findall(r"^ +messaggio: ?(.*)$", out, re.M)
    assert motivi and not [m for m in motivi if "non_copiare" in m], out


def test_la_lista_vuota_della_copia(copia):
    testo = (copia / "_docs" / "ACCETTAZIONE-PROGETTO-R01.md").read_text(encoding="utf-8")
    assert "(pilot only)" in testo and "<pilot>:gg/mm" in testo and "(see `_docs/metodo/lavoro/SKILL.md`)" in testo
    assert not re.search(r"solo il pilota|<pilota>|configurazione|\(vedi", testo)


def test_il_piano_della_copia(copia, tmp_path):
    root = tmp_path / "m"
    shutil.copytree(copia, root)
    lista = root / "_docs" / "ACCETTAZIONE-PROGETTO-R01.md"
    lista.write_text(lista.read_text(encoding="utf-8") + "| A.1 | T | x | sicurezza | da fare | 01/10 | criterio | |\n", encoding="utf-8")
    r = lancia(root, "piano/gen_piano.py", "--lista", "_docs/ACCETTAZIONE-PROGETTO-R01.md")
    assert r.returncode == 0, r.stdout + r.stderr
    dati = json.loads((root / "_docs" / "piano" / "PIANO-PROGETTO.json").read_text(encoding="utf-8"))
    assert dati["meta"]["stati"]["da_fare"] == "To do" and dati["meta"]["stati"]["verificato"] == "Verified"
    pagina = (root / "_docs" / "piano" / "PIANO-PROGETTO.html").read_text(encoding="utf-8")
    assert 'toLocaleString("it-IT"' not in pagina and "document.documentElement.lang" in pagina


def test_le_frasi_tra_virgolette_dei_documenti(copia):
    italiano = re.compile(r"da riempire|Metafora:|«fresca»|— [Tt]itolo»|Sigla sempre|«Prodotto|ammessa: motivo|«Supervisore»")
    trovate = [f"{f.relative_to(copia)}: {x}" for f in sorted(copia.rglob("*.md")) if ".it." not in f.name
               for x in italiano.findall(f.read_text(encoding="utf-8"))]
    assert trovate == []


def test_i_tipi_di_controllo_hanno_il_nome_che_si_stampa():
    assert [k for k, v in VOCI.items() if re.search(r"«(pilota|revisione|macchina)»", v["en"])] == []


@pytest.mark.parametrize("lingua, atteso", [("it", "Pilota 11/10"), ("en", "Pilot 11/10")])
def test_chi_ha_verificato_nel_piano(lingua, atteso):
    punto = {"id": "A.1", "data": "11/10", "prove": ["ia:x", "pilota:11/10"]}
    gen_piano.work_log({"meta": {"firma": "pilota"}, "sections": [{"items": [punto]}]}, [], lingua)
    assert punto["lavoro"]["verificato"] == atteso


# ---- valori interni, stati e numeri

@pytest.mark.parametrize("lingua, attese", [("it", ["Qualità del codice", "UX", "Sicurezza", "SEO"]), ("en", ["Code quality", "UX", "Security", "SEO"])])
def test_le_aree_del_cruscotto(lingua, attese):
    assert [t["label"] for t in gen_piano.area_tiles({"sections": []}, lingua)] == attese


@pytest.mark.parametrize("riga", ["Qualità del codice", "Code quality"])
def test_la_tabella_dell_obiettivo_si_legge_nelle_due_lingue(riga):
    dati = {"sections": [{"scorecard": [{"area": riga, "oggi": "5", "obiettivo": "8"}], "items": []}]}
    assert gen_piano.area_tiles(dati, "en")[0]["voto"] == "5"


def appendice() -> str:
    voce = {"id": "A.1", "criterio": "x", "stato": "provato", "data": "", "affidabilita": None}
    return gen_piano.latex_appendix({"meta": {"fonte": "l.md"}, "sections": [{"title": "S", "scorecard": [], "items": [voce]}]})


def test_gli_stati_nell_appendice_del_manuale(monkeypatch):
    assert "Provato, attende il pilota" in appendice()
    monkeypatch.setattr(originali, "lingua_scelta", lambda root=None: "en")
    assert "Tested, awaiting the pilot" in appendice()


def test_la_lingua_di_latex(copia):
    assert r"\usepackage[italian]{babel}" in gen_manuale.preamble()
    r = subprocess.run([sys.executable, "-B", "-c", "import gen_manuale; print(r'[english]{babel}' in gen_manuale.preamble())"],
                       cwd=copia / "_infra" / "metodo", capture_output=True, text=True, encoding="utf-8", timeout=60,
                       env={k: v for k, v in os.environ.items() if k != originali.AMBIENTE})
    assert r.stdout.strip() == "True", r.stdout + r.stderr


def test_i_numeri_seguono_la_lingua(monkeypatch):
    assert testi.numero(12000) == "12.000" and misura_contesto.n(12000) == "12.000"
    monkeypatch.setattr(originali, "lingua_scelta", lambda root=None: "en")
    assert testi.numero(12000) == "12,000" and misura_contesto.n(12000) == "12,000"


@pytest.mark.parametrize("lingua, numero", [("it", "12.000"), ("en", "12,000")])
def test_misura_sessioni_non_tocca_le_virgole_del_titolo(monkeypatch, capsys, lingua, numero):
    from datetime import datetime, timezone
    riga = {"percento": 6, "oltre": False, "copia_di": "", "max_token": 12000, "ultimo": datetime.now(timezone.utc), "titolo": "Uno, due"}
    monkeypatch.setattr(misura_sessioni, "measure", lambda *a: [riga])
    monkeypatch.setattr(originali, "lingua_scelta", lambda root=None: lingua)
    misura_sessioni.main([])
    out = capsys.readouterr().out
    assert "Uno, due" in out and numero in out


def test_lo_stato_di_una_copia_nei_generati(monkeypatch, inglese):
    monkeypatch.setattr(controlla_generati, "STATUS", [lambda root: [{"repo": "PJ-x", "stato": "vecchia"}, {"repo": "PJ-y", "stato": "mancante"}]])
    righe = "\n".join(controlla_generati.problemi_copie())
    assert "old" in righe and "missing" in righe and not re.search("vecchia|mancante", righe)


@pytest.mark.parametrize("lingua, tipo", [("it", "completo:"), ("en", "full:")])
def test_il_tipo_di_giro(monkeypatch, capsys, tmp_path, lingua, tipo):
    monkeypatch.setattr(originali, "lingua_scelta", lambda root=None: lingua)
    monkeypatch.setattr(tipo_giro, "find_base", lambda *a: "b")
    monkeypatch.setattr(tipo_giro, "decide", lambda *a: {"tipo": "completo", "motivo": "m", "file": [], "base": "b"})
    tipo_giro.main([str(tmp_path)])
    assert capsys.readouterr().out.startswith(tipo)
    tipo_giro.main([str(tmp_path), "--json"])
    assert json.loads(capsys.readouterr().out)["tipo"] == "completo"  # il valore letto dai workflow non cambia


def test_il_tipo_di_giro_senza_dizionario_resta_il_valore(monkeypatch, capsys, tmp_path):
    monkeypatch.setitem(sys.modules, "testi", None)
    monkeypatch.setattr(tipo_giro, "find_base", lambda *a: "b")
    monkeypatch.setattr(tipo_giro, "decide", lambda *a: {"tipo": "leggero", "motivo": "m", "file": [], "base": "b"})
    tipo_giro.main([str(tmp_path)])
    assert capsys.readouterr().out.startswith("leggero:")


def test_ogni_riscontro_ha_un_nome():
    from myaoki import CHECK_NAMES
    assert set(CHECK_NAMES) == set(controlla_regole.RISCONTRI)


# ---- parole nel dizionario, nell'aiuto e nei documenti

@pytest.mark.parametrize("chiave, no", [
    ("script.controlla_checklist.unsigned", "<pilota>"), ("script.tipo_giro.red_bad_rerun", "ROSSO"),
    ("script.tipo_giro.not_green", "esito «"), ("script.gen_piano.measure_no_command", "CRITICA,")])
def test_il_dizionario_inglese(chiave, no):
    assert no not in VOCI[chiave]["en"]


def test_l_aiuto_inglese_di_myaoki():
    import myaoki
    assert not re.search(r"\b(macchina|progetto →|pilota →|revisione →|definizione|già in lista|APPLICA-<nome>|aaaa)", myaoki.HELP_EN)


@pytest.mark.parametrize("rel, no", [
    ("collaborazione-ia/BRIEF.en.md", "to fill in: gg/mm"), ("lavoro/BRIEF-SESSIONE.en.md", "to fill in: gg/mm"),
    ("lavoro/SKILL.en.md", "by the pilot gg/mm"), ("sessione-memoria/SKILL.en.md", "the work one"), ("sessione-memoria/SKILL.en.md", "· alta")])
def test_i_documenti_inglesi(rel, no):
    documento = "_docs/metodo/" + rel.removesuffix(".en.md") + ".md"
    assert no not in originali.percorso(ROOT, documento, "en").read_text(encoding="utf-8")
