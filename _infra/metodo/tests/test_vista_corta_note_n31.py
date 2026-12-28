"""N.31 (lista METODO): vista corta senza le note dei punti provati (Rotta corta, il pilota 25/10).

Un punto `provato` aspetta solo la verifica del pilota: alla Regia servono criterio, stato e prove, non la storia.
La vista corta lascia la riga con tutte le colonne ma mette al posto della nota un rimando alla lista; le note degli
altri stati restano intere. La lista non cambia.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))

import vista_corta as vc  # noqa: E402

LISTA = """## Fase A

| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |
|---|---|---|---|---|---|---|---|
| A.1 | Uno | criterio uno | processo | provato | 25/10 | criterio · test:t.py | storia lunga del punto uno |
| A.2 | Due | criterio due | processo | da fare | 25/10 | criterio | nota da leggere |
| A.3 | Tre | criterio tre | processo | verificato | 25/10 | criterio · pilota:25/10 | chiuso |
"""


def test_provato_keeps_proofs_without_note():
    out = vc.vista(LISTA)
    row = next(line for line in out.splitlines() if line.startswith("| A.1 "))
    assert "criterio uno" in row and "criterio · test:t.py" in row and "provato" in row
    assert "storia lunga" not in out
    assert row.rstrip().endswith(f"| {vc.NOTE_HIDDEN} |")


def test_other_states_keep_their_note():
    out = vc.vista(LISTA)
    assert "nota da leggere" in out
    assert "| A.3 " not in out


def test_table_without_note_column_unchanged():
    md = "| ID | Titolo | Stato |\n|---|---|---|\n| B.1 | Uno | provato |\n"
    assert "| B.1 | Uno | provato |" in vc.vista(md)
