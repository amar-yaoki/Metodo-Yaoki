"""Cartelle dell'utente usate dal Metodo (Metodo Yaoki R04, punto N.17).

Claude Code tiene le sue cose nella cartella dell'utente: `~/.claude`, con i registri delle
sessioni in `projects/`, i comandi installati in `commands/` e le impostazioni personali in
`settings.json`. Su Windows, Mac e Linux cambia solo la home: qui si dichiara una volta sola.
`METODO_CLAUDE_HOME`, se impostata, sposta tutte queste cartelle (serve ai test e a chi tiene la
cartella di Claude da un'altra parte); senza, sono le stesse di prima.
"""
import os
from pathlib import Path

VARIABILE = "METODO_CLAUDE_HOME"


def claude_home() -> Path:
    """The user's Claude Code folder: `METODO_CLAUDE_HOME` if set, else `~/.claude`."""
    value = os.environ.get(VARIABILE)
    return Path(value).expanduser() if value else Path.home() / ".claude"


def memoria() -> Path:
    """I registri delle sessioni (e la memoria locale) di Claude Code: `projects/`."""
    return claude_home() / "projects"


def comandi() -> Path:
    """I comandi installati per l'utente (es. `/myaoki`): `commands/`."""
    return claude_home() / "commands"


def impostazioni() -> Path:
    """Le impostazioni personali di Claude Code: `settings.json`."""
    return claude_home() / "settings.json"


def copie_disinstallazione() -> Path:
    """N.61: le copie di sicurezza di `--disinstalla`, fuori dai progetti; `METODO_COPIE_HOME`, se impostata, le sposta (test)."""
    value = os.environ.get("METODO_COPIE_HOME")
    return Path(value).expanduser() if value else Path.home() / ".metodo-disinstallati"


def lucchetto_suite() -> Path:
    """G.53: il file del turno delle suite, uno per PC (vale per tutti i progetti, fuori dalla cartella di Claude)."""
    return Path.home() / ".metodo-suite.lock"
