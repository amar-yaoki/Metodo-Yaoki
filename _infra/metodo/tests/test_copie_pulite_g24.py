"""G.24 (lista METODO): le copie generate di codice nascono già pulite.

Prima di scrivere `.metodo/controlla_kernel.py` in un progetto, `write_copies()` controlla il
sorgente con lo standard del codice dei progetti (docstring su ogni funzione e classe pubblica);
se non passa, non scrive la copia e dice cosa manca.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(HERE))

import controlla_kernel as ck  # noqa: E402

COPY = Path(".metodo") / "controlla_kernel.py"

BAD = '''def pubblica():
    pass


class Pubblica:
    def metodo(self):
        pass


def _privata():
    pass


class _Privata:
    def _metodo(self):
        pass
'''

CLEAN = '''"""Modulo di prova."""


def pubblica():
    """Fa una cosa."""


class Pubblica:
    """Una classe."""

    def metodo(self):
        """Un metodo."""

    def _privato(self):
        pass
'''


def cp():
    """Importa `copie_pulite` al momento dell'uso: prima del codice il modulo non esiste."""
    import copie_pulite
    return copie_pulite


def test_finds_public_function_class_and_method_without_docstring():
    found = cp().problems("x.py", BAD)
    assert len(found) == 3, found
    assert "x.py:1 — funzione pubblica senza docstring" in found
    assert "x.py:5 — classe Pubblica senza docstring" in found
    assert "x.py:6 — metodo metodo senza docstring" in found


def test_ignores_private_names():
    found = cp().problems("x.py", BAD)
    assert not any("_privata" in p or "_Privata" in p or "_metodo" in p for p in found), found


def test_syntax_error_is_one_problem():
    found = cp().problems("rotto.py", "def rotto(:\n")
    assert len(found) == 1, found
    assert "sintassi" in found[0]


def test_not_python_or_clean_python_has_no_problems():
    assert cp().problems("x.md", BAD) == []
    assert cp().problems("x.py", CLEAN) == []


def test_real_source_of_the_copy_is_clean():
    text = (HERE / "controlla_kernel.py").read_text(encoding="utf-8")
    assert cp().problems("controlla_kernel.py", text) == []


def fake_root(tmp_path: Path) -> Path:
    """Una radice finta con un repository di progetto (con `.git`), come li trova gen_agents."""
    repo = tmp_path / "PJ-x" / "app"
    (repo / ".git").mkdir(parents=True)
    return tmp_path


def test_dirty_source_is_not_written_and_the_reason_says_which_function(tmp_path, capsys):
    root = fake_root(tmp_path)
    written = ck.write_copies(root, source=BAD)
    assert written == []
    assert not (root / "PJ-x" / "app" / COPY).exists()
    assert "pubblica" in capsys.readouterr().out


def test_clean_source_is_written_as_before(tmp_path):
    root = fake_root(tmp_path)
    assert ck.write_copies(root, source=CLEAN) == ["PJ-x/app"]
    copy = root / "PJ-x" / "app" / COPY
    assert copy.read_text(encoding="utf-8") == ck.HEADER + CLEAN


def test_fresh_copies_say_nothing_about_the_standard(tmp_path, capsys, monkeypatch):
    """Copie già fresche: niente da scrivere, quindi nessun messaggio di copia rifiutata."""
    root = fake_root(tmp_path)
    ck.write_copies(root, source=CLEAN)
    capsys.readouterr()
    real_write = ck.write_copies
    monkeypatch.setattr(ck, "copies_status", lambda root=root: [
        {"repo": "PJ-x/app", "stato": "fresca"}])
    monkeypatch.setattr(ck, "write_copies", lambda: real_write(root))
    assert ck.main(["--copie", "--scrivi"]) == 0
    out = capsys.readouterr().out
    assert "non passa lo standard" not in out, out


def test_rejected_source_does_say_why(tmp_path, capsys, monkeypatch):
    """Il rovescio: quando il controllo rifiuta davvero, il messaggio e il motivo escono."""
    root = fake_root(tmp_path)
    real_write = ck.write_copies
    monkeypatch.setattr(ck, "copies_status", lambda root=root: [
        {"repo": "PJ-x/app", "stato": "mancante"}])
    monkeypatch.setattr(ck, "write_copies", lambda: real_write(root, source=BAD))
    assert ck.main(["--copie", "--scrivi"]) == 1
    out = capsys.readouterr().out
    assert "non passa lo standard" in out, out
    assert "pubblica" in out, out
    assert not (root / "PJ-x" / "app" / COPY).exists()
