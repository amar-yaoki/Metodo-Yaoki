"""G.44 (lista METODO): allarme sulla CI ferma di un progetto.

Per ogni repository con `prova_deploy: "ci"` legge in sola lettura da GitHub (`gh api`, attraverso
`rapporto_ci.gh_json`) l'ultima esecuzione della CI sul ramo principale e dice in una riga, con progetto, data e
link, se è rossa o se dopo l'ultimo push non c'è un'esecuzione da più di `ORE` ore. Senza accesso a GitHub dice che
la CI non si può leggere: mai un verde inventato. `decide` è pura; le chiamate a `gh` stanno in `riga`.

Uso:
    sh _infra/metodo/lancia.sh -c "import stato_ci; print(stato_ci.riga('.'))"    (dalla radice del repository)
"""
from __future__ import annotations

import re
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Optional

import impostazioni
import rapporto_ci
import testi

ORE = 24
GITHUB = re.compile(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?/?$")
RUN_SLUG = re.compile(r"github\.com/([^/\s]+/[^/\s]+)/")


def slug(repo: Path) -> Optional[str]:
    """«proprietario/nome» dall'`origin` di git se è su github.com, altrimenti None."""
    try:
        r = subprocess.run(["git", "-C", str(repo), "remote", "get-url", "origin"],
                           capture_output=True, text=True, check=True)
    except (OSError, subprocess.SubprocessError):
        return None
    m = GITHUB.search(r.stdout.strip())
    return m.group(1) if m else None


def _date(text: Optional[str]) -> Optional[datetime]:
    """La data ISO 8601 di GitHub come datetime con fuso, o None se manca o non si legge."""
    if not text:
        return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


def _day(text: Optional[str]) -> str:
    """La data ISO 8601 come gg/mm (vuota se non si legge)."""
    d = _date(text)
    return d.strftime("%d/%m") if d else ""


def _older(text: Optional[str], now: datetime) -> bool:
    """True se la data ISO 8601 è più vecchia di `ORE` ore rispetto a now."""
    d = _date(text)
    return bool(d) and now - d > timedelta(hours=ORE)


def _slug_of(run, head) -> str:
    """Lo slug per la riga: dalla testa del ramo o dal link dell'esecuzione."""
    if isinstance(head, dict) and head.get("slug"):
        return head["slug"]
    url = run.get("html_url") if isinstance(run, dict) else None
    m = RUN_SLUG.search(url or "")
    return m.group(1) if m else ""


def decide(run, head, now, lingua: str = "it") -> Optional[str]:
    """Una riga di allarme quando la CI è rossa o ferma, altrimenti None (pura: nessuna chiamata a GitHub).

    a) l'esecuzione è conclusa e non è `success`: rossa, con la data dell'esecuzione e il suo link;
    b) non c'è un'esecuzione sul commit di testa (nessuna, o su un altro sha) e il commit ha più di `ORE` ore;
    c) l'esecuzione sul commit di testa non è conclusa da più di `ORE` ore.
    Nei casi b) e c) la riga ha la data del commit di testa e il link alle Actions.
    """
    slug_ = _slug_of(run, head)
    if isinstance(run, dict) and run.get("status") == "completed" and run.get("conclusion") != "success":
        return testi.t("cli.ci_red", lingua).format(slug=slug_, data=_day(run.get("created_at")),
                                                   link=run.get("html_url") or "")
    on_head = isinstance(run, dict) and run.get("head_sha") == (head or {}).get("sha")
    if not on_head:
        if _older((head or {}).get("data"), now):
            return testi.t("cli.ci_stopped", lingua).format(
                slug=slug_, data=_day((head or {}).get("data")), link=f"https://github.com/{slug_}/actions")
        return None
    if run.get("status") != "completed" and _older(run.get("created_at"), now):
        return testi.t("cli.ci_stopped", lingua).format(
            slug=slug_, data=_day((head or {}).get("data")), link=f"https://github.com/{slug_}/actions")
    return None


def riga(repo: Path, now: Optional[datetime] = None, gh: Optional[Callable[[str], object]] = None,
         lingua: Optional[str] = None) -> Optional[str]:
    """La riga della CI del repository, o None se `prova_deploy` non è «ci» o il repository non è su GitHub.

    Legge con `gh` (predefinito `rapporto_ci.gh_json`, sola lettura) il ramo principale, l'ultimo commit e l'ultima
    esecuzione; se una lettura non riesce dice che la CI non si può leggere (mai None, mai «verde»).
    """
    if impostazioni.load(repo).get("prova_deploy") != "ci":
        return None
    slug_ = slug(repo)
    if slug_ is None:
        return None
    if lingua is None:
        import myaoki
        lingua = myaoki.lingua_di(repo)
    gh = gh or rapporto_ci.gh_json
    now = now or datetime.now(timezone.utc)
    info = gh(f"repos/{slug_}")
    if not isinstance(info, dict) or not info.get("default_branch"):
        return testi.t("cli.ci_unreadable", lingua).format(slug=slug_)
    branch = info["default_branch"]
    commit = gh(f"repos/{slug_}/commits/{branch}")
    if not isinstance(commit, dict) or not commit.get("sha"):
        return testi.t("cli.ci_unreadable", lingua).format(slug=slug_)
    date = ((commit.get("commit") or {}).get("committer") or {}).get("date")
    head = {"sha": commit["sha"], "data": date, "slug": slug_}
    runs = gh(f"repos/{slug_}/actions/runs?branch={branch}&per_page=1")
    if not isinstance(runs, dict) or not isinstance(runs.get("workflow_runs"), list):
        return testi.t("cli.ci_unreadable", lingua).format(slug=slug_)
    run = runs["workflow_runs"][0] if runs["workflow_runs"] else None
    return decide(run, head, now, lingua)
