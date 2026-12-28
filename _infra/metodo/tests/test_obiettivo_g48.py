"""G.48–G.52: la tabella Obiettivo 8+ e la Rotta controllate dalla macchina (obiettivo.py, gen_piano.py, guardia_stati.py)."""
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

METODO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(METODO), str(METODO.parent / "piano")]
import gen_piano  # noqa: E402
import guardia_stati  # noqa: E402
import myaoki  # noqa: E402
import obiettivo  # noqa: E402

OGGI = date(2026, 12, 22)
ENV_GIT = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "core.hooksPath=/dev/null", "-c", "commit.gpgsign=false"]


def lista(titolo="(misurato il 20/12)", codice="Q.1", ux="U.1", rotta="- 1. Q.1", q1="da fare", colonna="", voti=("5,5", "7")) -> str:
    """Una lista finta con due aree, la Rotta e tre punti."""
    testa, giorni = ("", ("", "")) if not colonna else (" Misurata il |", tuple(f" {g} |" for g in colonna.split(",")))
    return f"""# ACCETTAZIONE X R01

## Obiettivo 8+ — voto per area {titolo}

| Area | Oggi | Obiettivo | Punti che portano a 8 | Come si misura |{testa}
|---|---|---|---|---|{'---|' if testa else ''}
| Codice | {voti[0]} | 8 | {codice} | lint |{giorni[0]}
| UX | {voti[1]} | 8 | {ux} | axe |{giorni[1]}

## Rotta — ordine

{rotta}

## Urgenze

## Fase 1

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| Q.1 | Uno | c | bug | {q1} | 01/12 | criterio | |
| Q.2 | Due | c | bug | da fare | 01/12 | criterio | |
| U.1 | Tre | c | ui | da fare | 01/12 | criterio | |
"""


def avvisi(md: str) -> list[str]:
    """Gli avvisi della Regia sulla lista finta."""
    return gen_piano.regia_sections(gen_piano.parse(md), OGGI)


# ---------- G.48: età della misura ----------

def test_lista_sana_nessun_avviso():
    assert avvisi(lista()) == []


def test_la_data_di_una_decisione_non_e_una_misura():
    out = avvisi(lista(titolo="(misurato dalla Regia)", ux="U.1 (al posto di Q.2, pilota 21/12)"))
    assert len(out) == 1 and "Obiettivo" in out[0]


def test_colonna_misurata_il_dice_quale_area_e_vecchia():
    out = avvisi(lista(colonna="16/10,22/12"))
    assert len(out) == 1 and "Codice" in out[0] and "UX" not in out[0]


def test_colonna_senza_data_e_area_vecchia():
    out = avvisi(lista(colonna="22/12,—"))
    assert len(out) == 1 and "UX" in out[0]


# ---------- G.49: punti citati nella tabella ----------

@pytest.mark.parametrize("cella, attesi", [
    ("Q.1, Q.2", ["Q.1", "Q.2"]),
    ("Q.27 (al posto di Q.16, pilota 21/10), U.1–U.3, UX.2a", ["Q.27", "U.1", "U.2", "U.3", "UX.2a"]),
    ("Fase 1", []), ("—", []), ("IA.4, A-10", ["IA.4", "A-10"]),
])
def test_legge_i_punti_della_cella(cella, attesi):
    assert obiettivo.punti(cella) == attesi


@pytest.mark.parametrize("md, punto", [(lista(q1="NON approvato"), "Q.1"), (lista(q1="superato da Q.2"), "Q.1"), (lista(codice="Q.9"), "Q.9")])
def test_punto_non_valido_trovato(md, punto):
    data = gen_piano.parse(md)
    assert [(a, p) for a, p, _ in obiettivo.punti_non_validi(data)] == [("Codice", punto)]
    assert any(punto in w for w in gen_piano.regia_sections(data, OGGI))


def test_una_riga_che_tiene_piu_punti_vale_per_tutti():
    """Trovato su una lista vera il 22/12: una riga con ID «U.1–U.3» dava tre punti inesistenti."""
    md = lista(ux="U.1–U.3").replace("| U.1 | Tre", "| U.1–U.3 | Tre")
    assert obiettivo.punti_non_validi(gen_piano.parse(md)) == []


def repo(tmp_path: Path, prima: str, dopo: str) -> Path:
    """Un repository con la lista `prima` nel commit e `dopo` in stage."""
    def git(*a):
        subprocess.run(["git", *ENV_GIT, *a], cwd=tmp_path, check=True, capture_output=True)
    f = tmp_path / "ACCETTAZIONE-X-R01-01_12_2026.md"
    git("init", "-q")
    f.write_text(prima, encoding="utf-8")
    git("add", "-A")
    git("commit", "-qm", "a")
    f.write_text(dopo, encoding="utf-8")
    git("add", "-A")
    return tmp_path


