"""Obiettivo 8+ e Rotta controllati dalla macchina (Metodo Yaoki R04, punti G.48–G.52).

Solo funzioni che leggono e rispondono con dati; le frasi le scrive chi le chiama:
- `gen_piano.py` (avvisi del Piano): voti misurati da troppo tempo (G.48), punti non validi nella tabella (G.49),
  Rotta senza un punto dell'area col voto più basso (G.50), ultima misura della CRITICA che non cita `misura_aree.py` (G.51),
  misure del codice ferme (G.52);
- `guardia_stati.py` (pre-commit): blocca un punto non valido che ENTRA nella tabella con quel commit (G.49).
Lo chiamano loro: non si lancia da solo. La colonna «Misurata il» della tabella è facoltativa.
"""
import re
import subprocess
import tempfile
from datetime import date, timedelta
from pathlib import Path

GIORNI = 30  # G.48 and G.52: approved by the pilot on 22/12/2026
CALO_MINIMO = 0.05  # G.52: a measure that fell by less than 5% is standing still (67 -> 65 in two months)
COLONNA_PUNTI = "punti che portano a 8"
COLONNA_DATA = "misurata il"
PURE = ("except Exception", "except nudo", "catch vuoti", "colori fissi")  # no tool to install, a few seconds
DATA = re.compile(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\b")
PUNTO = r"[A-Z]+(?:\.|-)\d+[a-z]?"
INTERVALLO = re.compile(rf"\b({PUNTO})(?:\s*[–—]\s*({PUNTO}))?(?!\w)")
CHIUSI = ("verificato", "passato_progetto", "non_approvato")


def tabella(data: dict) -> dict | None:
    """The section with the Obiettivo 8+ table, or None."""
    return next((s for s in data["sections"] if s["scorecard"]), None)


def voto(testo: str) -> float | None:
    """A mark of the table as a number («5,5»), or None."""
    return float(testo.strip().replace(",", ".")) if re.fullmatch(r"\d+([.,]\d+)?", testo.strip()) else None


def ultima_data(testo: str, today: date) -> date | None:
    """The newest dd/mm[/yyyy] of a text; without the year, the last time that day came."""
    trovate = []
    for giorno, mese, anno in DATA.findall(testo):
        try:
            d = date(int(anno) if anno else today.year, int(mese), int(giorno))
            trovate.append(d if anno or d <= today else date(today.year - 1, d.month, d.day))
        except ValueError:
            continue
    return max(trovate, default=None)


def eta_misure(data: dict, today: date) -> list[tuple[str, date | None]]:
    """G.48: the areas whose measure has no date or is older than GIORNI, as (area, date).

    With the column «Misurata il» every area has its own date. Without it the date is one for the table (area ""): the title or
    the cells, never «Punti che portano a 8», where a date is a decision and not a measure.
    """
    sec = tabella(data)
    if any(COLONNA_DATA in r for r in sec["scorecard"]):
        date_ = [(r.get("area", ""), ultima_data(r.get(COLONNA_DATA, ""), today)) for r in sec["scorecard"]]
    else:
        testo = " ".join([sec["title"], *(str(v) for r in sec["scorecard"] for k, v in r.items() if k != COLONNA_PUNTI)])
        date_ = [("", ultima_data(testo, today))]
    return [(area, d) for area, d in date_ if d is None or (today - d).days > GIORNI]


def punti(testo: str) -> list[str]:
    """The points named in a text, with the ranges opened («U.1–U.3»); what is in brackets is a comment."""
    out = []
    for primo, ultimo in INTERVALLO.findall(re.sub(r"\([^()]*\)", " ", testo)):
        a, b = re.fullmatch(r"(\D+)(\d+)", primo), re.fullmatch(r"(\D+)(\d+)", ultimo)
        if a and b and a.group(1) == b.group(1) and int(a.group(2)) <= int(b.group(2)):
            out += [f"{a.group(1)}{n}" for n in range(int(a.group(2)), int(b.group(2)) + 1)]
        else:
            out += [p for p in (primo, ultimo) if p]
    return out


def _righe(data: dict) -> dict[str, dict]:
    """The points of the list by ID; a row that holds a range («U.1–U.3») answers for each of its points."""
    return {p: it for s in data["sections"] for it in s["items"] for p in (it["id"], *punti(it["id"]))}


def punti_non_validi(data: dict) -> list[tuple[str, str, str]]:
    """G.49: (area, point, state) for the points of the table that are missing ("") or NOT approved or superseded."""
    sec, righe, out = tabella(data), _righe(data), []
    for r in sec["scorecard"] if sec else []:
        for p in punti(r.get(COLONNA_PUNTI, "")):
            it = righe.get(p)
            if it is None:
                out.append((r.get("area", ""), p, ""))
            elif it["stato"] == "non_approvato" or re.search(r"\bsuperat[oi]\b", it["stato_testo"], re.IGNORECASE):
                out.append((r.get("area", ""), p, it["stato_testo"]))
    return out


def aree_fuori_rotta(data: dict) -> list[tuple[str, list[str]]]:
    """G.50: the areas with the lowest mark (below their goal) with no open point in the Rotta, as (area, open points)."""
    sec = tabella(data)
    rotta = next((s for s in data["sections"] if s["title"].lower().startswith("rotta")), None)
    voti = [(r, voto(r.get("oggi", ""))) for r in sec["scorecard"]]
    voti = [(r, v) for r, v in voti if v is not None]
    if rotta is None or not voti:
        return []
    minimo = min(v for _, v in voti)
    in_rotta = set(re.findall(PUNTO, " ".join(rotta["bullets"] + rotta["notes"]))) | set(punti(" ".join(rotta["bullets"] + rotta["notes"])))
    righe, out = _righe(data), []
    for r, v in voti:
        if v != minimo or v >= (voto(r.get("obiettivo", "")) or 8) or not r.get(COLONNA_PUNTI):
            continue
        aperti = [p for p in punti(r[COLONNA_PUNTI]) if p in righe and righe[p]["stato"] not in CHIUSI]
        if not set(aperti) & in_rotta:
            out.append((r.get("area", ""), aperti))
    return out


def misura_senza_comando(cartella: Path, sigla: str) -> str | None:
    """G.51: the title of the last «## Misura…» of the CRITICA of the project when it does not name misura_aree.py."""
    critiche = sorted(cartella.glob(f"CRITICA-{sigla}-R*.md"))
    if not critiche:
        return None
    parti = re.split(r"^## +", critiche[-1].read_text(encoding="utf-8", errors="replace"), flags=re.MULTILINE)
    misure = [p for p in parti[1:] if p.lower().startswith("misura")]
    return misure[-1].splitlines()[0].strip() if misure and "misura_aree.py" not in misure[-1] else None


def misure_ferme(root: Path, today: date) -> list[tuple[str, int, int]]:
    """G.52: (measure, value GIORNI days ago, value now) for the measures of the code that did not fall by CALO_MINIMO.

    Both values come from the commits (`git archive`), never from the folder: worktrees and libraries are not the project.
    """
    if not root.is_dir():
        return []
    import misura_aree
    import non_peggiorare
    limite = (today - timedelta(days=GIORNI)).isoformat() + "T23:59:59"
    r = subprocess.run(["git", "-C", str(root), "rev-list", "-1", f"--before={limite}", "HEAD"], capture_output=True, text=True)
    allora = r.stdout.strip()
    if r.returncode != 0 or not allora:
        return []
    tokens, valori = misura_aree.tokens_files(root), []
    for commit in (allora, "HEAD"):
        with tempfile.TemporaryDirectory() as tmp:
            if not non_peggiorare.extract(root, commit, Path(tmp)):
                return []
            valori.append({n: int(v) for n, v, _ in misura_aree.rows(Path(tmp), tokens=tokens, solo=PURE) if v.isdigit()})
    prima, ora = valori
    return [(n, prima[n], ora[n]) for n in PURE if ora[n] > 0 and ora[n] > prima[n] * (1 - CALO_MINIMO)]
