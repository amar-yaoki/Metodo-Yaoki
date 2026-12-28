"""Skill del Metodo generate nei repository dei progetti (Metodo Yaoki R04, punto N.4).

Claude Code carica le skill di un progetto da `.claude/skills/<nome>/SKILL.md` del repository in cui lavora.
Questo script copia ogni modulo `_docs/metodo/<modulo>/SKILL.md` (la radice del Metodo) in ogni repository di progetto,
con un'intestazione «non modificare» messa SUBITO DOPO il blocco name/description: quel blocco deve restare
la prima cosa del file, altrimenti Claude Code non riconosce la skill. Si copia solo SKILL.md; i percorsi
`_docs/…` nel testo restano e rimandano alla radice del Metodo, come in AGENTS.md.
Giro 2 (il pilota 16/10): le copie vanno anche nella radice (.claude/skills/), perché le sessioni si
aprono lì, sul PC e nel cloud; nella radice si committano nel repository documentale (.gitignore le riammette).

Script a parte e non dentro gen_agents.py: gen_agents copia un file per repository, qui sono N moduli per
repository con l'intestazione in un altro punto; tenerli separati lascia ciascuno corto. I repository sono
gli stessi di N.2 (si riusa gen_agents.repositories), quindi vale per i progetti presenti e futuri.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py            controlla: fresca / vecchia / mancante (uscita 1 se non tutte fresche)
    sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py --scrivi   scrive le copie (cambia solo .claude/skills/; il commit lo fa chi tiene quel repository)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import originali  # noqa: E402
import testi  # noqa: E402
from gen_comandi import STATE_TEXTS  # noqa: E402
from gen_agents import ROOT, repositories  # noqa: E402

METODO = Path("_docs") / "metodo"
SKILLS = Path(".claude") / "skills"
HEADER = ("<!-- GENERATO da _docs/metodo/{modulo}/{sorgente} con `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — "
          "NON MODIFICARE: si cambia il modulo e si rigenera. -->\n"
          "> Copia di un modulo del Metodo Yaoki. I percorsi `_docs/…` e `_infra/…` sono nella radice del Metodo.\n")
HEADER_EN = ("<!-- GENERATED from _docs/metodo/{modulo}/{sorgente} with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — "
             "DO NOT EDIT: change the module and regenerate. -->\n"
             "> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.\n")


def modules(root: Path = ROOT) -> list[str]:
    """Every folder of _docs/metodo with a SKILL.md, sorted."""
    return sorted(d.name for d in (root / METODO).iterdir() if (d / "SKILL.md").is_file())


def render(module: str, root: Path = ROOT, lingua: str | None = None) -> str:
    """The generated copy: name/description block, then the header, then the rest of the module in the language (R.5:
    `originali` says which file; None = `lingua_scelta`)."""
    lingua = lingua or originali.lingua_scelta(root)
    source = originali.percorso(root, (METODO / module / "SKILL.md").as_posix(), lingua)
    text = source.read_text(encoding="utf-8").replace("\r\n", "\n")
    lines = text.split("\n")
    end = lines.index("---", 1) + 1 if lines[0] == "---" and "---" in lines[1:] else 0
    head, body = "\n".join(lines[:end]), "\n".join(lines[end:])
    header = HEADER_EN if lingua == "en" else HEADER
    return (head + "\n" if head else "") + header.format(modulo=module, sorgente=source.name) + body


def status(root: Path = ROOT, lingua: str | None = None) -> list[dict]:
    """For the root and each repository, each module: fresca (same as render), vecchia (changed or edited by hand) or mancante."""
    want = {m: render(m, root, lingua) for m in modules(root)}
    out = []
    for repo in [root, *repositories(root)]:
        for m, text in want.items():
            f = repo / SKILLS / m / "SKILL.md"
            if not f.exists():
                state = "mancante"
            else:
                state = "fresca" if f.read_text(encoding="utf-8").replace("\r\n", "\n") == text else "vecchia"
            out.append({"repo": repo.relative_to(root).as_posix(), "modulo": m, "stato": state})
    return out


def write(root: Path = ROOT, lingua: str | None = None) -> list[str]:
    """Write every copy that is not fresh; return the paths written."""
    written = []
    for s in status(root, lingua):
        if s["stato"] != "fresca":
            f = root / s["repo"] / SKILLS / s["modulo"] / "SKILL.md"
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(render(s["modulo"], root, lingua), encoding="utf-8", newline="\n")
            written.append(f.relative_to(root).as_posix())
    return written


def main(argv: list[str], root: Path = ROOT) -> int:
    """Check (default) or write, and say it in plain words."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if "--scrivi" in argv:
        for path in write(root):
            print(testi.messaggio("script.gen_comandi.written", ROOT, path=path))
    rows = status(root)
    for s in rows:
        print(f"{'✓' if s['stato'] == 'fresca' else '✗'} {s['repo']}/.claude/skills/{s['modulo']}/SKILL.md: {testi.messaggio(STATE_TEXTS[s['stato']], ROOT)}")
    bad = [s for s in rows if s["stato"] != "fresca"]
    print(testi.messaggio("script.gen_skill.outcome", ROOT, ok=len(rows) - len(bad), total=len(rows)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
