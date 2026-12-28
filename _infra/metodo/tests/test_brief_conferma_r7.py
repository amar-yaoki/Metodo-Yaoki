"""R.7 (lista METODO): il brief per un'IA esterna dice di chiedere conferma prima di cancellare.

Il modello e l'esempio di `BRIEF.md` hanno, in «Cosa non fare», la riga sulle cancellazioni;
`controlla_brief.py` boccia (codice 3) un brief senza quella riga e promuove l'esempio compilato.
"""
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import originali  # noqa: E402  R.5: nella copia pubblica l'italiano è `.it.md`

ROOT = Path(__file__).resolve().parents[3]
BRIEF = originali.percorso(ROOT, "_docs/metodo/collaborazione-ia/BRIEF.md", "it")
SCRIPT = ROOT / "_infra" / "metodo" / "controlla_brief.py"
RIGA = re.compile(r"^- .*cancell.*conferma.*$", re.M | re.I)


def blocks() -> dict[str, str]:
    text = BRIEF.read_text(encoding="utf-8")
    return dict(re.findall(r"^~~~markdown (\w+)\n(.*?)^~~~$", text, re.S | re.M))


def run(path: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(path)], capture_output=True, text=True, encoding="utf-8")


def test_modello_ed_esempio_hanno_la_riga():
    for nome, testo in blocks().items():
        assert RIGA.search(testo), f"{nome}: manca la riga sulla conferma prima di cancellare"


def test_esempio_senza_la_riga_e_bocciato(tmp_path):
    esempio = blocks()["esempio"]
    senza = RIGA.sub("", esempio)
    assert senza != esempio, "l'esempio non ha la riga da togliere"
    brief = tmp_path / "BRIEF-METODO-Z.1-deepseek-v3.2.md"
    brief.write_text(senza, encoding="utf-8")
    r = run(brief)
    assert r.returncode == 3, r.stdout + r.stderr
    assert "cancell" in r.stdout


def test_esempio_con_la_riga_passa(tmp_path):
    brief = tmp_path / "BRIEF-METODO-Z.1-deepseek-v3.2.md"
    brief.write_text(blocks()["esempio"], encoding="utf-8")
    r = run(brief)
    assert r.returncode == 0, r.stdout + r.stderr


def test_l_esempio_inglese_passa_solo_con_la_riga(tmp_path):
    """In the public copy the brief that people use is the English one."""
    testo = originali.percorso(ROOT, "_docs/metodo/collaborazione-ia/BRIEF.md", "en").read_text(encoding="utf-8")
    blocchi = dict(re.findall(r"^~~~markdown (\w+)\n(.*?)^~~~$", testo, re.S | re.M))
    riga = re.compile(r"^- .*delet.*\bask\b.*$", re.M | re.I)
    assert blocchi and all(riga.search(b) for b in blocchi.values()), sorted(blocchi)
    brief = tmp_path / "BRIEF-METODO-Z.1-deepseek-v3.2.md"
    brief.write_text(blocchi["example"], encoding="utf-8")
    assert run(brief).returncode == 0, run(brief).stdout
    brief.write_text(riga.sub("", blocchi["example"]), encoding="utf-8")
    assert run(brief).returncode == 3, run(brief).stdout
