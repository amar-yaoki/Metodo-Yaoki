"""Potatura mensile di settings.local.json (Metodo Yaoki R04, punto G.4).

Le regole «consenti sempre» date durante il lavoro finiscono in .claude/settings.local.json e
non se ne vanno più. Questo script le toglie tutte: salva una copia datata in .claude/archivio/
(fuori da Git), svuota il file e annota la data in _infra/metodo/potatura.json.
Le regole che servono davvero ogni giorno vanno nel settings.json versionato (≤ 40).

Uso (dalla radice del Metodo, una volta al mese):
    sh _infra/metodo/lancia.sh _infra/metodo/pota_permessi.py
"""
import json
import sys
from datetime import date
from pathlib import Path

import testi

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / ".claude" / "settings.local.json"
ARCHIVE = ROOT / ".claude" / "archivio"
REGISTRY = ROOT / "_infra" / "metodo" / "potatura.json"


def pota(local: Path, archive: Path, registry: Path, today: date) -> list[str]:
    """Empty the local permissions, keep a dated copy, record the date; return the removed allow rules."""
    data = json.loads(local.read_text(encoding="utf-8")) if local.exists() else {}
    perms = data.get("permissions", {})
    allow, deny = perms.get("allow", []), perms.get("deny", [])
    archive.mkdir(parents=True, exist_ok=True)
    (archive / f"settings.local-{today.isoformat()}.json").write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    data["permissions"] = {"allow": [], "deny": []}
    local.parent.mkdir(parents=True, exist_ok=True)
    local.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    registry.write_text(json.dumps({"ultima": today.isoformat(), "regole_tolte": len(allow) + len(deny)},
                                   indent=2) + "\n", encoding="utf-8")
    return allow


def main() -> int:
    """Prune the real local settings and say how many rules went away (values not printed)."""
    sys.stdout.reconfigure(encoding="utf-8")
    removed = pota(LOCAL, ARCHIVE, REGISTRY, date.today())
    print(testi.messaggio("script.pota_permessi.done", ROOT, n=len(removed)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
