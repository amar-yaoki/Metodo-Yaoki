"""P.16 (lista METODO): il comando `/myaoki` apre il Piano del Metodo con un solo gesto.

È un comando del progetto (`.claude/commands/myaoki.md`): rigenera il Piano dalla lista, lo mostra e riassume in modo Easy
cosa serve al pilota. Niente stati scritti nel comando: li legge dal Piano.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import lista_radice  # noqa: E402
import originali  # noqa: E402

CMD = ROOT / ".claude" / "commands" / "myaoki.md"
ITALIANO = originali.percorso(ROOT, ".claude/commands/myaoki.md", "it")  # R.5: nella copia pubblica il comando è inglese


def test_command_exists_with_description():
    text = CMD.read_text(encoding="utf-8")
    assert text.startswith("---") and "description:" in text.split("---")[1]


def test_command_regenerates_and_shows_the_plan():
    text = CMD.read_text(encoding="utf-8")
    assert "gen_piano.py --lista" in text
    assert lista_radice.trova(ROOT).name in text
    assert "PIANO-DEI-PIANI.html" in text  # the page of a single project is read from the output of gen_piano.py


def test_command_asks_for_easy_summary_without_writing_states():
    text = ITALIANO.read_text(encoding="utf-8")
    assert "Easy" in text and "Ti serve decidere" in text and "Attendono la tua verifica" in text


# P.16 giro 2 (il pilota 18/10): /myaoki vale per qualsiasi progetto e si installa nel proprio utente con uno script.
import gen_comandi  # noqa: E402


def test_command_is_project_aware_and_portable():
    text = CMD.read_text(encoding="utf-8")
    assert "{{METODO}}" in text  # the Metodo folder is filled in when the copy is installed
    italiano = ITALIANO.read_text(encoding="utf-8")
    assert "PJ-" in italiano and "non ha ancora un Piano" in italiano and "ACCETTAZIONE" in italiano


def test_installed_copy_has_the_metodo_path_and_no_placeholder(tmp_path):
    dest = tmp_path / "commands"
    gen_comandi.write(dest=dest)
    got = (dest / "myaoki.md").read_text(encoding="utf-8")
    assert "{{METODO}}" not in got and gen_comandi.ROOT.as_posix() in got.replace("\\", "/")


def test_status_fresh_after_write_and_old_if_edited(tmp_path):
    dest = tmp_path / "commands"
    assert {s["stato"] for s in gen_comandi.status(dest=dest)} == {"mancante"}
    gen_comandi.write(dest=dest)
    assert {s["stato"] for s in gen_comandi.status(dest=dest)} == {"fresca"}
    (dest / "myaoki.md").write_text("modificato a mano", encoding="utf-8")
    assert {s["stato"] for s in gen_comandi.status(dest=dest)} == {"vecchia"}
