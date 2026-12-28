"""N.52 (lista METODO): pagella e aiuto dei comandi in inglese. Su un progetto con `lingua: en` la pagella di
`myaoki.py` mostra titoli e motivi delle regole in inglese (dal dizionario unico, non dal registro italiano), e
`myaoki.py` senza cartella stampa l'aiuto in inglese; con `lingua: it` l'uscita resta identica.

Contratto per chi lavora al punto (scritto dalla Regia 19, 27/11, prima del codice):
  · il giudizio «è italiano» è quello di N.34 (`test_metodo_it_en_n34.pezzi_italiani`: la riga a pezzi, nomi tecnici tolti);
  · titoli e motivi delle regole della pagella in inglese stanno nel dizionario unico (`_infra/metodo/stile/testi.json`,
    prefisso `cli.`); `registro_regole.json` resta la fonte italiana e non si traduce dentro;
  · `myaoki.py` senza argomenti stampa l'aiuto inglese (docstring o testo del dizionario), codice di uscita come oggi;
  · con `lingua: it` le righe della pagella restano quelle di oggi (lo controllano già i test N.19 e N.23).
"""
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "tests"))
from test_metodo_it_en_n34 import italiano, pezzi_italiani  # noqa: E402

MYAOKI = HERE / "myaoki.py"


def corri(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(MYAOKI), *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace")


def progetto(tmp_path: Path, lingua: str) -> Path:
    prog = tmp_path / "progetto"
    prog.mkdir()
    subprocess.run(["git", "init", "-q", str(prog)], check=True)
    (prog / ".metodo").mkdir()
    (prog / ".metodo" / "impostazioni.json").write_text(json.dumps({"pilota": "Ann", "lingua": lingua}), encoding="utf-8")
    return prog


def test_la_pagella_in_inglese_non_ha_pezzi_italiani(tmp_path):
    r = corri(str(progetto(tmp_path, "en")), "--applica")
    assert r.stdout.strip(), r.stderr  # the exit code says whether the rules pass, not the language
    pezzi = [p for riga in r.stdout.splitlines() for p in pezzi_italiani(riga)]
    assert not pezzi, f"{len(pezzi)} pezzi in italiano nella pagella, es. {pezzi[:3]}"


def test_l_aiuto_senza_cartella_e_inglese():
    r = corri()
    assert r.stdout.strip(), r.stderr
    assert not italiano(r.stdout), r.stdout[:400]


def test_la_pagella_in_italiano_resta_italiana(tmp_path):
    r = corri(str(progetto(tmp_path, "it")), "--applica")
    assert r.stdout.strip(), r.stderr  # the exit code says whether the rules pass, not the language
    titoli = [riga for riga in r.stdout.splitlines() if riga.startswith("N.19 — ")]
    assert titoli and titoli[0].startswith("N.19 — Pagella di"), titoli
