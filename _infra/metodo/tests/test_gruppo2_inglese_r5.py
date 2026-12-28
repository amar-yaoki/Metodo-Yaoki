"""R.5, gruppo 2: gli ultimi script che scrivevano in italiano fisso senza che `controlla_inglese.py` li vedesse:
motivi di `rapporto_ci`, avvisi e righe di `regole_progetti`, «Registro dei servizi» di `servizi`, appendice LaTeX di `gen_piano`.

Cambia ciò che si legge; non cambiano `prova`, codici di uscita, nomi degli stati. In italiano le parole restano quelle di prima.
"""
import sys
from datetime import date
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "piano"))
import controlla_inglese  # noqa: E402
import gen_piano  # noqa: E402
import originali  # noqa: E402
import rapporto_ci  # noqa: E402
import regole_progetti  # noqa: E402
import servizi  # noqa: E402

SHA = "a" * 40
RUN = {"id": 7, "head_sha": SHA, "name": rapporto_ci.WORKFLOW, "status": "completed", "conclusion": "success"}
PASSO = {"name": rapporto_ci.SUITE_STEP, "conclusion": "success"}
VERDE = {"name": "j", "conclusion": "success", "steps": [PASSO]}
# case -> (runs, jobs, proof, the Italian reason as it always was)
CASI = {
    "elenco": (None, [], False, "elenco dei run illeggibile (nel dubbio, niente prova)"),
    "nessun run": ([], [], False, f"nessun run «{rapporto_ci.WORKFLOW}» su questo sha o con questo tree"),
    "nessun job": ([RUN], [], False, "run 7: nessun job letto per il run"),
    "job rosso": ([RUN], [{**VERDE, "conclusion": "failure"}], False, "run 7: job non verdi: j"),
    "passo saltato": ([RUN], [{**VERDE, "steps": []}], False,
                      f"run 7: il passo «{rapporto_ci.SUITE_STEP}» non è verde (saltato o assente: la suite non ha provato questo commit)"),
    "verde": ([RUN], [VERDE], True, "run verde e tutti i job verdi"),
}


@pytest.fixture(params=["it", "en"])
def lingua(request, monkeypatch):
    """La lingua della radice, data al solo posto che la sceglie."""
    monkeypatch.setattr(originali, "lingua_scelta", lambda root=None: request.param)
    return request.param


def inglese(testo: str) -> bool:
    """Nessuna parola italiana; il nome del passo è un nome di GitHub, non testo."""
    return not controlla_inglese.messaggio_italiano(testo.replace(rapporto_ci.SUITE_STEP, ""))


@pytest.mark.parametrize("caso", CASI)
def test_the_reason_of_the_ci_report(lingua, caso):
    runs, jobs, prova, italiano = CASI[caso]
    out = rapporto_ci.decide(SHA, None, runs, lambda _: jobs)
    assert out["prova"] is prova
    assert out["motivo"] == italiano if lingua == "it" else (out["motivo"] != italiano and inglese(out["motivo"])), out["motivo"]


def test_the_report_without_sha_and_tree(lingua):
    motivo = rapporto_ci.decide(None, None, [], lambda _: [])["motivo"]
    assert (motivo == "manca lo sha e il tree") is (lingua == "it") and (lingua == "it" or inglese(motivo)), motivo


@pytest.fixture()
def tutte_approvate(monkeypatch):
    """Every rule approved, as in the list of the workbench (the public copy has another list)."""
    monkeypatch.setattr(regole_progetti, "stati_regole", lambda root=None: {r.get("punto", r["id"]): "verificato" for r in regole_progetti.REGOLE})


def test_the_warnings_of_the_rules(lingua, tutte_approvate, tmp_path):
    righe = regole_progetti.avvisi(tmp_path / "PJ-finto" / "app")
    assert len(righe) >= 10
    if lingua == "it":
        assert "Regola del Metodo non applicata: K.1 — Kernel per ogni progetto (manca KERNEL.md nella radice del repository)" in righe, righe[0]
    else:
        assert not [r for r in righe if not inglese(r) or r.startswith("Regola")], righe


