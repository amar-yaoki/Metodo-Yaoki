"""Registro dei costi dei servizi (A.7, lista METODO): lettura di _docs/SERVIZI.md e i suoi avvisi.

Ogni servizio esterno che può costare ha una riga nel registro. Il prossimo controllo e gli avvisi
sono calcolati qui, mai scritti a mano (ALCOA). Funzioni pure: la data «oggi» arriva da chi chiama.

Avvisi per servizio:
    senza tetto              — tetto vuoto, «—» o «nessuno»
    vicino alla soglia       — uso ≥ soglia di avviso (riga «> Avviso vicino alla soglia: NN%» del registro)
    controllo scaduto        — ultimo controllo + frequenza < oggi (o mai controllato)
    non approvato dal pilota    — colonna Approvato senza la firma del pilota <pilota>:gg/mm
    da completare            — piano, soglia gratuita o costo oltre vuoti
Usato da gen_piano.py (riquadro «Costi dei servizi» del Piano del Metodo) e gen_piani.py (riga «Costi» per progetto).
"""
import calendar
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRO = ROOT / "_docs" / "SERVIZI.md"


def _testi():
    """N.32: il modulo dei testi del Metodo, preso come fa `gen_piano.testi_modulo()`."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gen_piano
    return gen_piano.testi_modulo()


def msg(chiave: str, **valori) -> str:
    """R.5: un messaggio `script.servizi.*` nella lingua del banco (italiano) o della copia."""
    return _testi().messaggio(chiave, ROOT, **valori)

COLUMNS = ["servizio", "progetto", "piano", "soglia gratuita", "costo oltre", "tetto impostato",
           "uso all'ultimo controllo", "frequenza", "ultimo controllo", "approvato", "fonte", "note"]
TO_FILL = ["piano", "soglia gratuita", "costo oltre"]
MONTHS = {"mensile": 1, "bimestrale": 2, "trimestrale": 3, "semestrale": 6, "annuale": 12}
DAYS = {"giornaliera": 1, "settimanale": 7, "quindicinale": 14}
NO_CAP = {"", "—", "-", "nessuno", "nessuna"}
ALERT_LINE = re.compile(r"avviso vicino alla soglia:\s*(\d+(?:[.,]\d+)?)\s*%", re.IGNORECASE)


def approved_rx() -> re.Pattern:
    """N.35: la firma di approvazione è `<pilota>:gg/mm`, con il nome letto dalle impostazioni (gen_piano.FIRMA)."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import gen_piano
    return re.compile(rf"\b{re.escape(gen_piano.FIRMA)}:\d{{1,2}}/\d{{1,2}}\b", re.IGNORECASE)


def plain(cell: str) -> str:
    """Cell text without markdown emphasis and code marks."""
    return re.sub(r"[*`]", "", cell).strip()


def number(text: str) -> float | None:
    """First number of a cell, Italian style (1.800 = 1800, 0,5 = 0.5); None if there is none."""
    m = re.search(r"\d[\d.]*(?:,\d+)?", text)
    if not m:
        return None
    raw = m.group(0)
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", raw):
        raw = raw.replace(".", "")
    try:
        return float(raw.replace(",", "."))
    except ValueError:
        return None


def parse(md: str) -> dict:
    """Read the registry: alert threshold, service rows and form problems (missing table or columns)."""
    m = ALERT_LINE.search(md)
    out = {"soglia_avviso": float(m.group(1).replace(",", ".")) / 100 if m else None, "servizi": [], "problemi": []}
    headers = None
    for line in md.splitlines():
        if not line.startswith("|"):
            headers = None
            continue
        cells = [plain(c) for c in line.strip().strip("|").split("|")]
        if headers is None:
            headers = [c.lower().replace("’", "'") for c in cells]
            if "servizio" in headers:
                missing = [c for c in COLUMNS if c not in headers]
                out["problemi"] += [msg("script.servizi.column_missing", column=c[0].upper() + c[1:]) for c in missing]
            continue
        if all(set(c) <= set("-: ") for c in cells) or "servizio" not in headers:
            continue
        cells += [""] * (len(headers) - len(cells))
        out["servizi"].append(dict(zip(headers, cells)))
    if not out["servizi"] and not out["problemi"]:
        out["problemi"].append(msg("script.servizi.no_services_table"))
    return out


def read(path: Path = REGISTRO) -> dict:
    """The registry at path; a missing file is a problem, not a crash."""
    if not path.is_file():
        return {"soglia_avviso": None, "servizi": [], "problemi": [msg("script.servizi.file_not_found", file=path.name)]}
    return parse(path.read_text(encoding="utf-8"))


