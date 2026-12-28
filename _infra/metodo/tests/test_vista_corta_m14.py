"""M.14 (lista METODO): la vista corta taglia le note lunghe delle righe aperte, con il rimando alla lista.

Approvato dal pilota 27/10 («Approvo tutte le proposte della sezione 2»); Rotta 28/10: «passiamo a fare subito M.14».
Misura di partenza: vista corta 29.959 caratteri, profilo Regia 67.864; riga più lunga N.19, 5.709 caratteri.
Criterio, stato e prove restano interi; la nota si taglia a un limite fisso (`NOTE_MAX`) e dice dove leggerla intera.
"""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import vista_corta as vc  # noqa: E402

HEAD = "| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|---|\n"
LONG = "Parola " * 400


def _row(vista: str, point: str) -> list[str]:
    line = next(l for l in vista.split("\n") if l.startswith(f"| {point} |"))
    return vc._cells(line)


def test_long_note_of_an_open_row_is_cut_with_the_pointer():
    md = HEAD + f"| T.1 | titolo | criterio intero | processo | da fare | 28/10 | criterio · test:x.py | {LONG.strip()} |\n"
    cells = _row(vc.vista(md), "T.1")
    assert cells[2] == "criterio intero" and cells[4] == "da fare" and cells[6] == "criterio · test:x.py"
    assert cells[7].endswith(vc.NOTE_CUT) and cells[7].startswith("Parola Parola")
    assert len(cells[7]) <= vc.NOTE_MAX + len(vc.NOTE_CUT)


def test_short_note_stays_whole():
    md = HEAD + "| T.2 | titolo | c | processo | da approvare | 28/10 | | nota breve |\n"
    assert _row(vc.vista(md), "T.2")[7] == "nota breve"


def test_real_list_view_is_shorter_and_shows_the_same_points():
    if not (vc.ROOT / "_docs/ACCETTAZIONE-METODO-R01-11_10_2026.md").exists():
        pytest.skip("solo nel banco di lavoro: _docs/ACCETTAZIONE-METODO-R01-11_10_2026.md")
    md = vc.default_list().read_text(encoding="utf-8")
    view = vc.vista(md)

    def ids(text):
        return [vc._cells(l)[0] for l in text.split("\n") if l.startswith("| ") and vc._cells(l)[0][:1].isupper()
                and "." in vc._cells(l)[0]]
    assert ids(view) == [i for i in ids(md) if i in set(ids(view))]  # same points, same order
    assert any(l.endswith(vc.NOTE_CUT + " |") for l in view.split("\n"))  # the real list has long notes to cut
