"""N.28 — Nessun comando muto: una riga su stderr a ogni fase, con i secondi passati dall'inizio.

I comandi lunghi del Metodo (`myaoki.py --applica`, `gen_piano.py`, `gen_piani.py`, `misura_aree.py`) possono durare un
minuto o più: senza una riga il pilota pensa che siano fermi. `Avanzamento` scrive **solo su stderr** — stdout, `--json` e
i file scritti restano quelli di prima — una riga per fase e, per le fasi lunghe, una riga per elemento:

    [pagella] prove a secco degli hook… (12 s)
    [pagella] fatto (54 s)

Niente colori, niente barre, niente thread: una riga, e via.

Solo libreria standard, e il dizionario `testi.py` quando c'è accanto (R.5).
"""
import sys
import time


def _done() -> str:
    """The word of the last line; a copy alone (no dictionary next to it) says the key (R.5)."""
    try:
        import testi
        return testi.messaggio("script.avanzamento.done")
    except (ImportError, OSError, AttributeError, KeyError, ValueError):
        return "script.avanzamento.done"


class Avanzamento:
    """Il nome del comando e le sue fasi: chi legge sa a che punto è e da quanti secondi."""

    def __init__(self, nome: str, stream=None) -> None:
        self.nome = nome
        if stream is None and hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8")  # on Windows the «…» came out in the code page of the terminal
        self._stream = stream
        self.inizio = time.monotonic()
        self._ultima: float | None = None  # quando è stata scritta l'ultima riga (per il ritmo di `passo`)

    @property
    def stream(self):
        """stderr al momento della scrittura (non fissato all'importazione: i test possono prenderlo)."""
        return self._stream if self._stream is not None else sys.stderr

    def secondi(self) -> int:
        """I secondi passati dall'inizio del comando, arrotondati per difetto."""
        return int(time.monotonic() - self.inizio)

    def fase(self, testo: str) -> None:
        """Una riga con la fase che comincia (o l'elemento in corso) e i secondi passati dall'inizio."""
        print(f"[{self.nome}] {testo}… ({self.secondi()} s)", file=self.stream, flush=True)
        self._ultima = time.monotonic()

    def passo(self, testo: str) -> None:
        """Una riga come `fase`, ma solo se sono passati almeno 2 secondi dall'ultima scritta (di qualsiasi tipo):
        un lavoro lungo dice a che punto è senza riempire il terminale."""
        if self._ultima is not None and time.monotonic() - self._ultima < 2:
            return
        self.fase(testo)

    def fatto(self) -> None:
        """L'ultima riga: il comando ha finito, con il tempo totale."""
        print(f"[{self.nome}] {_done()} ({self.secondi()} s)", file=self.stream, flush=True)
        self._ultima = time.monotonic()
