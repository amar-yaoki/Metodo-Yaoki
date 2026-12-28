"""Il Metodo si disinstalla da un progetto (Metodo Yaoki, punto N.61). Lo chiamano `myaoki.py --disinstalla` e il pannello.

Cosa toglie: le copie generate (nucleo, skill, guardie, hook modello), tutta `.metodo/`, gli hook e i permessi del Metodo in
`.claude/settings*.json`, la riga `@AGENTS.md` del `CLAUDE.md` se il nucleo se ne va, `core.hooksPath` se puntava agli hook
modello, il comando `/myaoki` se nessun altro progetto lo usa. Rimette ciò che c'era prima dell'installazione (`installato.json`).
Cosa non tocca mai: codice, lista ACCETTAZIONE, documenti, storia di Git, e un file generato e poi cambiato a mano (lo elenca).

Sicurezza, nell'ordine: anteprima che non scrive; si ferma se c'è lavoro non committato nei file da togliere, un collegamento che
porta fuori dal progetto o un hook del progetto che chiama le guardie; copia di tutto, riletta, prima di toccare qualcosa; un
errore a metà rimette tutto; un'interruzione (PC spento) si recupera al lancio dopo; `--rimetti` riporta il Metodo dalla copia.

Uso:
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --disinstalla [--conferma] [--memoria=<file,file|tutte>]
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --rimetti
"""
import base64
import hashlib
import json
import os
import re
import subprocess
from datetime import datetime
from pathlib import Path

import gen_agents
import gen_comandi
import impostazioni
import lista_radice
import myaoki
import percorsi
import testi

INSTALLATO = ".metodo/installato.json"  # scritto da --allinea: cosa ha scritto il Metodo e cosa c'era prima
REGISTRO = "registro.json"  # nella cartella della copia di sicurezza
IN_CORSO, FATTO, ANNULLATO, RIMESSO = "in corso", "fatto", "annullato", "rimesso"
SEGNO = re.compile(r"GENERATO da |GENERATED from ")
CHIAMA = re.compile(r"\.metodo\b|_infra/(?:metodo|piano)/")  # una riga che ha bisogno dei file del Metodo
CITA = re.compile(r"Metodo Yaoki|_infra/(?:metodo|piano)/|\.metodo\b|myaoki|ACCETTAZIONE", re.I)
CITA_MEMORIA = re.compile(CITA.pattern + r"|\bRegia\b|modo easy|modalit\S+ severa", re.I)
IMPORTA_NUCLEO = re.compile(r"^\s*@(?:\./|\.\./)?AGENTS\.md\s*$")
CLAUDE_MD = ("CLAUDE.md", "CLAUDE.local.md", ".claude/CLAUDE.md")
SETTINGS = (".claude/settings.json", ".claude/settings.local.json")
CARICATI = (*CLAUDE_MD, "AGENTS.md", *SETTINGS, ".claude/skills/*/SKILL.md", ".claude/commands/**/*.md", ".claude/agents/**/*.md",
            ".claude/rules/**/*.md")


class DisinstallaError(RuntimeError):
    """La disinstallazione non si può fare o non è riuscita: il messaggio dice perché."""


def impronta(data: bytes) -> str:
    """SHA-256 of some bytes."""
    return hashlib.sha256(data).hexdigest()


def _righe_unix(data: bytes) -> bytes:
    """Git on Windows can rewrite the line ends: they are not a change made by hand."""
    return data.replace(b"\r\n", b"\n")


def _git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    """A Git command in the project, output as text."""
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


def hooks_path(repo: Path) -> str | None:
    """`core.hooksPath` of this repository only (not the user's global one), None when it is not set."""
    return _git(repo, "config", "--local", "core.hooksPath").stdout.strip() or None


def imposta_hooks_path(repo: Path, valore: str | None) -> None:
    """Set or remove `core.hooksPath` of this repository."""
    r = _git(repo, "config", "--local", "core.hooksPath", valore) if valore else _git(repo, "config", "--local", "--unset-all", "core.hooksPath")
    if hooks_path(repo) != valore:
        raise OSError(f"git config core.hooksPath: {r.stderr.strip()}")


# ------------------------------------------------------------------ all'installazione: ricordare cosa c'era

