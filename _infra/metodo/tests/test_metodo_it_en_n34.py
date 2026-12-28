"""N.34 (lista METODO): Metodo pubblicabile in IT/EN. Su un progetto finto con `lingua: en` nessun comando del Metodo
(avvio, impostazioni, allineamento) mostra testo italiano, e chi riceve il Metodo ha nucleo, moduli e skill anche in
inglese, generati e controllati da uno script (`controlla_traduzione.py`: stesse regole, stessi numeri).

Contratto per chi lavora al punto (scritto dalla Regia 19, 25/11, prima del codice):
  · la versione inglese sta accanto all'originale: `AGENTS.en.md`, `_docs/metodo/<modulo>/SKILL.en.md`;
  · `sh _infra/metodo/lancia.sh _infra/metodo/controlla_traduzione.py` controlla tutte le coppie del repository (uscita 0 se ok, 1 se no);
    `--coppia <it> <en>` controlla una coppia sola;
  · una coppia non corrisponde se cambiano i titoli (`#`), le sigle dei punti (es. G.25), i numeri delle regole o i
    pezzi di codice tra apici inversi, o se il file inglese è ancora in italiano;
  · un progetto con `lingua: en` riceve con `--allinea` il nucleo e le skill in inglese;
  · l'esportazione (D.6) porta anche le versioni inglesi.
L'italiano resta l'originale. Il giudizio «è italiano» qui sotto è del test, non dello script che si controlla."""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
CONTROLLO = HERE / "controlla_traduzione.py"
MYAOKI = HERE / "myaoki.py"
sys.path.insert(0, str(HERE))
import originali  # noqa: E402  R.5: nel banco l'italiano ha il nome principale, nella copia pubblica l'inglese
IT = re.compile(r"\b(della|delle|degli|che|non|per|una|il|gli|sono|questo|nella|manca|regola|progetto)\b", re.I)
EN = re.compile(r"\b(the|and|of|is|are|this|with|for|missing|rule|project)\b", re.I)


def italiano(testo: str) -> bool:
    """True when a text reads as Italian: Italian function words outnumber the English ones."""
    return len(IT.findall(testo)) > len(EN.findall(testo))


PEZZO = re.compile(r" — |: |; ")  # a printed line is judged piece by piece: an Italian reason after an English frame counts
TECNICO = re.compile(r"\S*[-/._]\S*")  # file names, paths and module names are not translated


def pezzi_italiani(riga: str) -> list[str]:
    """The pieces of a printed line (split on « — », «: », «; ») that read as Italian, technical names left out."""
    return [p for p in PEZZO.split(riga) if italiano(TECNICO.sub(" ", p))]


def documenti(root: Path) -> list[str]:
    """I nomi principali del nucleo e dei moduli."""
    return ["AGENTS.md", *sorted(p.relative_to(root).as_posix() for p in (root / "_docs" / "metodo").glob("*/SKILL.md"))]


def corri(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, encoding="utf-8",
                          errors="replace", cwd=cwd)


def progetto_inglese(tmp_path: Path) -> Path:
    prog = tmp_path / "progetto"
    prog.mkdir()
    subprocess.run(["git", "init", "-q", str(prog)], check=True)
    (prog / ".metodo").mkdir()
    (prog / ".metodo" / "impostazioni.json").write_text(json.dumps({"pilota": "Ann", "lingua": "en"}), encoding="utf-8")
    return prog


def test_nucleo_e_moduli_hanno_la_versione_inglese():
    mancano = [rel for rel in documenti(ROOT) if not originali.percorso(ROOT, rel, "en").is_file()
               or not originali.percorso(ROOT, rel, "it").is_file()]
    assert not mancano, f"senza versione inglese: {mancano}"


def test_le_versioni_inglesi_sono_in_inglese():
    inglesi = [originali.percorso(ROOT, rel, "en") for rel in documenti(ROOT)]
    ancora_it = [p.relative_to(ROOT).as_posix() for p in inglesi if p.is_file() and italiano(p.read_text(encoding="utf-8"))]
    assert not ancora_it, ancora_it


def test_il_controllo_della_traduzione_e_verde_sul_repository():
    assert CONTROLLO.is_file(), "manca _infra/metodo/controlla_traduzione.py"
    r = corri(str(CONTROLLO), cwd=ROOT)
    assert r.returncode == 0, r.stdout + r.stderr


def test_il_controllo_blocca_una_coppia_che_non_corrisponde(tmp_path):
    assert CONTROLLO.is_file(), "manca _infra/metodo/controlla_traduzione.py"
    it = tmp_path / "SKILL.md"
    it.write_text("# Prova\n\n## Regola 1 — Sessioni\n- La Regia avvia la sessione in un worktree (G.25): "
                  "`git worktree add`.\n\n## Regola 2 — Prove\n- Ogni prova ha chi e quando (P.10).\n", encoding="utf-8")
    buona = ("# Test\n\n## Rule 1 — Sessions\n- The Direction starts the session in a worktree (G.25): "
             "`git worktree add`.\n\n## Rule 2 — Evidence\n- Every proof has who and when (P.10).\n")
    casi = {
        "senza sigla": buona.replace(" (P.10)", ""),
        "senza regola": buona.split("\n## Rule 2")[0] + "\n",
        "codice diverso": buona.replace("`git worktree add`", "`git worktree new`"),
        "ancora italiano": it.read_text(encoding="utf-8"),
    }
    en = tmp_path / "SKILL.en.md"
    en.write_text(buona, encoding="utf-8")
    r = corri(str(CONTROLLO), "--coppia", str(it), str(en))
    assert r.returncode == 0, "la coppia giusta deve passare: " + r.stdout + r.stderr
    for nome, testo in casi.items():
        en.write_text(testo, encoding="utf-8")
        r = corri(str(CONTROLLO), "--coppia", str(it), str(en))
        assert r.returncode == 1, f"{nome}: doveva bloccare. {r.stdout}{r.stderr}"


def test_i_comandi_parlano_inglese_con_lingua_en(tmp_path):
    prog = progetto_inglese(tmp_path)
    for args in ([], ["--allinea"], ["--allinea", "--conferma"]):
        r = corri(str(MYAOKI), str(prog), *args)
        assert r.returncode == 0, r.stdout + r.stderr
        righe_it = [p for riga in r.stdout.splitlines() for p in pezzi_italiani(riga)]
        assert not righe_it, f"myaoki {' '.join(args)}: {len(righe_it)} pezzi in italiano, es. {righe_it[:3]}"


def test_un_progetto_inglese_riceve_nucleo_e_skill_in_inglese(tmp_path):
    prog = progetto_inglese(tmp_path)
    r = corri(str(MYAOKI), str(prog), "--allinea", "--conferma")
    assert r.returncode == 0, r.stdout + r.stderr
    copie = [prog / "AGENTS.md", *sorted((prog / ".claude" / "skills").glob("*/SKILL.md"))]
    assert len(copie) > 1, "l'allineamento non ha scritto nucleo e skill"
    ancora_it = [p.relative_to(prog).as_posix() for p in copie if italiano(p.read_text(encoding="utf-8"))]
    assert not ancora_it, ancora_it


def test_l_esportazione_porta_le_versioni_inglesi(tmp_path):
    dest = tmp_path / "Metodo-Yaoki"
    r = corri(str(HERE / "esporta_metodo.py"), "--dest", str(dest))
    assert r.returncode == 0, r.stdout + r.stderr
    nomi = documenti(dest)
    assert len(nomi) > 1 and all(originali.percorso(dest, rel, lingua).is_file() for rel in nomi for lingua in ("it", "en"))
