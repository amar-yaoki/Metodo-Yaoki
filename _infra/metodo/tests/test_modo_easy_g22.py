"""G.22 (lista METODO): il modo Easy è predefinito nei messaggi al pilota (regola nel modulo regia).

Per ogni punto: «ID — titolo», spiegazione di una riga, metafora semplice, la decisione da prendere (una sola domanda);
il modo dettagliato solo a richiesta.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

MODULE = originali.percorso(Path(__file__).resolve().parents[3], "_docs/metodo/regia/SKILL.md", "it")


def test_easy_mode_is_default_and_lists_the_four_parts():
    found = " ".join(l for l in MODULE.read_text(encoding="utf-8").splitlines() if "(G.22)" in l)
    for word in ("Easy", "predefinito", "titolo", "metafora", "decisione", "dettagliato", "richiesta"):
        assert word in found, word


def test_metaphor_is_written_directly_without_a_label():
    found = " ".join(l for l in MODULE.read_text(encoding="utf-8").splitlines() if "(G.22)" in l)
    assert "senza etichetta" in found
