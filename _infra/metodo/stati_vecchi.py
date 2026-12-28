"""Elenco degli stati e numeri che invecchiano già scritti (Metodo Yaoki R04, G.7).

Stesse regole della guardia al commit (.githooks/stati-patterns.txt e stati-eccezioni.txt),
ma su tutto il testo dei file controllati. È la lista di pulizia per X.4 e X.5. Non modifica nulla.

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/stati_vecchi.py
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import guardia_stati  # noqa: E402
import testi  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def main() -> int:
    """Print every hit, then the count per file."""
    sys.stdout.reconfigure(encoding="utf-8")
    hits = guardia_stati.scan_all(ROOT)
    for path, n, word in hits:
        print(f"{path}:{n}  «{word}»")
    print(testi.messaggio("script.stati_vecchi.total", ROOT, n=len(hits), files=len({h[0] for h in hits})))
    for path, c in Counter(h[0] for h in hits).most_common():
        print(f"  {c:3}  {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
