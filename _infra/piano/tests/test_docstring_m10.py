"""M.10 (lista METODO): la docstring di gen_piano.py dice la regola del Piano «una volta per gruppo di cambi», non «a ogni riga».

Avviso di una Regia di progetto (20/10): la docstring diceva ancora di ripubblicare il Piano dopo ogni generazione.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gen_piano  # noqa: E402


def test_docstring_states_the_m10_rule():
    doc = gen_piano.__doc__
    assert "una volta per gruppo di cambi" in doc and "M.10" in doc