def giudizio(r: Path):
    """La decisione della guardia sullo stage del repository."""
    return guardia_stati.check_staged(r, {"blocco_dal": "2026-01-01"}, OGGI)


def test_la_guardia_blocca_il_punto_diventato_non_approvato(tmp_path):
    d = giudizio(repo(tmp_path, lista(), lista(q1="NON approvato")))
    assert d.action == "blocca" and "Q.1" in d.reason and "Codice" in d.reason


def test_la_guardia_blocca_il_punto_inesistente(tmp_path):
    d = giudizio(repo(tmp_path, lista(), lista(codice="Q.1, Q.9")))
    assert d.action == "blocca" and "Q.9" in d.reason


def test_un_difetto_gia_scritto_non_ferma_gli_altri_lavori(tmp_path):
    assert giudizio(repo(tmp_path, lista(codice="Q.9"), lista(codice="Q.9", rotta="- 1. Q.1, poi Q.2"))).action == "consenti"


def test_una_lista_nuova_con_un_punto_inesistente_si_blocca(tmp_path):
    r = repo(tmp_path, lista(), lista())
    nuova = r / "ACCETTAZIONE-Y-R01-01_12_2026.md"
    nuova.write_text(lista(codice="Q.9"), encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=r, check=True)
    assert giudizio(r).action == "blocca"


def test_la_copia_della_guardia_porta_con_se_obiettivo():
    assert "obiettivo.py" in myaoki.GUARD_NEEDS["guardia_stati"]
    assert ".metodo/obiettivo.py" in {str(rel).replace("\\", "/") for rel, _ in myaoki.guard_copies()}


# ---------- G.50: la Rotta e l'area più bassa ----------

def test_rotta_senza_punti_dell_area_piu_bassa():
    out = avvisi(lista(rotta="- 1. U.1"))
    assert len(out) == 1 and "Codice" in out[0] and "Q.1" in out[0]


def test_rotta_con_un_intervallo_di_punti():
    assert avvisi(lista(codice="Q.2", rotta="- 1. Q.1–Q.3 e poi U.1")) == []


def test_area_piu_bassa_senza_punti_aperti():
    out = avvisi(lista(q1="verificato"))
    assert len(out) == 1 and "Codice" in out[0]


def test_a_pari_voto_contano_tutte_le_aree():
    out = avvisi(lista(voti=("5,5", "5.5")))
    assert len(out) == 1 and "UX" in out[0]


def test_area_gia_all_obiettivo_non_avvisa():
    assert avvisi(lista(voti=("8", "9"), rotta="- niente")) == []


# ---------- G.51: la misura cita il comando ----------

def test_ultima_misura_senza_comando(tmp_path):
    f = tmp_path / "CRITICA-X-R01-01_12_2026.md"
    f.write_text("# C\n\n## Misura del 01/11/2026\n\nmisura_aree.py PJ-x\n\n## Misura del 22/12/2026\n\nscript mio\n\n## Altro\n\nmisura_aree.py\n", encoding="utf-8")
    assert obiettivo.misura_senza_comando(tmp_path, "X") == "Misura del 22/12/2026"
    f.write_text("# C\n\n## Misura del 22/12/2026\n\nsh lancia.sh _infra/metodo/misura_aree.py PJ-x\n", encoding="utf-8")
    assert obiettivo.misura_senza_comando(tmp_path, "X") is None
    assert obiettivo.misura_senza_comando(tmp_path, "ALTRO") is None


# ---------- G.52: misure ferme ----------

def progetto(tmp_path: Path, prima: int, dopo: int) -> Path:
    """Un progetto con `prima` except generici 40 giorni fa e `dopo` oggi."""
    def commit(n: int, quando: str):
        (tmp_path / "a.py").write_text("try:\n    pass\nexcept Exception:\n    pass\n" * n, encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
        subprocess.run(["git", *ENV_GIT, "commit", "-qm", "x", "--allow-empty"], cwd=tmp_path, check=True, capture_output=True,
                       env={**__import__("os").environ, "GIT_AUTHOR_DATE": quando, "GIT_COMMITTER_DATE": quando})
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    commit(prima, "2026-11-12T10:00:00")
    commit(dopo, "2026-12-20T10:00:00")
    return tmp_path


@pytest.mark.parametrize("prima, dopo, ferma", [(67, 65, True), (67, 67, True), (10, 12, True), (67, 40, False), (5, 0, False)])
def test_misure_ferme(tmp_path, prima, dopo, ferma):
    out = obiettivo.misure_ferme(progetto(tmp_path, prima, dopo), OGGI)
    assert out == ([("except Exception", prima, dopo)] if ferma else [])


def test_misure_ferme_senza_storia_o_senza_git(tmp_path):
    assert obiettivo.misure_ferme(tmp_path / "manca", OGGI) == []
    assert obiettivo.misure_ferme(progetto(tmp_path, 3, 3), date(2026, 11, 20)) == []
