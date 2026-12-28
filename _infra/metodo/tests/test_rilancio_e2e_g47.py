"""G.47 (lista METODO): rilancio dei soli e2e rossi.

Criterio (approvato dal pilota il 07/12): un giro locale rosso solo per test e2e si chiude rilanciando 10 volte i soli
test falliti sullo stesso commit, nella stessa copia e con lo stesso database di prova: 10/10 verdi = giro verde con il
test segnato instabile nel rapporto e una riga di diagnosi aperta nella lista del progetto; un solo rosso = giro rosso;
lo sbarramento del deploy (`tipo_giro.py --verifica-rapporto`) accetta solo rapporti così e il rilancio non conta come
giro nuovo nel tetto di 2.

Righe del rapporto di un rilancio: `rilancio_commit`, `rilancio_giri`, `rilancio_verdi`, `instabili` (test separati da
«;»), `diagnosi` (sigla della riga aperta nella lista).
"""
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import tipo_giro as tg  # noqa: E402
from test_tipo_giro_g28 import make, report  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

A = "a" * 40
B = "b" * 40
BASE = dict(tipo="completo", esito="ROSSO", commit=A, rilancio_commit=A, rilancio_giri=10, rilancio_verdi=10,
            instabili="tests/e2e/login.spec.ts", diagnosi="Y.99")


def verifica(tmp_path, commit=A, **cambi):
    rows = {**BASE, **cambi}
    rows = {k: v for k, v in rows.items() if v is not None}
    return tg.check_report(report(tmp_path, **rows), commit)


def test_rilancio_10_su_10_vale_come_giro_verde(tmp_path):
    code, why = verifica(tmp_path)
    assert code == 0, why
    assert "rilancio" in why


@pytest.mark.parametrize("cambi", [dict(rilancio_giri=9, rilancio_verdi=9),   # meno di 10 rilanci
                                   dict(rilancio_verdi=9),                    # un solo rosso
                                   dict(rilancio_giri=11, rilancio_verdi=11),  # non i 10 del criterio
                                   dict(instabili=None),                      # test non segnato instabile
                                   dict(diagnosi=None),                       # nessuna riga di diagnosi
                                   dict(rilancio_commit=B),                   # rilancio su un altro commit
                                   dict(tipo="leggero")])
def test_rilancio_incompleto_o_rosso_e_rifiutato(tmp_path, cambi):
    code, why = verifica(tmp_path, **cambi)
    assert code == 3, why


def test_rilancio_su_commit_diverso_dal_deploy_e_rifiutato(tmp_path):
    code, why = verifica(tmp_path, commit=B)
    assert code == 3, why


def test_giro_rosso_senza_rilancio_resta_rifiutato(tmp_path):
    code, why = verifica(tmp_path, rilancio_commit=None, rilancio_giri=None, rilancio_verdi=None,
                         instabili=None, diagnosi=None)
    assert code == 3
    assert why == "esito «ROSSO»: serve VERDE"


def test_rilancio_valido_non_conta_nel_tetto_dei_2_giri_rossi(tmp_path):
    ok = report(tmp_path, **BASE)
    assert tg.counts_as_red_round(ok) is False


def test_giro_rosso_senza_rilancio_conta_nel_tetto(tmp_path):
    rosso = report(tmp_path, tipo="completo", esito="ROSSO", commit=A)
    assert tg.counts_as_red_round(rosso) is True
    incompleto = report(tmp_path, **{**BASE, "rilancio_verdi": 9})
    assert tg.counts_as_red_round(incompleto) is True


def test_giro_verde_non_conta_come_rosso(tmp_path):
    assert tg.counts_as_red_round(report(tmp_path, tipo="completo", esito="VERDE", commit=A)) is False


SKILL = "_docs/metodo/operazioni/SKILL.md"
LINGUE = {"it": (originali.percorso(ROOT, SKILL, "it"), "Regola", ["rilanci", "10", "instabil", "diagnosi", "stesso commit", "tetto"]),
          "en": (originali.percorso(ROOT, SKILL, "en"), "Rule", ["rerun", "10", "flaky", "diagnosis", "same commit", "cap"])}


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_la_skill_operazioni_descrive_il_rilancio(lingua):
    file, parola, parole = LINGUE[lingua]
    testo = file.read_text(encoding="utf-8")
    m = re.search(rf"^## {parola} \d+ — .*G\.47.*$|^## {parola} \d+ — (?:Rilancio|Rerun).*$", testo, re.M)
    assert m, f"{file.name}: manca la sezione sul rilancio"
    corpo = testo[m.end():].split("\n## ")[0].lower()
    assert "g.47" in corpo
    mancano = [p for p in parole if p not in corpo]
    assert not mancano, f"{lingua}: mancano {mancano}"
