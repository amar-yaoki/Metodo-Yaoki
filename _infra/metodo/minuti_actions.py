"""G.45 (lista METODO): minuti di GitHub Actions usati nel mese.

Legge dall'API di fatturazione di GitHub (`gh api`, sola lettura, attraverso `rapporto_ci.gh_json`) i minuti di Actions
del mese e li confronta con la soglia gratuita e la percentuale di avviso del registro dei servizi A.7
(`_docs/SERVIZI.md`): l'API non dà la soglia del piano. Una riga dice il consumo in percentuale e avvisa oltre la
soglia; senza accesso all'API dice che i minuti non si leggono, mai un numero inventato. `minuti` e `decide` sono
pure; le chiamate a `gh` stanno in `stato`.

Uso:
    sh _infra/metodo/lancia.sh -c "import minuti_actions; print(minuti_actions.stato('.')['riga'])"    (dalla radice del repository)
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path
from typing import Optional

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "_infra" / "piano"))
import rapporto_ci  # noqa: E402
import servizi  # noqa: E402
import stato_ci  # noqa: E402
import testi  # noqa: E402

SERVIZIO = "GitHub Actions"
AVVISO = 0.8
MESE = "users/{login}/settings/billing/usage?year={anno}&month={mese}"


def minuti(usage) -> float:
    """I minuti di Actions di `usage`: solo le voci `product == "actions"` con `unitType == "Minutes"`."""
    if not isinstance(usage, dict):
        return 0.0
    return sum(float(voce.get("quantity") or 0) for voce in usage.get("usageItems") or []
               if isinstance(voce, dict) and voce.get("product") == "actions"
               and voce.get("unitType") == "Minutes")


def decide(usati: Optional[float], soglia: Optional[float], avviso: Optional[float],
           lingua: str = "it") -> dict:
    """La riga del consumo e i suoi dati, senza chiamate: `percento` e `oltre`, o `None`/False se manca un dato.

    `usati` None (API illeggibile) o `soglia` None (registro senza soglia): nessuna percentuale e nessun avviso.
    `avviso` None vale `AVVISO`; i minuti si scrivono interi.
    """
    avviso = AVVISO if avviso is None else avviso
    if usati is None:
        return {"riga": testi.t("cli.actions_unreadable", lingua), "oltre": False, "percento": None}
    if not soglia:
        return {"riga": testi.t("cli.actions_no_threshold", lingua), "oltre": False, "percento": None}
    quota = usati / soglia
    percento = round(quota * 100)
    oltre = quota >= avviso
    riga = testi.t("cli.actions_over" if oltre else "cli.actions_usage", lingua).format(
        percento=percento, usati=round(usati), soglia=round(soglia))
    return {"riga": riga, "oltre": oltre, "percento": percento}


def stato(repo: Path, today: Optional[date] = None, gh=None, reg: Optional[dict] = None,
          lingua: Optional[str] = None) -> Optional[dict]:
    """Il consumo del mese del repository, o None se non è su GitHub (`gh` allora non si chiama).

    Legge con `gh` (predefinito `rapporto_ci.gh_json`, sola lettura) l'utente e l'uso del mese di `today`; soglia e
    avviso vengono dal registro (`servizi.read()`, predefinito). Una lettura che non riesce dà una riga senza numeri.
    """
    if stato_ci.slug(repo) is None:
        return None
    if lingua is None:
        import myaoki
        lingua = myaoki.lingua_di(repo)
    gh = gh or rapporto_ci.gh_json
    reg = servizi.read() if reg is None else reg
    today = today or date.today()
    soglia = None
    for riga in reg.get("servizi") or []:
        if riga.get("servizio") == SERVIZIO:
            soglia = servizi.number(riga.get("soglia gratuita", ""))
            break
    utente = gh("user")
    login = utente.get("login") if isinstance(utente, dict) else None
    usage = gh(MESE.format(login=login, anno=today.year, mese=today.month)) if login else None
    usati = minuti(usage) if isinstance(usage, dict) else None
    return decide(usati, soglia, reg.get("soglia_avviso"), lingua)