def leggi_installato(repo: Path) -> dict:
    """What --allinea recorded; empty for a project installed before N.61 or with a broken file."""
    try:
        data = json.loads((repo / INSTALLATO).read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def prima_di_scrivere(repo: Path, nomi: list[str]) -> dict:
    """The record to write with `registra`: the files of the project the copies are about to replace, and its hooks folder."""
    data = leggi_installato(repo)
    data.setdefault("file", {})
    prima = data.setdefault("prima", {})
    for rel in nomi:
        f = repo / rel
        if rel.startswith(".metodo/") or rel in prima or rel in data["file"] or not f.is_file():
            continue
        if not SEGNO.search(f.read_text(encoding="utf-8", errors="replace")):
            prima[rel] = base64.b64encode(f.read_bytes()).decode("ascii")
    if "hooks_path" not in data:
        attuale = hooks_path(repo)
        if attuale is None or not _ha_hook_modello(_dentro(repo, attuale)):  # hook modello già attivi: il valore di prima non si sa
            data["hooks_path"] = attuale
    return data


def registra(repo: Path, data: dict, scritti: list[str]) -> None:
    """Write the record: the fingerprint of every copy just written, so that a change made by hand can be told apart."""
    for rel in scritti:
        data["file"][rel] = impronta(_righe_unix((repo / rel).read_bytes()))
    f = repo / INSTALLATO
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


# ------------------------------------------------------------------ il piano: cosa si toglie, cosa resta, cosa ferma

def _dentro(repo: Path, rel: str) -> Path:
    """A path of the project, also when it is absolute."""
    return Path(rel) if Path(rel).is_absolute() else repo / rel


def _ha_hook_modello(cartella: Path) -> bool:
    """True when the folder holds at least one model hook of the Metodo."""
    return cartella.is_dir() and any(myaoki.is_generated(f.read_text(encoding="utf-8", errors="replace"))
                                     for f in cartella.iterdir() if f.is_file())


def _nome(repo: Path, f: Path) -> str:
    """The path as the person reads it: relative inside the project, whole outside."""
    return f.relative_to(repo).as_posix() if f.is_relative_to(repo) else f.as_posix()


def _originali(repo: Path) -> dict[str, set[str]]:
    """For each copy the Metodo writes: the fingerprints that mean «as the Metodo wrote it» (both languages, and the record)."""
    out: dict[str, set[str]] = {}
    for lingua in ("it", "en"):
        for rel, testo in myaoki.expected_copies(None, lingua):
            out.setdefault(rel, set()).add(impronta(_righe_unix(testo.encode("utf-8"))))
        for hook, testo in myaoki.hook_models(lingua).items():
            out.setdefault(f"{myaoki.HOOKS_DIR}/{hook}", set()).add(impronta(testo.encode("utf-8")))
    for rel, segno in leggi_installato(repo).get("file", {}).items():
        out.setdefault(rel, set()).add(segno)
    return out


def _senza_metodo(valore):
    """The value of a Claude settings file without the hooks and the permissions that call the scripts of the Metodo."""
    if isinstance(valore, dict):
        out = {}
        for chiave, v in valore.items():
            nuovo = v if chiave == "deny" else _senza_metodo(v)  # un divieto non si toglie mai: allenterebbe la sicurezza
            if nuovo is not None and (nuovo or not v):
                out[chiave] = nuovo
        if CHIAMA.search(str(valore.get("command", ""))) or ("hooks" in valore and "hooks" not in out and valore["hooks"] and set(out) <= {"matcher"}):
            return None
        return out
    if isinstance(valore, list):
        return [n for v in valore if (n := _senza_metodo(v)) is not None and (n or not v)]
    return None if isinstance(valore, str) and CHIAMA.search(valore) else valore


def altri_progetti(repo: Path) -> list[str]:
    """The other projects of this PC that use the Metodo, as far as this copy of the Metodo can see: itself and those inside it."""
    radice = myaoki.ROOT
    out = [] if lista_radice.e_copia(radice) else [radice.name]
    for p in {*gen_agents.repositories(radice), *radice.glob("PJ-*")}:
        stesso = p == repo or p == repo.parent or repo == p.parent
        if p.is_dir() and not stesso and ((p / ".metodo").is_dir() or myaoki.has_list(p)):
            out.append(p.relative_to(radice).as_posix())
    return sorted(out)


def cartelle_memoria(cartelle: list[Path]) -> list[Path]:
    """The memory folders Claude Code keeps for these project folders."""
    nomi = {re.sub(r"[^A-Za-z0-9]", "-", str(c.resolve())) for c in cartelle}
    return [m for n in sorted(nomi) if (m := percorsi.memoria() / n / "memory").is_dir()]


class Piano:
    """What the uninstall would do to one project: nothing is written while it is built."""

    def __init__(self, repo: Path, cartella: Path | None = None, memoria: str = ""):
        self.repo = repo
        self.lingua = myaoki.lingua_di(repo)
        self.op: dict[Path, dict] = {}
        self.resta: list[tuple[str, str]] = []
        self.blocchi: list[str] = []
        self.memoria: list[Path] = []
        self.hooks_prima = hooks_path(repo)
        self.hooks_dopo = self.hooks_prima
        self.git = _git(repo, "rev-parse", "--git-dir").returncode == 0
        self.originali = _originali(repo)
        self._copie()
        self._claude()
        self._hook()
        self._comando()
        self._memoria([repo, cartella or repo], memoria)
        self._ancora_caricati()
        self._controlli()

    def t(self, chiave: str, **valori) -> str:
        """A line of the dictionary in the language of the project."""
        return testi.t(chiave, self.lingua).format(**valori)

    def metti(self, f: Path, nuovo: bytes | None) -> None:
        """One operation: `nuovo` None = remove the file, else its new content."""
        self.op[f] = {"file": f, "vecchio": f.read_bytes(), "nuovo": nuovo}

    def dopo(self, f: Path) -> str | None:
        """The text a file would have afterwards (None = gone)."""
        data = self.op[f]["nuovo"] if f in self.op else f.read_bytes()
        return None if data is None else data.decode("utf-8", errors="replace")

    def _copie(self) -> None:
        """The generated copies and the whole of .metodo/."""
        prima = leggi_installato(self.repo).get("prima", {})
        cartella = self.repo / ".metodo"
        nomi = {*self.originali, *(f.relative_to(self.repo).as_posix() for f in cartella.rglob("*") if f.is_file() or f.is_symlink())}
        for rel in sorted(nomi):
            f = self.repo / rel
            if not f.is_file() and not f.is_symlink():
                continue
            data = f.read_bytes() if f.is_file() else b""
            uguale = impronta(_righe_unix(data)) in self.originali.get(rel, set())
            generato = rel in self.originali and (rel.startswith(".metodo/") or SEGNO.search(data.decode("utf-8", errors="replace")))
            if rel == impostazioni.FILE.as_posix() or uguale or (rel.startswith(".metodo/") and not generato):
                self.op[f] = {"file": f, "vecchio": data, "nuovo": base64.b64decode(prima[rel]) if rel in prima else None}
            elif generato:
                self.resta.append((rel, self.t("script.disinstalla.kept_changed")))

    def _claude(self) -> None:
        """The import of the core in CLAUDE.md, and the hooks and permissions of the Metodo in the Claude settings."""
        nucleo = self.repo / "AGENTS.md"
        via = nucleo in self.op and self.op[nucleo]["nuovo"] is None
        for rel in CLAUDE_MD if via else ():
            f = self.repo / rel
            if f.is_file():
                righe = f.read_bytes().splitlines(keepends=True)
                tenute = [r for r in righe if not IMPORTA_NUCLEO.match(r.decode("utf-8", errors="replace"))]
                if len(tenute) < len(righe):
                    testo = b"".join(tenute)
                    self.metti(f, testo if testo.strip() else None)
        for rel in SETTINGS:
            f = self.repo / rel
            if not f.is_file() or not CHIAMA.search(testo := f.read_text(encoding="utf-8", errors="replace")):
                continue
            try:
                valori = json.loads(testo)
            except ValueError:
                self.resta.append((rel, self.t("script.disinstalla.kept_bad_json")))
                continue
            nuovo = _senza_metodo(valori)
            if nuovo != valori:
                rientro = m.group(1) if (m := re.search(r"\n([ \t]+)\"", testo)) else None
                fine = "\n" if testo.endswith("\n") else ""
                self.metti(f, (json.dumps(nuovo, ensure_ascii=False, indent=rientro) + fine).encode("utf-8") if nuovo else None)

    def _hook(self) -> None:
        """core.hooksPath back to the value of before; the hooks that stay active must not need the Metodo."""
        if not self.git:
            return
        fissi = self._cartella_hook(None)
        for f in sorted(fissi.iterdir()) if fissi.is_dir() else []:  # i modelli copiati a mano in .git/hooks
            if f.is_file() and impronta(_righe_unix(f.read_bytes())) in self.originali.get(f"{myaoki.HOOKS_DIR}/{f.name}", set()):
                self.metti(f, None)
        if self.hooks_prima and _ha_hook_modello(d := self._cartella_hook(self.hooks_prima)):
            miei = [f for f in d.iterdir() if f.is_file() and (testo := self.dopo(f)) is not None and not myaoki.is_generated(testo)]
            if not miei:
                self.hooks_dopo = leggi_installato(self.repo).get("hooks_path")
        attivi = self._cartella_hook(self.hooks_dopo)
        for f in sorted(attivi.iterdir()) if attivi.is_dir() else []:
            testo = self.dopo(f) if f.is_file() and f.suffix != ".sample" else None
            for n, riga in enumerate((testo or "").splitlines(), 1):
                if CHIAMA.search(riga) and not riga.lstrip().startswith("#"):
                    self.blocchi.append(self.t("script.disinstalla.block_hook", file=f"{_nome(self.repo, f)}:{n}", riga=riga.strip()))

    def _cartella_hook(self, valore: str | None) -> Path:
        """The folder Git would run the hooks from with this value of core.hooksPath."""
        if valore:
            return _dentro(self.repo, valore)
        comune = _git(self.repo, "rev-parse", "--git-common-dir").stdout.strip()
        return _dentro(self.repo, comune) / "hooks"

    def _comando(self) -> None:
        """The commands installed for the user (/myaoki): only when no other project uses them."""
        for s in gen_comandi.status(percorsi.comandi()):
            f = percorsi.comandi() / f"{s['comando']}.md"
            if s["stato"] == "mancante":
                continue
            if altri := altri_progetti(self.repo):
                self.resta.append((f"/{s['comando']}", self.t("script.disinstalla.kept_command", progetti=", ".join(altri))))
            elif s["stato"] == "fresca":
                self.metti(f, None)
            else:
                self.resta.append((f.as_posix(), self.t("script.disinstalla.kept_changed")))

    def _memoria(self, cartelle: list[Path], scelta: str) -> None:
        """The rules of the Metodo saved in the AI's memory: listed always, removed only the ones the person names."""
        for m in cartelle_memoria(cartelle):
            self.memoria += [f for f in sorted(m.glob("*.md")) if f.name != "MEMORY.md" and CITA_MEMORIA.search(f.read_text(encoding="utf-8", errors="replace"))]
        nomi = [n.strip() for n in scelta.split(",") if n.strip()]
        if nomi == ["tutte"] or nomi == ["all"]:
            nomi = [f.name for f in self.memoria]
        for n in nomi:
            if n not in [f.name for f in self.memoria]:
                self.blocchi.append(self.t("script.disinstalla.block_memory", nome=n))
        for f in [f for f in self.memoria if f.name in nomi]:
            self.metti(f, None)
            indice = f.with_name("MEMORY.md")
            if indice.is_file():
                attuale = self.op[indice]["nuovo"] if indice in self.op else indice.read_bytes()
                righe = [r for r in attuale.splitlines(keepends=True) if f"]({f.name})".encode() not in r]
                self.metti(indice, b"".join(righe))

    def _ancora_caricati(self) -> None:
        """What an AI would still load and still names the Metodo: said, never touched."""
        gia = {rel for rel, _ in self.resta}
        qui = {f for modello in CARICATI for f in self.repo.glob(modello) if f.is_file()}
        sopra = {p / n for p in self.repo.parents for n in ("CLAUDE.md", "CLAUDE.local.md", "AGENTS.md")} | {percorsi.claude_home() / "CLAUDE.md"}
        for f in [*sorted(qui), *sorted(f for f in sopra if f.is_file())]:
            nome = _nome(self.repo, f)
            righe = [str(n) for n, r in enumerate((self.dopo(f) or "").splitlines(), 1) if CITA.search(r)]
            if righe and nome not in gia:
                self.resta.append((nome, self.t("script.disinstalla.kept_loaded" if f in qui else "script.disinstalla.kept_above", righe=", ".join(righe[:5]))))

    def _controlli(self) -> None:
        """What stops everything: links that lead outside, and work that is not in Git yet."""
        radice = self.repo.resolve()
        mie = {f: o for f, o in self.op.items() if f.is_relative_to(self.repo) and ".git" not in f.relative_to(self.repo).parts}
        for f in mie:
            if f.is_symlink() or not f.resolve().is_relative_to(radice):
                self.blocchi.append(self.t("script.disinstalla.block_link", file=_nome(self.repo, f)))
        if not self.git or not mie:
            return
        nomi = sorted({".metodo" if n.startswith(".metodo/") else n for n in (_nome(self.repo, f) for f in mie)})
        r = _git(self.repo, "-c", "core.quotePath=false", "status", "--porcelain", "-z", "--no-renames", "--untracked-files=all", "--", *nomi)
        if r.returncode:
            self.blocchi.append(self.t("script.disinstalla.block_git", errore=r.stderr.strip()))
            return
        cima = Path(_git(self.repo, "rev-parse", "--show-toplevel").stdout.strip()).resolve()
        per_nome = {(radice / f.relative_to(self.repo)): o for f, o in mie.items()}
        for voce in filter(None, r.stdout.split("\0")):
            stato, o = voce[:2], per_nome.get(cima / voce[3:])
            if o is None or (stato == "??" and o["file"].parent.name == "__pycache__"):  # la cache che Python scrive da sé quando partono gli hook
                continue
            rel = _nome(self.repo, o["file"])
            # mai committato: si toglie solo ciò che ha scritto il Metodo; il lavoro di una persona ferma tutto
            scritto = rel in (INSTALLATO, impostazioni.FILE.as_posix()) or impronta(_righe_unix(o["vecchio"])) in self.originali.get(rel, set())
            if not (stato in ("??", "A ") and scritto):
                self.blocchi.append(self.t("script.disinstalla.block_uncommitted", file=rel))


# ------------------------------------------------------------------ copia di sicurezza, esecuzione, ritorno

def esegui(op: dict) -> None:
    """One operation on one file, only if the file is still the one of the plan."""
    f = op["file"]
    if f.read_bytes() != op["vecchio"]:
        raise OSError(f"{f.name}: changed meanwhile")
    if op["nuovo"] is None:
        f.unlink()
    else:
        _scrivi(f, op["nuovo"])


def _scrivi(f: Path, data: bytes, modo: int | None = None) -> None:
    """Write a file whole or not at all (a temporary file next to it, then the swap), keeping its permissions."""
    f.parent.mkdir(parents=True, exist_ok=True)
    modo = f.stat().st_mode if modo is None and f.exists() else modo
    provvisorio = f.with_name(f.name + ".metodo-tmp")
    try:
        provvisorio.write_bytes(data)
        if modo is not None:
            provvisorio.chmod(modo)
        os.replace(provvisorio, f)
    finally:
        provvisorio.unlink(missing_ok=True)


def _salva_registro(copia: Path, registro: dict) -> None:
    """The register of a backup, written whole or not at all."""
    _scrivi(copia / REGISTRO, (json.dumps(registro, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))


def copie(repo: Path, stato: str) -> list[tuple[Path, dict]]:
    """The backups of this project in a given state, the newest first."""
    out = []
    base = percorsi.copie_disinstallazione()
    for f in base.glob(f"*/{REGISTRO}") if base.is_dir() else []:
        try:
            registro = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if registro.get("progetto") == str(repo.resolve()) and registro.get("stato") == stato:
            out.append((f.parent, registro))
    return sorted(out, key=lambda c: c[1]["quando"], reverse=True)


def copia_di_sicurezza(piano: Piano) -> tuple[Path, dict]:
    """Copy everything that is about to be removed or changed outside the project, and read it back."""
    quando = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    copia = percorsi.copie_disinstallazione() / f"{myaoki.project_name(piano.repo)}-{quando}"
    copia.mkdir(parents=True)
    voci = []
    for n, op in enumerate(piano.op.values()):
        f = op["file"]
        salvato = copia / f"{n:04d}"
        salvato.write_bytes(op["vecchio"])
        if salvato.read_bytes() != op["vecchio"]:
            raise OSError(f"{f.name}: backup not readable")
        voci.append({"percorso": str(f), "copia": salvato.name, "impronta": impronta(op["vecchio"]), "modo": f.stat().st_mode & 0o777,
                     "dopo": None if op["nuovo"] is None else impronta(op["nuovo"])})
    registro = {"progetto": str(piano.repo.resolve()), "quando": quando, "stato": IN_CORSO, "lingua": piano.lingua, "file": voci,
                "hooks_path": {"prima": piano.hooks_prima, "dopo": piano.hooks_dopo}}
    _salva_registro(copia, registro)
    return copia, registro


def conflitti(repo: Path, registro: dict) -> list[str]:
    """The files changed by someone after the uninstall: putting back the backup would overwrite that work."""
    out = []
    for v in registro["file"]:
        f = Path(v["percorso"])
        ora = impronta(f.read_bytes()) if f.is_file() else None
        if ora not in (v["impronta"], v["dopo"]):
            out.append(_nome(repo, f))
    if hooks_path(repo) not in (registro["hooks_path"]["prima"], registro["hooks_path"]["dopo"]):
        out.append("core.hooksPath")
    return out


def ripristina(repo: Path, copia: Path, registro: dict) -> list[str]:
    """Put back every file of the backup and core.hooksPath; the errors, one line each (empty = all back)."""
    errori = []
    for v in registro["file"]:
        f = Path(v["percorso"])
        try:
            data = (copia / v["copia"]).read_bytes()
            if impronta(data) != v["impronta"]:
                raise OSError("backup damaged")
            if not f.is_file() or f.read_bytes() != data:
                _scrivi(f, data, v["modo"])
        except OSError as exc:
            errori.append(f"{_nome(repo, f)}: {exc}")
    try:
        if hooks_path(repo) != registro["hooks_path"]["prima"]:
            imposta_hooks_path(repo, registro["hooks_path"]["prima"])
    except OSError as exc:
        errori.append(str(exc))
    return errori


def _togli_cartelle_vuote(repo: Path, tolti: list[Path]) -> None:
    """The folders left empty by the uninstall, never the project itself nor a folder with something inside."""
    cartelle = {p for f in tolti if f.is_relative_to(repo) for p in f.parents if p != repo and p.is_relative_to(repo)}
    cartelle |= {d for d in (repo / ".metodo").rglob("*") if d.is_dir()}
    for d in sorted(cartelle, key=lambda p: len(p.parts), reverse=True):
        if ".git" not in d.relative_to(repo).parts:
            try:
                d.rmdir()
            except OSError:
                pass  # non vuota: c'è altro, resta


def togli(piano: Piano) -> Path:
    """Do it: backup, then hooks path, then files; any fault puts everything back. Returns the folder of the backup."""
    copia = None
    try:
        copia, registro = copia_di_sicurezza(piano)
    except OSError as exc:
        raise DisinstallaError(piano.t("script.disinstalla.backup_failed", errore=exc)) from exc
    try:
        if piano.hooks_dopo != piano.hooks_prima:
            imposta_hooks_path(piano.repo, piano.hooks_dopo)
        for op in piano.op.values():
            esegui(op)
        _salva_registro(copia, {**registro, "stato": FATTO})
    except BaseException as exc:
        errori = ripristina(piano.repo, copia, registro)
        if errori:
            raise DisinstallaError(piano.t("script.disinstalla.rollback_failed", errore=exc, copia=copia.as_posix(), elenco="; ".join(errori))) from exc
        _salva_registro(copia, {**registro, "stato": ANNULLATO})
        raise DisinstallaError(piano.t("script.disinstalla.rolled_back", errore=exc)) from exc
    _togli_cartelle_vuote(piano.repo, [o["file"] for o in piano.op.values() if o["nuovo"] is None])
    return copia


def _rimetti(repo: Path, copia: Path, registro: dict) -> None:
    """Put back one backup; DisinstallaError when someone worked on those files meanwhile or a file cannot be written."""
    lingua = registro.get("lingua", "en")
    if elenco := conflitti(repo, registro):
        raise DisinstallaError(testi.t("script.disinstalla.conflict", lingua).format(elenco=", ".join(elenco), copia=copia.as_posix()))
    if errori := ripristina(repo, copia, registro):
        raise DisinstallaError(testi.t("script.disinstalla.restore_failed", lingua).format(elenco="; ".join(errori), copia=copia.as_posix()))
    _salva_registro(copia, {**registro, "stato": RIMESSO})


# ------------------------------------------------------------------ quello che si legge

def mostra(piano: Piano) -> None:
    """The plan in plain words: what goes, what changes, what stays, what stops it."""
    via = [f for f, o in piano.op.items() if o["nuovo"] is None]
    cambia = [f for f in piano.op if f not in via]
    for titolo, elenco in (("script.disinstalla.removes", via), ("script.disinstalla.changes", cambia)):
        if elenco:
            print(piano.t(titolo, n=len(elenco)))
            for f in elenco:
                print(f"  · {_nome(piano.repo, f)}")
    if piano.hooks_prima != piano.hooks_dopo:
        print(piano.t("script.disinstalla.hooks_path", prima=piano.hooks_prima, dopo=piano.hooks_dopo or piano.t("script.disinstalla.not_set")))
    print(piano.t("script.disinstalla.stays"))
    basi = [piano.repo, piano.repo.parent] if piano.repo.name == "app" else [piano.repo]
    liste = [_nome(piano.repo, f) for b in basi for d in myaoki.LIST_DIRS for f in sorted((b / d).glob("ACCETTAZIONE-*.md"))]
    for nome, motivo in [*((n, piano.t("script.disinstalla.kept_list")) for n in liste), *piano.resta]:
        print(f"  · {nome} — {motivo}")
    restano = [f for f in piano.memoria if f not in piano.op]
    if restano:
        print(piano.t("script.disinstalla.memory"))
        for f in restano:
            print(f"  · {f.name}")
    for b in piano.blocchi:
        print(f"✗ {b}")


def main(repo: Path, cartella: Path, conferma: bool, memoria: str = "") -> int:
    """`--disinstalla`: show; with --conferma do it. 0 = done or nothing to do, 1 = stopped or put back as it was."""
    lingua = myaoki.lingua_di(repo)
    if myaoki.is_metodo_root(repo):
        print(testi.t("script.disinstalla.root", lingua))
        return 1
    try:
        for copia, registro in copie(repo, IN_CORSO):  # il lancio di prima si è interrotto: si riparte da un progetto intero
            if not conferma:
                print(testi.t("script.disinstalla.interrupted", registro.get("lingua", lingua)).format(copia=copia.as_posix()))
                return 1
            _rimetti(repo, copia, registro)
        piano = Piano(repo, cartella, memoria)
        if not piano.op and piano.hooks_dopo == piano.hooks_prima and not piano.blocchi:
            print(piano.t("script.disinstalla.nothing"))
            if piano.resta or piano.memoria:
                mostra(piano)
            return 0
        mostra(piano)
        if piano.blocchi:
            print(piano.t("script.disinstalla.stopped"))
            return 1
        if not conferma:
            print(piano.t("script.disinstalla.dry"))
            return 0
        copia = togli(piano)
    except (DisinstallaError, OSError) as exc:
        print(f"✗ {exc}")
        return 1
    print(piano.t("script.disinstalla.done", n=len(piano.op), copia=copia.as_posix()))
    return 0


def rimetti(repo: Path) -> int:
    """`--rimetti`: the newest backup of this project goes back in its place."""
    trovate = sorted([*copie(repo, FATTO), *copie(repo, IN_CORSO)], key=lambda c: c[1]["quando"], reverse=True)
    if not trovate:
        print(testi.t("script.disinstalla.no_backup", myaoki.lingua_di(repo)).format(cartella=percorsi.copie_disinstallazione().as_posix()))
        return 1
    copia, registro = trovate[0]
    try:
        _rimetti(repo, copia, registro)
    except (DisinstallaError, OSError) as exc:
        print(f"✗ {exc}")
        return 1
    print(testi.t("script.disinstalla.restored", registro.get("lingua", "en")).format(n=len(registro["file"]), copia=copia.as_posix()))
    return 0
