"""Comandi del Metodo installati nell'utente (Metodo Yaoki R04, punto P.16).

I comandi (es. `/myaoki`) stanno nel repository in `.claude/commands/`. Per usarli in qualsiasi cartella di progetto
si copiano in `~/.claude/commands/`, con `{{METODO}}` sostituito dal percorso di questo Metodo. Chi riceve il Metodo
lancia questo script una volta.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/gen_comandi.py            controlla: fresca / vecchia / mancante (uscita 1 se non tutte fresche)
    sh _infra/metodo/lancia.sh _infra/metodo/gen_comandi.py --scrivi   scrive le copie nell'utente
"""
import sys
from pathlib import Path

import percorsi
import testi

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / ".claude" / "commands"
USER_DIR = percorsi.comandi()
# R.5: lo stato di una copia come si stampa (`fresca`, `vecchia`, `mancante` restano i valori del codice).
STATE_TEXTS = {"fresca": "script.gen_comandi.state_fresca", "vecchia": "script.gen_comandi.state_vecchia",
               "mancante": "script.gen_comandi.state_mancante"}


def render(source: Path) -> str:
    """The installed copy of a command: the Metodo path filled in."""
    return source.read_text(encoding="utf-8").replace("\r\n", "\n").replace("{{METODO}}", ROOT.as_posix())


def status(dest: Path = USER_DIR) -> list[dict]:
    """For each command: fresca (same as render), vecchia (source changed or edited by hand) or mancante."""
    out = []
    for src in sorted(SOURCE.glob("*.md")):
        f = dest / src.name
        if not f.exists():
            state = "mancante"
        else:
            state = "fresca" if f.read_text(encoding="utf-8").replace("\r\n", "\n") == render(src) else "vecchia"
        out.append({"comando": src.stem, "stato": state})
    return out


def write(dest: Path = USER_DIR) -> list[str]:
    """Write every command that is not fresh; return the names written."""
    dest.mkdir(parents=True, exist_ok=True)
    written = []
    for s in status(dest):
        if s["stato"] != "fresca":
            (dest / f"{s['comando']}.md").write_text(render(SOURCE / f"{s['comando']}.md"), encoding="utf-8", newline="\n")
            written.append(s["comando"])
    return written


def main(argv: list[str]) -> int:
    """Check (default) or write, and say it in plain words."""
    sys.stdout.reconfigure(encoding="utf-8")
    if "--scrivi" in argv:
        for name in write():
            print(testi.messaggio("script.gen_comandi.written", ROOT, path=USER_DIR / f"{name}.md"))
    rows = status()
    for r in rows:
        print(f"{'✓' if r['stato'] == 'fresca' else '✗'} /{r['comando']}: {testi.messaggio(STATE_TEXTS[r['stato']], ROOT)}")
    ok = all(r["stato"] == "fresca" for r in rows)
    print(testi.messaggio("script.gen_comandi.outcome", ROOT, ok=sum(r["stato"] == "fresca" for r in rows), total=len(rows)))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
