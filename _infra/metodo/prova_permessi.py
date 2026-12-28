"""Prova del pilota per G.4 (Metodo Yaoki R04): i permessi di Claude in 4 righe ✓/✗.

Prima i file veri della radice del Metodo, poi un caso finto con una potatura di 40 giorni fa,
per vedere che il controllo se ne accorge. Non modifica nulla e non stampa le regole.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/prova_permessi.py
"""
import json
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import controlla_permessi as cp  # noqa: E402
import testi  # noqa: E402


def rows(registry: Path, today: date) -> list[tuple[bool, str]]:
    """The four checks of G.4 (and U.1), as (ok, sentence)."""
    secrets = cp.secret_rules()
    allow = json.loads(cp.VERSIONED.read_text(encoding="utf-8"))["permissions"]["allow"] if cp.VERSIONED.exists() else []
    jolly, segreti = [], []
    for f in cp.FILES:
        if f.exists():
            for p in cp.check(f, secrets)[0]:
                (segreti if "segreto" in p else jolly).append(p)
    pruning = cp.check_pruning(registry, today)
    last = json.loads(registry.read_text(encoding="utf-8"))["ultima"] if registry.exists() else testi.messaggio("script.prova_permessi.never")
    return [
        (not cp.check_versioned(cp.VERSIONED), testi.messaggio("script.prova_permessi.versioned", n=len(allow), top=cp.MAX_ALLOW)),
        (not jolly, testi.messaggio("script.prova_permessi.wildcards", n=len(jolly))),
        (not segreti, testi.messaggio("script.prova_permessi.secrets", n=len(segreti))),
        (not pruning, testi.messaggio("script.prova_permessi.pruning", last=last, top=cp.MAX_PRUNING_DAYS)),
    ]


def show(title: str, registry: Path, today: date) -> list[bool]:
    """Print one block of four lines; return the four outcomes."""
    print(f"\n{title}")
    out = rows(registry, today)
    for ok, text in out:
        print(f"  {'✓' if ok else '✗'} {text}")
    return [ok for ok, _ in out]


def main() -> int:
    """Real files first, then the same check with a pruning made 40 days ago."""
    sys.stdout.reconfigure(encoding="utf-8")
    today = date.today()
    real = show(testi.messaggio("script.prova_permessi.real"), cp.PRUNING, today)
    with tempfile.TemporaryDirectory() as tmp:
        old = Path(tmp) / "potatura.json"
        old.write_text(json.dumps({"ultima": (today - timedelta(days=40)).isoformat()}), encoding="utf-8")
        fake = show(testi.messaggio("script.prova_permessi.fake"), old, today)
    ok = all(real) and fake[:3] == real[:3] and not fake[3]
    print("\n" + testi.messaggio("script.prova_permessi.ok" if ok else "script.prova_permessi.bad"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