def add_months(d: date, n: int) -> date:
    """Same day n months later (last day of the month when it does not exist)."""
    y, m = divmod(d.month - 1 + n, 12)
    y, m = d.year + y, m + 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def next_check(last: date, freq: str) -> date | None:
    """Last check + frequency; None for an unknown frequency."""
    f = freq.strip().lower()
    if f in DAYS:
        return date.fromordinal(last.toordinal() + DAYS[f])
    if f in MONTHS:
        return add_months(last, MONTHS[f])
    return None


def read_date(text: str, today: date) -> date | None:
    """gg/mm/aaaa, or gg/mm (this year, or the previous one if that date is in the future); None if unreadable."""
    m = re.fullmatch(r"(\d{1,2})/(\d{1,2})(?:/(\d{4}))?", text.strip())
    if not m:
        return None
    try:
        d = date(int(m.group(3) or today.year), int(m.group(2)), int(m.group(1)))
    except ValueError:
        return None
    return d.replace(year=d.year - 1) if not m.group(3) and d > today else d


def usage(row: dict) -> float | None:
    """Use as a fraction of the free threshold: «85%», or use / threshold when both have a number."""
    used = row.get("uso all'ultimo controllo", "")
    if "%" in used:
        n = number(used)
        return n / 100 if n is not None else None
    u, s = number(used), number(row.get("soglia gratuita", ""))
    return u / s if u is not None and s else None


def check(reg: dict, today: date) -> list[dict]:
    """Every service with its next check and the reasons it needs attention."""
    if reg["problemi"]:
        return []
    out = []
    for row in reg["servizi"]:
        reasons = []
        if row["tetto impostato"].strip().lower() in NO_CAP:
            reasons.append(msg("script.servizi.no_cap"))
        share = usage(row)
        if share is not None and reg["soglia_avviso"] is not None and share >= reg["soglia_avviso"]:
            reasons.append(msg("script.servizi.near_threshold", percent=round(share * 100),
                               threshold=row["soglia gratuita"] or msg("script.servizi.threshold_word")))
        nxt = None
        last = read_date(row["ultimo controllo"], today) if row["ultimo controllo"] else None
        if not row["ultimo controllo"]:
            reasons.append(msg("script.servizi.check_expired_never"))
        elif last is None:
            reasons.append(msg("script.servizi.date_unreadable", value=row["ultimo controllo"]))
        else:
            nxt = next_check(last, row["frequenza"])
            if nxt is None:
                reasons.append(msg("script.servizi.frequency_unknown", value=row["frequenza"]))
            elif nxt < today:
                reasons.append(msg("script.servizi.check_expired", date=nxt.strftime("%d/%m/%Y")))
        if not approved_rx().search(row["approvato"]):
            reasons.append(msg("script.servizi.not_approved"))
        empty = [c for c in TO_FILL if not row[c].strip()]
        if empty:
            reasons.append(msg("script.servizi.to_complete", fields=", ".join(empty)))
        out.append({"servizio": row["servizio"], "progetto": row["progetto"].strip().upper(),
                    "prossimo": nxt, "motivi": reasons})
    return out


def entries(reg: dict, today: date) -> list[dict]:
    """What needs attention, for the «Costi dei servizi» box: registry problems first, then one entry per service."""
    problems = list(reg["problemi"])
    if not problems and reg["soglia_avviso"] is None:
        problems.append(msg("script.servizi.threshold_unset"))
    out = [{"servizio": msg("script.servizi.registry_name"), "progetto": "", "motivi": problems, "registro": True}] if problems else []
    return out + [{"servizio": s["servizio"], "progetto": s["progetto"], "motivi": s["motivi"]}
                  for s in check(reg, today) if s["motivi"]]


def warnings(reg: dict, today: date) -> list[str]:
    """The same entries as one line each («COSTI <servizio> (<progetto>): motivi»)."""
    out = []
    for e in entries(reg, today):
        if e.get("registro"):  # R.5: a mark, not the name, which follows the language
            out += [msg("script.servizi.cost_registry", reason=m) for m in e["motivi"]]
        else:
            out.append(msg("script.servizi.cost_service", service=e["servizio"], project=e["progetto"] or "—",
                           reasons="; ".join(e["motivi"])))
    return out


def by_project(reg: dict, today: date) -> dict[str, dict]:
    """Per project code: number of services, services with warnings, and how many per kind of warning."""
    out: dict[str, dict] = {}
    for s in check(reg, today):
        p = out.setdefault(s["progetto"], {"servizi": 0, "con_avvisi": 0, "motivi": {}})
        p["servizi"] += 1
        if s["motivi"]:
            p["con_avvisi"] += 1
        for m in s["motivi"]:
            kind = re.split(r" \(|:| «", m)[0]
            p["motivi"][kind] = p["motivi"].get(kind, 0) + 1
    return out
