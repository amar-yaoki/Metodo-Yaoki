"""N.32: un solo dizionario IT/EN per il Metodo (pannello e i due Piani).

I testi stanno in `stile/testi.json`, con la chiave in inglese e un prefisso per chi li usa
(`common.`, `panel.`, `plan.`, `plans.`, `script.` per i messaggi degli script, R.5 tappa 3b). Ogni voce ha `it` e `en`, mai vuote. La lingua si sceglie
con la voce `lingua` delle impostazioni; una lingua che non c'è vale italiano e una chiave che
manca è un errore (eccezione), non un testo vuoto.
"""
import json
import sys
from pathlib import Path

FILE = Path(__file__).with_name("stile") / "testi.json"
PREFISSI = ("common", "panel", "plan", "plans", "script")
VOCI = json.loads(FILE.read_text(encoding="utf-8"))


def _errore(voce: str, dato: str) -> KeyError:
    """R.5: l'errore del dizionario con le sue stesse voci; se mancano anche quelle (o `originali.py`), la voce con il dato."""
    try:
        return KeyError(messaggio(voce, dato=dato) if voce in VOCI else f"{voce}: {dato}")
    except (ImportError, OSError):
        return KeyError(f"{voce}: {dato}")


def t(chiave: str, lingua: str = "it") -> str:
    """Il testo della chiave nella lingua chiesta: italiano se la lingua non c'è; chiave assente = errore."""
    if chiave not in VOCI:
        raise _errore("script.testi.missing_key", chiave)
    voce = VOCI[chiave]
    return voce.get(lingua) or voce["it"]


def gruppo(prefisso: str, lingua: str = "it") -> dict[str, str]:
    """Tutte le voci di un prefisso (`common`, `panel`, `plan`, `plans`), chiavi intere e testi nella lingua."""
    prefisso = prefisso.strip(".")
    if prefisso not in PREFISSI:
        raise _errore("script.testi.unknown_prefix", prefisso)
    chiavi = [chiave for chiave in VOCI if chiave.startswith(prefisso + ".")]
    if not chiavi:
        raise _errore("script.testi.empty_prefix", prefisso)
    return {chiave: t(chiave, lingua) for chiave in chiavi}


def numero(n: int, root: Path | None = None) -> str:
    """R.5: un intero con il separatore delle migliaia della lingua di root (12.000 in italiano, 12,000 in inglese)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import originali
    testo = f"{n:,}"
    return testo if originali.lingua_scelta(root or originali.ROOT) == "en" else testo.replace(",", ".")


def messaggio(chiave: str, root: Path | None = None, **valori) -> str:
    """R.5 tappa 3b: il messaggio di uno script nella lingua scelta per root (banco: italiano; copia: impostazioni o inglese).
    I `{nomi}` del testo si riempiono con `valori`; chiave assente = errore, come `t`."""
    # import qui: le guardie copiate nei progetti hanno testi.py ma non originali.py (N.19)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import originali
    return t(chiave, originali.lingua_scelta(root or originali.ROOT)).format(**valori)
