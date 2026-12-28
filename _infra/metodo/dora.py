"""N.42 (lista METODO): le 4 misure DORA in versione leggera, da git e dai rapporti dei giri.

Un progetto è «in produzione» se ha `PJ-<nome>/app/deploy/deploy.sh`. Deploy = ogni voce «update by push» del
reflog di `origin/master` (o `origin/main`) del repository `PJ-<nome>/app` (un push = un deploy, anche se porta
molti commit): si legge ciò che git ha già registrato, senza rete. Senza reflog si ripiega sui merge della
storia di primo genitore e tutto diventa stima. Ora di produzione = data del giro completo VERDE su quel commit
(`PJ-<nome>/giri/<sha>.txt`), altrimenti la data della voce di reflog (o del commit, nel ripiego).

Misure sugli ultimi 30 giorni dalla data di oggi:
    frequenza        deploy per settimana (misura)
    tempo al deploy  mediana, per deploy, tra la data autore del commit più vecchio entrato e la produzione (misura)
    deploy rotti     STIMA: quota di deploy seguiti entro 48 ore da un deploy il cui messaggio comincia con
                     fix, hotfix o Revert (qualsiasi maiuscola)
    tempo riparare   STIMA: mediana del tempo tra il deploy rotto e il primo deploy di correzione
Le due stime diventano misure col registro dei deploy (O.5 del progetto, v2.0).

Uso (dalla radice del Metodo):
    sh _infra/metodo/lancia.sh _infra/metodo/dora.py [<progetto o cartella>]
"""
import re
import statistics
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "piano"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from gen_piano import ROOT  # noqa: E402
import testi  # noqa: E402

FINESTRA_GIORNI = 30
ENTRO_ORE = 48
FONTI = {"push": "script.dora.source_push",
         "merge": "script.dora.source_merge"}
CORREZIONE = re.compile(r"(fix|hotfix|revert)\b", re.IGNORECASE)


def _git(repo: Path, *args: str) -> str:
    """Output of a read-only git command in `repo`; empty on any error."""
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    return r.stdout if r.returncode == 0 else ""


def in_produzione(progetto: Path) -> bool:
    return (progetto / "app" / "deploy" / "deploy.sh").is_file()


def giri_verdi(progetto: Path) -> dict[str, datetime]:
    """sha → data del giro completo VERDE più vecchio su quel commit."""
    trovati: dict[str, datetime] = {}
    for f in (progetto / "giri").glob("*.txt"):
        campi = dict(r.split(": ", 1) for r in f.read_text(encoding="utf-8").splitlines()[:8] if ": " in r)
        if campi.get("esito") != "VERDE" or campi.get("tipo") != "completo" or "commit" not in campi:
            continue
        try:
            quando = datetime.fromisoformat(campi["data"])
        except (KeyError, ValueError):
            continue
        sha = campi["commit"]
        trovati[sha] = min(quando, trovati.get(sha, quando))
    return trovati


def deploy_di(app: Path) -> tuple[str, list[dict]]:
    """(source, deploys) newest first. Source «push»: every «update by push» entry of the reflog of
    origin/master or origin/main (each push is a deploy, other reflog entries do not count). Without reflog: «merge»,
    the first-parent history of the same ref (an estimate)."""
    for ref in ("refs/remotes/origin/master", "refs/remotes/origin/main"):
        if not _git(app, "rev-parse", "--verify", "-q", ref).strip():
            continue
        push = []
        for r in _git(app, "reflog", "show", "--date=iso", "--format=%H%x1f%gd%x1f%gs", ref).splitlines():
            sha, gd, motivo = (r.split("\x1f") + ["", ""])[:3]
            if motivo.startswith("update by push"):
                quando = datetime.strptime(gd[gd.index("{") + 1:-1], "%Y-%m-%d %H:%M:%S %z")
                push.append({"sha": sha, "data": quando.isoformat()})
        if push:
            for d in push:
                d["msg"] = _git(app, "log", "-1", "--format=%s", d["sha"]).strip()
            return "push", push
        righe = _git(app, "log", "--first-parent", "--format=%H%x1f%cI%x1f%s", ref).splitlines()
        return "merge", [dict(zip(("sha", "data", "msg"), r.split("\x1f", 2))) for r in righe if r]
    return "merge", []