def test_the_command_of_the_rules(lingua, tutte_approvate, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(regole_progetti.gen_agents, "repositories", lambda root: [tmp_path / "PJ-finto" / "app"])
    assert regole_progetti.main([]) == 1
    righe = [r for r in capsys.readouterr().out.splitlines() if r.startswith("  ")]
    assert len(righe) == len(regole_progetti.REGOLE)
    if lingua == "it":
        assert any(r.startswith("  ✗ N.2 — AGENTS.md generato: ") for r in righe), righe
    else:
        assert not [r for r in righe if not inglese(r)], righe


def test_every_rule_has_its_title_in_the_dictionary():
    """The Italian title of the registry is the one of the dictionary: two sources that cannot drift apart."""
    for r in regole_progetti.REGOLE:
        assert regole_progetti.titolo(r, "it") == r["titolo"], r["id"]
        assert regole_progetti.titolo(r, "en") != r["titolo"], r["id"]


COLONNE = "| " + " | ".join(servizi.COLUMNS) + " |\n|" + "---|" * len(servizi.COLUMNS) + "\n"


def registro(progetto: str = "", soglia: str = "") -> dict:
    """A registry with one service at 90%, without the alert line unless `soglia`."""
    return servizi.parse(soglia + "\n" + COLONNE + f"| Sentry | {progetto} | Free | | 1 € | | 90% | mensile | | | | |\n")


def test_the_registry_box(lingua):
    voci = servizi.entries(registro(), date(2026, 12, 24))
    assert voci[0]["servizio"] == {"it": "Registro dei servizi", "en": "Services registry"}[lingua]
    righe = servizi.warnings(registro(), date(2026, 12, 24))
    assert len(righe) == 2
    assert righe[0].startswith({"it": "COSTI registro dei servizi: ", "en": "COSTS services registry: "}[lingua]), righe
    assert righe[1].startswith({"it": "COSTI", "en": "COSTS"}[lingua] + " Sentry (—): "), "un servizio senza progetto non è il registro"


def test_the_threshold_without_a_value(lingua):
    motivi = servizi.check(registro(soglia="> Avviso vicino alla soglia: 80%"), date(2026, 12, 24))[0]["motivi"]
    assert {"it": "vicino alla soglia (90% di soglia)", "en": "near the threshold (90% of the threshold)"}[lingua] in motivi


def test_the_kinds_of_warning_are_counted_in_both_languages(lingua):
    kinds = servizi.by_project(registro("A", "> Avviso vicino alla soglia: 80%"), date(2026, 12, 24))["A"]["motivi"]
    assert not [k for k in kinds if set(k) & set("(:«")] and {"it": "vicino alla soglia", "en": "near the threshold"}[lingua] in kinds


DATI = {"meta": {"fonte": "L_1.md"}, "sections": [
    {"title": "T", "scorecard": [{"area": "UX", "oggi": "7", "obiettivo": "8", "punti che portano a 8": "A.1"}], "items": []},
    {"title": "F", "scorecard": [], "items": [
        {"id": "A.1", "criterio": "c", "stato": "verificato", "data": "11/10", "affidabilita": None},
        {"id": "A.2", "criterio": "c", "stato": "da_fare", "data": "", "affidabilita": {"punteggio": 50}}]}]}
PAROLE = {"it": (r"\section*{Stato dei lavori}", r"Fonte: \texttt{L\_1.md}. Vista completa e aggiornata: il Piano del progetto.",
                 r"\textbf{Oggi} & \textbf{Obiettivo} & \textbf{Punti}", r"\subsection*{F} 1/2 verificati.",
                 r"\textbf{Criterio} & \textbf{Stato} & \textbf{Affid.}"),
          "en": (r"\section*{State of the work}", r"Source: \texttt{L\_1.md}. Complete and up-to-date view: the Plan of the project.",
                 r"\textbf{Today} & \textbf{Goal} & \textbf{Points}", r"\subsection*{F} 1/2 verified.",
                 r"\textbf{Criterion} & \textbf{State} & \textbf{Reliab.}")}


def test_the_latex_appendix(lingua):
    testo = gen_piano.latex_appendix(DATI)
    for frase in PAROLE[lingua]:
        assert frase in testo, frase
    for frase in PAROLE["en" if lingua == "it" else "it"]:
        assert frase not in testo, frase
    fatto, da_fare = ("Verificato", "Da fare") if lingua == "it" else ("Verified", "To do")
    assert f"& {fatto} 11/10 &" in testo and f"& {da_fare} &" in testo, "i nomi degli stati seguono la lingua (R.5, quarta lettura)"


def test_the_latex_appendix_without_the_dictionary(monkeypatch):
    """The copy of `gen_piano.py` in a project may be alone: the appendix is still valid LaTeX, with the keys."""
    def assente():
        raise ImportError("testi")
    monkeypatch.setattr(gen_piano, "testi_modulo", assente)
    testo = gen_piano.latex_appendix(DATI)
    assert testo.count(r"\begin{longtable}") == testo.count(r"\end{longtable}") == 2
    assert r"script.gen\_piano.tex\_title" in testo and "script.gen_piano" not in testo.split("\n", 1)[1], "nel testo (non nel commento) il `_` va protetto"
