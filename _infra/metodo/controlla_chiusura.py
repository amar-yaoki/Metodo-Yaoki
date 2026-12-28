"""Chiusura di sessione con riassunto (Metodo Yaoki R04, punto N.19 parte 2, regola nucleo:5.5).

Ogni giorno in cui c'è un commit «Regia: …» deve esserci un riassunto `_backup-claude-memory/sessioni/SESSIONE-<AAAA-MM-GG>-*.md`
con la stessa data. Si guardano i commit dal giorno `--dal` (default: DAL, il giorno in cui la regola è controllata).

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/controlla_chiusura.py [--dal AAAA-MM-GG]    giorni senza riassunto; codice 1 se ce n'è uno
"""
import subprocess
import sys
from pathlib import Path

import testi

ROOT = Path(__file__).resolve().parents[2]
SESSIONI = Path("_backup-claude-memory") / "sessioni"
DAL = "2026-10-19"


def problemi(repo: Path = ROOT, dal: str = DAL) -> list[str]:
    """The days (AAAA-MM-GG, from `dal` on) with a «Regia:» commit and no summary file of the same date."""
    log = subprocess.run(["git", "-C", str(repo), "log", "--format=%ad%x09%s", "--date=short", f"--since={dal}"],
                         capture_output=True, text=True, encoding="utf-8").stdout
    days = {line.split("\t", 1)[0] for line in log.splitlines()
            if "\t" in line and line.split("\t", 1)[1].lower().startswith("regia:")}
    return sorted(d for d in days if d >= dal and not list((repo / SESSIONI).glob(f"SESSIONE-{d}-*.md")))


def main(argv: list[str]) -> int:
    """Print the days without a summary; exit 1 if there are any."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    dal = argv[argv.index("--dal") + 1] if "--dal" in argv else DAL
    bad = problemi(ROOT, dal)
    for d in bad:
        print(testi.messaggio("script.controlla_chiusura.missing_summary_line", ROOT,
                              giorno=d, cartella=SESSIONI.as_posix()))
    print(testi.messaggio("script.controlla_chiusura.esito_problems", ROOT, n=len(bad)) if bad
          else testi.messaggio("script.controlla_chiusura.esito_ok", ROOT))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