def _mediana_ore(valori: list[float]) -> float | None:
    return round(statistics.median(valori), 2) if valori else None


def misure(progetto: Path, oggi: date) -> dict | None:
    """The four measures of a project in production, or None if it has no deploy.sh."""
    if not in_produzione(progetto):
        return None
    app = progetto / "app"
    giri = giri_verdi(progetto)
    fonte, storia = deploy_di(app)
    dal = oggi - timedelta(days=FINESTRA_GIORNI)
    deploy = []
    for n, d in enumerate(storia):
        produzione = giri.get(d["sha"]) or datetime.fromisoformat(d["data"])
        if not dal <= produzione.date() <= oggi:
            continue
        precedente = storia[n + 1]["sha"] if n + 1 < len(storia) else None
        entrati = _git(app, "log", "--format=%aI", f"{precedente}..{d['sha']}" if precedente else d["sha"]).split()
        inizio = min((datetime.fromisoformat(a) for a in entrati), default=produzione)
        deploy.append({"msg": d["msg"], "produzione": produzione,
                       "ore": (produzione - inizio).total_seconds() / 3600})
    deploy.sort(key=lambda d: d["produzione"])
    rotti, riparare = 0, []
    for i, d in enumerate(deploy):
        correzioni = [c for c in deploy[i + 1:]
                      if c["produzione"] - d["produzione"] <= timedelta(hours=ENTRO_ORE) and CORREZIONE.match(c["msg"])]
        if correzioni:
            rotti += 1
            riparare.append((correzioni[0]["produzione"] - d["produzione"]).total_seconds() / 3600)
    n = len(deploy)
    return {
        "fonte": fonte,
        "deploy": n,
        "frequenza_settimana": n * 7 / FINESTRA_GIORNI,
        "tempo_al_deploy_ore": _mediana_ore([d["ore"] for d in deploy]),
        "stima": {"rotti": rotti, "quota_rotti": rotti / n if n else None, "tempo_riparare_ore": _mediana_ore(riparare)},
    }


def ore(valore: float | None) -> str:
    """Hours in plain words (one decimal at most); '—' when there is nothing to measure."""
    if valore is None:
        return "—"
    return testi.messaggio("script.dora.hours", ROOT, value=f"{valore:.1f}".rstrip("0").rstrip("."))


def righe(nome: str, m: dict) -> list[str]:
    """The measures of one project in plain words."""
    if not m["deploy"]:
        return [testi.messaggio("script.dora.no_deploys", ROOT, nome=nome, giorni=FINESTRA_GIORNI)]
    s = m["stima"]
    st = testi.messaggio("script.dora.estimate_suffix", ROOT) if m["fonte"] == "merge" else ""
    fonte = testi.messaggio(FONTI[m["fonte"]], ROOT)
    return [testi.messaggio("script.dora.header", ROOT, nome=nome, giorni=FINESTRA_GIORNI,
                            deploy=m["deploy"], fonte=fonte),
            testi.messaggio("script.dora.frequency", ROOT, suffix=st,
                            frequenza=f"{m['frequenza_settimana']:.1f}"),
            testi.messaggio("script.dora.lead_time", ROOT, suffix=st, ore=ore(m["tempo_al_deploy_ore"])),
            testi.messaggio("script.dora.broken_deploys", ROOT, rotti=s["rotti"], deploy=m["deploy"],
                            quota=f"{s['quota_rotti']:.0%}"),
            testi.messaggio("script.dora.repair_time", ROOT, ore=ore(s["tempo_riparare_ore"]))]


def main(argv: list[str]) -> int:
    """Print the measures of one project (name or folder) or of every project in production."""
    if len(argv) > 1:
        print(testi.messaggio("script.dora.usage", ROOT))
        return 1
    if argv:
        scelta = Path(argv[0])
        cartelle = [scelta] if scelta.is_dir() else sorted(ROOT.glob(f"PJ-{argv[0]}*"))
    else:
        cartelle = sorted(p for p in ROOT.glob("PJ-*") if p.is_dir())
    visti = 0
    for cartella in cartelle:
        m = misure(cartella, date.today())
        if m is not None:
            visti += 1
            print("\n".join(righe(cartella.name[3:] if cartella.name.startswith("PJ-") else cartella.name, m)))
    if not visti:
        print(testi.messaggio("script.dora.no_projects", ROOT))
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
