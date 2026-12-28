"""N.60 (lista METODO): i test della suite parallela danno lo stesso esito anche mentre altre sessioni scrivono.

Criterio: `test_suite_parallela_m15[test_manuale_d1]` e
`test_avanzamento_n28::test_gen_piano_parla_su_stderr_e_lascia_stdout_e_file` non cambiano esito se un'altra
sessione scrive nella cartella condivisa mentre girano.

Prova: simuliamo l'altra sessione. (a) Un file di `PJ-*` cambia, e uno nuovo compare, fra «prima» e «dopo» delle
impronte: il confronto del M.15 non deve vederli, ma deve vedere un file del Metodo cambiato. (b) Un file
`SESSIONE-*.md` nuovo compare nella cartella dei riassunti fra le due chiamate di gen_piano: il test N.28 deve restare verde.
"""
import subprocess
import sys
from pathlib import Path

import pytest

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS))
sys.path.insert(0, str(TESTS.parents[1] / "piano"))
import test_avanzamento_n28 as n28  # noqa: E402
import test_suite_parallela_m15 as m15  # noqa: E402
import gen_piano  # noqa: E402


def git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)


@pytest.fixture
def repo_finto(tmp_path, monkeypatch):
    """Un repository git finto con un file del Metodo, uno di PJ-*, uno di REF-* e uno di _backup-claude-memory."""
    git(tmp_path, "init", "-q")
    for nome in ("_infra/x.py", "PJ-a.app/docs/lista.md", "REF-b/nota.md", "_backup-claude-memory/m.md"):
        f = tmp_path / nome
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("uno", encoding="utf-8")
    git(tmp_path, "add", "-A")
    monkeypatch.setattr(m15, "ROOT", tmp_path)
    return tmp_path


def test_a_impronte_ignorano_cio_che_altre_sessioni_scrivono(repo_finto):
    prima, nuovi_prima = m15.impronte(), m15.non_tracciati()
    for nome in ("PJ-a.app/docs/lista.md", "REF-b/nota.md", "_backup-claude-memory/m.md"):
        (repo_finto / nome).write_text("due", encoding="utf-8")
    (repo_finto / "PJ-a.app" / "nuovo.md").write_text("nuovo", encoding="utf-8")
    assert m15.impronte() == prima
    assert m15.non_tracciati() == nuovi_prima


def test_a_impronte_vedono_ancora_un_file_del_metodo_cambiato(repo_finto):
    prima, nuovi_prima = m15.impronte(), m15.non_tracciati()
    (repo_finto / "_infra" / "x.py").write_text("due", encoding="utf-8")
    (repo_finto / "_infra" / "nuovo.py").write_text("nuovo", encoding="utf-8")
    assert m15.impronte() != prima
    assert m15.non_tracciati() - nuovi_prima == {"_infra/nuovo.py"}


def test_b_gen_piano_non_dipende_dai_file_sessione_degli_altri(capsys, monkeypatch, tmp_path):
    cartella = tmp_path / "sessioni_vere"
    cartella.mkdir()
    monkeypatch.setattr(gen_piano, "SESSIONI", cartella)
    originale = gen_piano.add_session_savings

    def con_altra_sessione(data, folder=None):
        originale(data, folder)
        (cartella / "SESSIONE-2026-12-02-altra.md").write_text("senza misura\n", encoding="utf-8")

    monkeypatch.setattr(gen_piano, "add_session_savings", con_altra_sessione)
    commit = iter(("aaaaaaa", "bbbbbbb"))  # the other session also commits between the two calls (suite of 28/12)
    monkeypatch.setattr(gen_piano, "git_head", lambda path: next(commit))
    lavoro = tmp_path / "lavoro"
    lavoro.mkdir()
    n28.test_gen_piano_parla_su_stderr_e_lascia_stdout_e_file(capsys, monkeypatch, lavoro)
