"""R.5 (lista METODO), dopo la terza lettura: `controlla_inglese.py` vede anche i messaggi degli script che prima perdeva.

(a) una sola parola che nella copia sta soltanto nei testi italiani («Totale:»), gli elenchi in cima a uno script (fasi, casi), il
    testo di riserva di `.get`, le righe di avanzamento; non le righe della lista, i percorsi e i nomi di file;
(b) la virgola dei decimali in un documento inglese;
(c) le prove del pilota SEO, AGENTS e LETTO passano e parlano la lingua della radice, anche nella copia pubblica;
(d) le righe di avanzamento della pagella e dei commit del Kernel seguono la lingua.
"""
import io
import json
import re
import shutil
import sys
from pathlib import Path

import pytest
from test_copie_da_sole_r5 import HERE, run
from test_residui_inglese_r5 import radice

ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import avanzamento  # noqa: E402
import controlla_inglese  # noqa: E402
import myaoki  # noqa: E402
import originali  # noqa: E402
import pannello  # noqa: E402
import testi  # noqa: E402


def copia(tmp_path: Path, codice: str) -> Path:
    """A small public copy: one Italian document, one English, one script."""
    for rel, testo in (("_docs/a.it.md", "Il totale delle pagine dei progetti, fasi e robot presente.\n"),
                       ("_docs/a.md", "The count of the pages.\n"), ("_infra/x.py", codice)):
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(testo, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize("codice", [
    'print(f"Totale: {n}")',
    'print(f"{x}: {n} progetti")',
    'CASI = [("a.html", "pagine robot", [])]',
    'r = d.get(k, ["totale presente"])',
    'avanzamento(f"progetti {n}")',
    'check(x, y, "totale presente")',
])
def test_vede_il_messaggio_con_una_parola_italiana(tmp_path, codice):
    assert list(controlla_inglese.script_italiani(copia(tmp_path, codice + "\n"))) == ["_infra/x.py"]


@pytest.mark.parametrize("codice", [
    'print(f"Count: {n}")',
    'x = d["totale"]',
    'def f():\n    return "| A.1 | totale presente | processo |"',
    'def f():\n    return f"totale-{x}.json"',
    'OUT = [ROOT / "docs" / "progetti pagine"]',
    'ap.add_argument("totale")',
])
def test_non_vede_codice_righe_della_lista_e_percorsi(tmp_path, codice):
    assert controlla_inglese.script_italiani(copia(tmp_path, codice + "\n")) == {}


def test_vede_la_virgola_dei_decimali(tmp_path):
    root = copia(tmp_path, "")
    (root / "_docs" / "a.md").write_text("Within **2,5 s**.\nWithin 2.5 s, 1,000 files and `1,5`.\n", encoding="utf-8")
    assert controlla_inglese.italiani(root) == {"_docs/a.md": ["Within **2,5 s**."]}


def test_i_documenti_inglesi_del_metodo_usano_il_punto_dei_decimali():
    trovate = [(p.name, r) for p in (ROOT / "_docs").glob("metodo/**/*.en.md") for r in p.read_text(encoding="utf-8").splitlines()
               if controlla_inglese.VIRGOLA.search(re.sub(r"`[^`]*`", "", r))]
    assert trovate == []


ITALIANO = re.compile(r"\b(pagina|errori|regola|trovati|casi|previsto|presente|mancante|fresca|vecchia|nessun|senza|risposta|robot delle)\b")


@pytest.mark.parametrize("public", [False, True])
@pytest.mark.parametrize("script", ["prova_seo.py", "prova_agents.py", "prova_letto.py"])
def test_le_prove_del_pilota_passano_e_parlano_la_lingua_della_radice(tmp_path, monkeypatch, script, public):
    for nome in ("USERPROFILE", "HOME"):  # `prova_letto.py` legge anche i registri veri delle sessioni: qui non ce ne sono
        monkeypatch.setenv(nome, str(tmp_path))
    root = radice(tmp_path, public)
    (root / "_infra" / "metodo" / "tests").mkdir()
    (root / "AGENTS.md").write_text("# Nucleo\n", encoding="utf-8")
    shutil.copy(HERE / "tests" / "test_seo_a1.py", root / "_infra" / "metodo" / "tests")
    r = run(root / "_infra" / "metodo" / script, cwd=root)
    assert r.returncode == 0, r.stdout + r.stderr
    assert bool(ITALIANO.search(r.stdout)) is not public, r.stdout


@pytest.mark.parametrize("lingua", ["it", "en"])
def test_le_fasi_della_pagella_seguono_la_lingua(monkeypatch, lingua):
    """Il terminale legge la fase nella lingua del Metodo; chi non è il terminale (il pannello) riceve il nome fisso."""
    monkeypatch.setattr(originali, "lingua_scelta", lambda root: lingua)
    out = io.StringIO()
    myaoki._step(avanzamento.Avanzamento("x", stream=out).fase, 1)
    assert testi.t(myaoki.PAGELLA_KEYS[1], lingua) in out.getvalue()
    fasi = []
    myaoki._step(fasi.append, 1)
    assert fasi == [myaoki.PAGELLA_STEPS[1]]


def test_le_fasi_stanno_solo_nel_dizionario():
    assert myaoki.PAGELLA_STEPS == tuple(testi.t(k) for k in myaoki.PAGELLA_KEYS)
    assert pannello.PAGELLA_STEPS_EN == tuple(testi.t(k, "en") for k in myaoki.PAGELLA_KEYS)


@pytest.mark.parametrize("chiave", ["script.controlla_kernel.commit_progress", "script.myaoki.hooks_progress", "script.myaoki.pagella_label",
                                    "script.gen_piano.label", "script.gen_piani.done", "script.stati_vecchi.total", "script.suite.copies_name",
                                    "script.ci_tree_verde.help_output"])
def test_i_messaggi_nuovi_hanno_le_due_lingue(chiave):
    voce = json.loads(testi.FILE.read_text(encoding="utf-8"))[chiave]
    assert voce["it"] and voce["en"] and voce["it"] != voce["en"]


def test_il_titolo_del_piano_segue_la_lingua():
    pagina = (ROOT / "_infra" / "piano" / "piano.template.html").read_text(encoding="utf-8")
    assert "<title>__TITLE__</title>" in pagina
