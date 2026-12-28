"""AGENTS.md generato nei repository dei progetti (Metodo Yaoki R04, punto N.2).

Gli strumenti di IA leggono AGENTS.md solo dentro il repository in cui lavorano. Questo script copia
il nucleo (AGENTS.md) in ogni repository di progetto, con un'intestazione «non modificare».
I repository si trovano da soli: ogni cartella con .git dentro la radice del Metodo (esclusa la radice), fino a
3 livelli. Così vale per i progetti presenti e futuri. I progetti senza repository proprio stanno nel
repository documentale e leggono già il nucleo della radice.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py            controlla: fresca / vecchia / mancante (uscita 1 se non tutte fresche)
    sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py --scrivi   scrive le copie (cambia solo AGENTS.md; il commit lo fa chi tiene quel repository)
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import originali  # noqa: E402
import testi  # noqa: E402
from gen_comandi import STATE_TEXTS  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DEPTH = 3
SKIP = {"node_modules", "vendor", ".git", "_docs", "_infra", "_backup-claude-memory"}
HEADER = ("<!-- GENERATO da AGENTS.md con `sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py` — NON MODIFICARE: "
          "si cambia il nucleo e si rigenera. -->\n"
          "> Copia del nucleo del Metodo Yaoki. I percorsi `_docs/…` e `_infra/…` sono nella radice del Metodo.\n\n")
HEADER_EN = ("<!-- GENERATED from AGENTS.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py` — DO NOT EDIT: "
             "change the core and regenerate. -->\n"
             "> Copy of the core of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.\n\n")


def header(lingua: str = "it") -> str:
    """The «do not edit» header in the language (`en` English, anything else Italian)."""
    return HEADER_EN if lingua == "en" else HEADER


def repositories(root: Path = ROOT) -> list[Path]:
    """Every folder with a .git inside root (root excluded), up to DEPTH levels; nested repos not searched."""
    found = []
    for dirpath, dirnames, _ in os.walk(root):
        here = Path(dirpath)
        depth = len(here.relative_to(root).parts)
        if depth and (here / ".git").is_file():
            dirnames[:] = []  # a worktree of a repository already counted (.git is a file): it gets the copy with the merge
            continue
        if depth and (here / ".git").is_dir():
            found.append(here)
            dirnames[:] = []
            continue
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP and not d.startswith(".")) if depth < DEPTH else []
    return sorted(found)


def render(root: Path = ROOT, lingua: str | None = None) -> str:
    """The generated copy: header + nucleus in the language (R.5: `originali` says which file; None = `lingua_scelta`)."""
    lingua = lingua or originali.lingua_scelta(root)
    source = originali.percorso(root, "AGENTS.md", lingua)
    return header(lingua) + source.read_text(encoding="utf-8").replace("\r\n", "\n")


def status(root: Path = ROOT, lingua: str | None = None) -> list[dict]:
    """For each repository: fresca (same as render), vecchia (nucleus changed or edited by hand) or mancante."""
    want, out = render(root, lingua), []
    for repo in repositories(root):
        f = repo / "AGENTS.md"
        if not f.exists():
            state = "mancante"
        else:
            state = "fresca" if f.read_text(encoding="utf-8").replace("\r\n", "\n") == want else "vecchia"
        out.append({"repo": repo.relative_to(root).as_posix(), "stato": state})
    return out


def write(root: Path = ROOT, lingua: str | None = None) -> list[str]:
    """Write AGENTS.md in every repository that is not fresh; return the ones written."""
    want, written = render(root, lingua), []
    for s in status(root, lingua):
        if s["stato"] != "fresca":
            (root / s["repo"] / "AGENTS.md").write_text(want, encoding="utf-8", newline="\n")
            written.append(s["repo"])
    return written


def main(argv: list[str]) -> int:
    """Check (default) or write, and say it in plain words."""
    sys.stdout.reconfigure(encoding="utf-8")
    if "--scrivi" in argv:
        for repo in write():
            print(testi.messaggio("script.gen_comandi.written", ROOT, path=f"{repo}/AGENTS.md"))
    rows = status()
    for s in rows:
        print(f"{'✓' if s['stato'] == 'fresca' else '✗'} {s['repo']}/AGENTS.md: {testi.messaggio(STATE_TEXTS[s['stato']], ROOT)}")
    bad = [s for s in rows if s["stato"] != "fresca"]
    print(testi.messaggio("script.gen_agents.outcome", ROOT, ok=len(rows) - len(bad), total=len(rows)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
