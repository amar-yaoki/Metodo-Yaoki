"""Avvio e allineamento di un progetto con il Metodo (Metodo Yaoki R04, punto N.15). Vale per qualsiasi IA o persona.

`/myaoki` di Claude è solo la scorciatoia che chiama questo script: la logica sta qui, non in un comando di una IA.
Niente server: le scelte si fanno in sessione e si salvano in `.metodo/impostazioni.json` (N.14); ogni sessione lo rilegge.

Tre casi, sempre in sola lettura salvo i due gesti espliciti del pilota:
  · Metodo assente (nessuna lista ACCETTAZIONE e nessuna cartella .metodo/): dice cosa manca e propone le impostazioni;
    scrive solo con --imposta (ok del pilota), e scrive solo il file di impostazioni.
  · Metodo presente e allineato: mostra il Piano con le impostazioni.
  · Metodo presente e indietro: elenca le copie del Metodo vecchie o mancanti (nucleo, skill, kernel, tipo di giro) e le
    regole approvate che il repository non applica (G.23), poi chiede «allineo o lascio così».
    --allinea mostra cosa cambierebbe; --allinea --conferma scrive solo le copie del Metodo di quel repository
    (il commit lo fa chi tiene quel repository). Il repository del Metodo non si allinea a se stesso.

N.18, impostazioni in --allinea: se `.metodo/impostazioni.json` manca, --allinea lo elenca tra le cose che scriverebbe e
  --allinea --conferma lo scrive con i valori predefiniti; se c'è già, non lo tocca mai, nemmeno con valori diversi dai predefiniti.

N.19 parte 3, `--applica`: la pagella regola per regola. Per ognuna delle regole del registro (`registro_regole.json`)
  ✓ / ✗ con il motivo, o «–» se nessuno script può controllarla su quel progetto (gruppo a parte, mai un ✓ finto):
    progetto → regole_progetti.py · pilota → .metodo/checklist.json · revisione → .metodo/revisioni.json (30 giorni)
    macchina → solo se un controllo gira sul progetto (hook del Metodo attivi, copie fresche); le «definizione» solo nel conteggio.
  I ✗ diventano poche righe della lista in stato «da approvare»: una per le firme del pilota, una per le revisioni, una per ogni
  controllo mancante (più regole con lo stesso controllo = una riga); con --scrivi la salva in `_docs/proposte/APPLICA-<nome>-<gg_mm_aaaa>.md`
  del Metodo. Non tocca MAI la lista né i file del progetto. Codice 1 se c'è almeno un ✗.

N.19 parte 6, guardie nei progetti: `--allinea --conferma` copia in `.metodo/` anche le guardie (guardia, guardia_prove, guardia_stati,
  guardia_cartella, non_peggiorare e ciò che serve loro: gen_piano, misura_aree, guardia.json, stati-*.txt, secret-patterns.txt), con
  l'intestazione «GENERATO … NON MODIFICARE», e i due hook modello `deploy/hooks/pre-commit` e `commit-msg` che le chiamano, ma solo per
  gli hook che il progetto non ha già: i suoi non si toccano, lo script dice cosa aggiungere. In `--applica` una regola «macchina» da hook
  è ✓ solo se la copia è fresca, l'hook è installato (core.hooksPath o .git/hooks) e un commit sbagliato in una copia temporanea viene
  bloccato davvero (un commento col nome della guardia non basta). Una regola già nominata in una riga della lista del progetto non si
  ripropone: ✗ «già in lista: <ID>».

N.23: la pagella di --applica dice in testa se la cartella è indietro rispetto al ramo remoto: aggiorna i riferimenti con
  `git fetch` (al massimo 20 secondi), conta i commit `HEAD..@{u}` e mette il risultato in `indietro`; se il fetch non riesce
  usa l'ultimo stato noto e lo dice, se non c'è un ramo remoto dice che non ha controllato e perché. Anche il JSON ha `indietro`.

Uso (dalla radice del Metodo o da ovunque):
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> [--imposta chiave=valore …] [--allinea [--conferma]] [--json]
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --applica [--scrivi] [--json]
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --pannello      (N.16: le stesse cose in una pagina locale, solo 127.0.0.1)
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --disinstalla [--conferma] [--memoria=<file,file|tutte>]   (N.61: toglie il Metodo)
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella> --rimetti       (N.61: lo rimette dall'ultima copia di sicurezza)
    chiavi: pilota progetto metafore risposte manuale lingua tetto_spesa_eur_mese consigli_risparmio ia_economica grande aree.<nome>
    codice 0; 1 impostazioni non valide o allineamento impossibile; 2 cartella inesistente
"""
HELP_EN = """Start and align a project with the Metodo (Metodo Yaoki R04, point N.15). It works for any AI or person.

`/myaoki` in Claude is only the shortcut that calls this script: the logic lives here, not in an AI command.
No server: the choices are made in the session and saved in `.metodo/impostazioni.json` (N.14); every session reads it again.

Three cases, always read-only except the two explicit gestures of the pilot:
  · Metodo absent (no ACCEPTANCE list and no .metodo/ folder): it says what is missing and proposes the settings;
    it writes only with --imposta (the pilot's ok), and it writes only the settings file.
  · Metodo present and aligned: it shows the Plan with the settings.
  · Metodo present and behind: it lists the old or missing copies of the Metodo (nucleus, skills, kernel, round type) and the
    approved rules the repository does not apply (G.23), then asks «align or leave it».
    --allinea shows what would change; --allinea --conferma writes only the copies of the Metodo of that repository
    (whoever keeps that repository makes the commit). The repository of the Metodo does not align to itself.

N.18, settings in --allinea: if `.metodo/impostazioni.json` is missing, --allinea lists it among the things it would write and
  --allinea --conferma writes it with the default values; if it is already there, it never touches it, even with values other than the defaults.

N.19 part 3, `--applica`: the report card rule by rule. For each rule of the registry (`registro_regole.json`)
  ✓ / ✗ with the reason, or «–» if no script can check it on that project (separate group, never a fake ✓):
    project → regole_progetti.py · pilot → .metodo/checklist.json · review → .metodo/revisioni.json (30 days)
    machine → only if a check runs on the project (Metodo hooks active, fresh copies); «definition» only in the count.
  The ✗ become a few rows of the list in state «da approvare»: one for the pilot signatures, one for the reviews, one for each
  missing check (more rules with the same check = one row); with --scrivi it saves them in `_docs/proposte/APPLICA-<name>-<dd_mm_yyyy>.md`
  of the Metodo. It NEVER touches the list or the project files. Exit code 1 if there is at least one ✗.

N.19 part 6, guards in the projects: `--allinea --conferma` copies into `.metodo/` also the guards (guardia, guardia_prove, guardia_stati,
  guardia_cartella, non_peggiorare and what they need: gen_piano, misura_aree, guardia.json, stati-*.txt, secret-patterns.txt), with
  the header «GENERATO … NON MODIFICARE», and the two model hooks `deploy/hooks/pre-commit` and `commit-msg` that call them, but only for
  the hooks the project does not already have: its own are not touched, the script says what to add. In `--applica` a «machine» rule from a hook
  is ✓ only if the copy is fresh, the hook is installed (core.hooksPath or .git/hooks) and a wrong commit in a temporary copy is
  really blocked (a comment with the guard name is not enough). A rule already named in a row of the project list is not
  proposed again: ✗ «already in the list: <ID>».

N.23: the report card of --applica says at the top whether the folder is behind the remote branch: it updates the references with
  `git fetch` (at most 20 seconds), counts the commits `HEAD..@{u}` and puts the result in `indietro`; if the fetch fails
  it uses the last known state and says so, if there is no remote branch it says it did not check and why. The JSON has `indietro` too.

Usage (from the root of the Metodo or from anywhere):
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <folder> [--imposta key=value …] [--allinea [--conferma]] [--json]
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <folder> --applica [--scrivi] [--json]
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <folder> --pannello      (N.16: the same things in a local page, only 127.0.0.1)
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <folder> --disinstalla [--conferma] [--memoria=<file,file|all>]   (N.61: removes the Metodo)
    sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <folder> --rimetti       (N.61: puts it back from the last backup)
    keys: pilota progetto metafore risposte manuale lingua tetto_spesa_eur_mese consigli_risparmio ia_economica grande aree.<nome>
    exit code 0; 1 invalid settings or impossible alignment; 2 folder does not exist
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import avanzamento  # noqa: E402
import controlla_checklist  # noqa: E402
import controlla_kernel  # noqa: E402
import controlla_regole  # noqa: E402
import controlla_revisioni  # noqa: E402
import copie_pulite  # noqa: E402
import esporta_metodo  # noqa: E402
import gen_agents  # noqa: E402
import gen_skill  # noqa: E402
import guardia_cartella  # noqa: E402
import impostazioni  # noqa: E402
import lista_radice  # noqa: E402
import minuti_actions  # noqa: E402
import non_copiare  # noqa: E402
import pezzi_comuni  # noqa: E402
import regole_progetti  # noqa: E402
import stato_ci  # noqa: E402
import testi  # noqa: E402
import tipo_giro  # noqa: E402

LIST_DIRS = ("docs/internal", "docs", "_docs", ".")
PROPOSALS_ROOT = ROOT  # where --applica --scrivi writes: always the repository of the Metodo
SCRIPT_COPIES = (("controlla_kernel.py", controlla_kernel.COPY, controlla_kernel.HEADER),
                 ("tipo_giro.py", tipo_giro.COPY, tipo_giro.HEADER),
                 ("non_copiare.py", non_copiare.COPY, non_copiare.HEADER),
                 ("pezzi_comuni.py", pezzi_comuni.COPY, pezzi_comuni.HEADER))


is_metodo_root = regole_progetti.is_metodo_root  # the root of a checkout of the Metodo (N.58: the report card reads it too)


def find_repo(folder: Path) -> Path:
    """The repository the Metodo copies belong to: nearest .git upwards; for a project folder of the Metodo, its own app/ repository
    (or the project folder itself when it has none: it reads the nucleus of the root); a project folder outside the Metodo: its app/
    repository when it has one; else the folder itself."""
    for p in [folder, *folder.parents]:
        if (p / ".git").exists():
            if p != folder and is_metodo_root(p):
                return folder / "app" if (folder / "app" / ".git").exists() else folder
            return p
    return folder / "app" if (folder / "app" / ".git").exists() else folder


def find_list(repo: Path) -> Path | None:
    """The lista ACCETTAZIONE of the repository, the last by name (an app/ repository: also in its project folder, docs/internal)."""
    bases = [repo, repo.parent] if repo.name == "app" else [repo]
    return next((sorted(found)[-1] for b in bases for d in LIST_DIRS if (found := list((b / d).glob("ACCETTAZIONE-*.md")))), None)


def has_list(repo: Path) -> bool:
    """True when the repository has a lista ACCETTAZIONE."""
    return find_list(repo) is not None


def read(f: Path) -> str:
    """File text with unix line ends."""
    return f.read_text(encoding="utf-8").replace("\r\n", "\n")


# N.19 parte 6: the guards of the Metodo copied into .metodo/ of a project, with what they need to run alone (no root of the Metodo)
GUARD_SCRIPTS = (("guardia.py", HERE), ("guardia_prove.py", HERE), ("guardia_stati.py", HERE), ("guardia_cartella.py", HERE),
                 ("non_peggiorare.py", HERE), ("misura_aree.py", HERE), ("gen_piano.py", ROOT / "_infra" / "piano"),
                 ("testi.py", HERE),  # N.32: gen_piano.py takes its words from the single dictionary
                 ("originali.py", HERE),  # R.5: testi.messaggio asks it the language of the project
                 ("impostazioni.py", HERE),  # N.35: gen_piano.py reads the pilot's name (the signature) from the settings
                 ("obiettivo.py", HERE),  # G.49: guardia_stati.py and gen_piano.py read the Obiettivo 8+ table with it
                 ("avanzamento.py", HERE))  # misura_aree.py imports it (N.28): without it G.15 never blocked
TEXTS_COPY = "stile/testi.json"  # N.32: the dictionary that testi.py reads, copied as it is (JSON has no header)
GUARD_TEXTS = (("stati-patterns.txt", True), ("stati-eccezioni.txt", True), ("secret-patterns.txt", False))  # (name in .githooks/, header ok)
GUARD_JSON = "guardia.json"
GENERATED_MARK = "GENERATO da _infra/metodo/myaoki.py"
GENERATED_MARKS = {"it": GENERATED_MARK, "en": "GENERATED from _infra/metodo/myaoki.py"}  # R.5: the model hooks speak the language of the project
HOOKS_DIR = "deploy/hooks"
# what each guard needs in .metodo/ to run (the first is the guard itself)
GUARD_NEEDS = {
    "guardia": ["guardia.py", GUARD_JSON],
    "guardia_prove": ["guardia_prove.py", "guardia.py", "gen_piano.py", "testi.py", "originali.py", "impostazioni.py", TEXTS_COPY, GUARD_JSON],
    "guardia_stati": ["guardia_stati.py", "guardia.py", "gen_piano.py", "obiettivo.py", "testi.py", "originali.py", "impostazioni.py", TEXTS_COPY, GUARD_JSON,
                      "stati-patterns.txt", "stati-eccezioni.txt"],
    "guardia_cartella": ["guardia_cartella.py", "guardia.py", GUARD_JSON],
    "secret-patterns": ["secret-patterns.txt"],
}
# the calls a hook of the project needs: (hook, text to find in it, what to add: a key of the dictionary or the call as it is)
HOOK_CALLS = {
    "pre-commit": [("secret-patterns.txt", "script.myaoki.hook_call_secrets"),
                   ("guardia_prove.py", "\"$PY\" .metodo/guardia_prove.py"),
                   ("guardia_stati.py", "\"$PY\" .metodo/guardia_stati.py"),
                   ("guardia_cartella.py", "\"$PY\" .metodo/guardia_cartella.py"),
                   ("non_peggiorare.py", "script.myaoki.hook_call_thresholds"),
                   ("pezzi_comuni.py", "\"$PY\" .metodo/pezzi_comuni.py --commit")],
    "commit-msg": [("guardia.py", '"$PY" .metodo/guardia.py "$1"'),
                   ("controlla_kernel.py", '"$PY" .metodo/controlla_kernel.py "$1"')],
}
HOOK_MODEL_HEAD = ("#!/bin/bash\n# @mark@ @hook_head_1@\n"
                   "# @hook_head_2@\n"
                   "# @hook_head_3@\n"
                   'TOP="$(git rev-parse --show-toplevel)"\n'
                   'PY="$(command -v py || command -v python3 || command -v python)"; PY="${PY:-py}"\n'
                   'M="$TOP/.metodo"\n')
HOOK_MODEL_LOOP = """for check in {checks}; do
  [ -f "$M/$check" ] || continue
  "$PY" "$M/$check"{arg}
  code=$?
  [ $code -eq 0 ] && continue
  [ $code -eq 3 ] && {blocked}
  mkdir -p "$M/log"
  printf '%s\\tguasto\\t%s\\t@hook_log@\\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$check" "$code" >> "$M/log/guardia.log"
  echo "@hook_broken@" >&2
done
"""
HOOK_MODEL_SECRETS = """# @hook_secrets@
found=0
# @hook_secrets_fast@
clean() {
  git diff --cached --name-only -z --diff-filter=ACM | tr '\\0' '\\n' | sed 's/^/:/' | git cat-file --batch 2>/dev/null \\
    | grep -aEc -f "$M/secret-patterns.txt" -e '^:.* missing$' >/dev/null
  [ "${PIPESTATUS[*]}" = "0 0 0 0 1" ]
}
if ! clean; then
  while IFS= read -r -d '' f; do
    if git show ":$f" 2>/dev/null | grep -IEq -f "$M/secret-patterns.txt"; then
      echo "@secret_found@" >&2
      found=1
    fi
  done < <(git diff --cached --name-only -z --diff-filter=ACM)
fi
if [ $found -ne 0 ]; then
  echo "@secret_blocked@" >&2
  exit 1
fi
"""
HOOK_MODEL_SOGLIE = """# @hook_thresholds@
if [ -f "$M/soglie.json" ]; then
  "$PY" "$M/non_peggiorare.py" "$TOP"
  [ $? -eq 3 ] && exit 1
fi
exit 0
"""


def guard_header(source: str) -> str:
    """The «generated copy, do not edit» header of a copy of a guard."""
    return f"# GENERATO da {source} con myaoki.py --allinea --conferma — NON MODIFICARE:\n# si cambia l'originale e si rigenera (Metodo Yaoki, N.19).\n"


def _hook_phrases(lingua: str) -> dict[str, str]:
    """R.5: `@name@` of the model hooks -> the phrase in the language, written into the hook (a project has no `frasi.sh`)."""
    out = {"mark": GENERATED_MARKS["en" if lingua == "en" else "it"]}
    for key, fields in (("script.myaoki.hook_head_1", {}), ("script.myaoki.hook_head_2", {}), ("script.myaoki.hook_head_3", {}),
                        ("script.myaoki.hook_secrets", {}), ("script.myaoki.hook_secrets_fast", {}), ("script.myaoki.hook_thresholds", {}), ("script.myaoki.hook_log", {"code": "%s"}),
                        ("script.myaoki.hook_broken", {"what": "$check", "code": "$code"}),
                        ("script.hooks.secret_found", {"file": "$f"}), ("script.hooks.secret_blocked", {})):
        out[key.rsplit(".", 1)[1]] = testi.t(key, lingua).format(**fields)
    return out


def hook_models(lingua: str = "it") -> dict[str, str]:
    """hook name -> text of the model hook (pre-commit and commit-msg) that calls the copies of the guards, in the language."""
    pre = (HOOK_MODEL_HEAD + HOOK_MODEL_SECRETS + HOOK_MODEL_LOOP.format(checks="guardia_prove.py guardia_stati.py guardia_cartella.py", arg="", blocked="exit 1")
           + HOOK_MODEL_LOOP.format(checks="pezzi_comuni.py", arg=" --commit", blocked="exit 1")  # K.3
           + HOOK_MODEL_SOGLIE)
    msg = HOOK_MODEL_HEAD + "blocked=0\n" + HOOK_MODEL_LOOP.format(checks="guardia.py controlla_kernel.py", arg=' "$1"', blocked="{ blocked=1; continue; }") + "exit $blocked\n"
    phrases = _hook_phrases(lingua)
    return {hook: re.sub(r"@(\w+)@", lambda m: phrases[m.group(1)], text) for hook, text in (("pre-commit", pre), ("commit-msg", msg))}


def guard_copies() -> list[tuple[str, str]]:
    """(relative path, content) of the guard copies a project repository should have in .metodo/."""
    out = []
    for name, folder in GUARD_SCRIPTS:
        src = (folder / name).relative_to(ROOT).as_posix()
        out.append((f".metodo/{name}", guard_header(src) + (folder / name).read_text(encoding="utf-8")))
    for name, header in GUARD_TEXTS:
        text = (ROOT / ".githooks" / name).read_text(encoding="utf-8")
        out.append((f".metodo/{name}", guard_header(f".githooks/{name}") + text if header else text))
    out.append((f".metodo/{TEXTS_COPY}", (HERE / TEXTS_COPY).read_text(encoding="utf-8")))
    conf = json.loads((HERE / GUARD_JSON).read_text(encoding="utf-8"))
    conf = {"generato": f"{GENERATED_MARK} con --allinea --conferma — NON MODIFICARE: si cambia _infra/metodo/{GUARD_JSON} e si rigenera",
            **{k: v for k, v in conf.items() if k in ("blocco_dal", "cartella_blocco_dal")},
            "suite_blocco_dal": conf["suite_blocco_dal_progetti"]}  # G.34: the projects had 14 days of notice (pilot 28/12)
    out.append((f".metodo/{GUARD_JSON}", json.dumps(conf, ensure_ascii=False, indent=2) + "\n"))
    return out


def is_generated(text: str) -> bool:
    """True when the text carries the mark of myaoki.py, in either language."""
    return any(mark in text for mark in GENERATED_MARKS.values())


def own_hook(repo: Path, hook: str) -> Path | None:
    """The hook of the project itself (not the generated model): in deploy/hooks, .githooks or the folder git runs hooks from."""
    for d in (repo / HOOKS_DIR, repo / ".githooks", installed_hooks_dir(repo)):
        f = d / hook
        if f.is_file() and not is_generated(f.read_text(encoding="utf-8", errors="replace")):
            return f
    return None


def installed_hooks_dir(repo: Path) -> Path:
    """The folder git runs hooks from: core.hooksPath, else .git/hooks."""
    path = subprocess.run(["git", "-C", str(repo), "config", "core.hooksPath"], capture_output=True, text=True).stdout.strip()
    if path:
        return Path(path) if Path(path).is_absolute() else repo / path
    return repo / ".git" / "hooks"


def model_hooks(repo: Path, lingua: str | None = None) -> list[tuple[str, str]]:
    """(relative path, content) of the model hooks this repository should have: only the hooks the project does not have of its own."""
    return [(f"{HOOKS_DIR}/{hook}", text) for hook, text in hook_models(lingua or lingua_di(repo)).items() if own_hook(repo, hook) is None]


def calls_guard(text: str, needle: str) -> bool:
    """True when the hook text contains the needle or runs the guard through a `for var in … <guard>; do … ".metodo/$var.py"` loop
    (the form of a real project: the guard name is in the list of the loop, not written as a path)."""
    if needle in text:
        return True
    stem = needle[:-3] if needle.endswith(".py") else needle
    for var, words, body in re.findall(r"for\s+(\w+)\s+in\s+([^\n;]+);\s*do\b(.*?)\bdone\b", text, re.S):
        if stem in words.split() and re.search(r"\.metodo/\$" + re.escape(var) + r"\.py\b", body):
            return True
    return False


def hook_todo(repo: Path, lingua: str = "it") -> list[str]:
    """For the hooks the project has of its own: what to add so that they call the copies of the guards (never written by the script)."""
    out = []
    for hook, calls in HOOK_CALLS.items():
        f = own_hook(repo, hook)
        if f is None:
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        rel = f.relative_to(repo).as_posix() if f.is_relative_to(repo) else f.as_posix()
        for needle, what in calls:
            if not calls_guard(text, needle):
                call = testi.t(what, lingua) if what.startswith("script.") else what
                call = testi.t("script.myaoki.hook_call", lingua).format(call=call, code=1 if needle == "secret-patterns.txt" else 3)
                out.append(testi.t("script.myaoki.hook_add", lingua).format(file=rel, what=call))
    return out


def expected_copies(repo: Path | None = None, lingua: str | None = None) -> list[tuple[str, str]]:
    """(relative path, content) of every copy of the Metodo a repository should have (the model hooks only where it has none of its own).
    With `lingua` English, the core and the skills come from `AGENTS.en.md` and `SKILL.en.md` (N.34); None = the project's language."""
    lingua = lingua or lingua_di(repo)
    out = [("AGENTS.md", gen_agents.render(ROOT, lingua))]
    out += [((gen_skill.SKILLS / m / "SKILL.md").as_posix(), gen_skill.render(m, ROOT, lingua)) for m in gen_skill.modules(ROOT)]
    for name, rel, header in SCRIPT_COPIES:
        out.append((rel.as_posix(), header + (HERE / name).read_text(encoding="utf-8")))
    out += guard_copies()
    if repo is not None:
        out += model_hooks(repo, lingua)
    return out


def copies_status(repo: Path, lingua: str | None = None) -> list[dict]:
    """For each copy: fresca, vecchia or mancante."""
    out = []
    for rel, want in expected_copies(repo, lingua):
        f = repo / rel
        state = "mancante" if not f.is_file() else "fresca" if read(f) == want.replace("\r\n", "\n") else "vecchia"
        out.append({"file": rel, "stato": state})
    return out


def write_copies(repo: Path, lingua: str | None = None) -> list[str]:
    """Write the copies that are not fresh (G.24: a script copy that fails the code standard is not written)."""
    import disinstalla  # import qui e non in cima: disinstalla.py usa myaoki, in cima sarebbe un import circolare
    lingua = lingua or lingua_di(repo)
    want = dict(expected_copies(repo, lingua))
    written = []
    installed = disinstalla.prima_di_scrivere(repo, list(want))  # N.61: cosa c'era prima, per poterlo rimettere
    for c in copies_status(repo, lingua):
        if c["stato"] == "fresca":
            continue
        name = Path(c["file"]).name
        body = want[c["file"]]
        if name.endswith(".py") and (bad := copie_pulite.problems(name, body)):
            print(testi.t("cli.copy_not_written", lingua).format(file=c["file"], motivo=bad[0]))
            continue
        f = repo / c["file"]
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(body, encoding="utf-8", newline="\n")
        if c["file"].startswith(HOOKS_DIR + "/"):
            f.chmod(0o755)
        written.append(c["file"])
    if written:
        disinstalla.registra(repo, installed, written)
    return written


def merge_settings(repo: Path, items: list[str]) -> dict:
    """The settings of the repository with the `chiave=valore` items merged in, not yet checked nor written (N.47:
    the panel looks at them before asking the pilot to confirm a critical change)."""
    values = impostazioni.load(repo) if impostazioni.exists(repo) else {}
    for item in items:
        key, value = impostazioni.parse_assignment(item)
        if key.startswith("aree."):
            on = str(value).lower() in ("si", "sì", "true", "1", "yes")
            values["aree"] = {**values.get("aree", {}), key[5:]: on}
        else:
            values[key] = value
    return values


def apply_settings(repo: Path, items: list[str]) -> Path:
    """Merge `chiave=valore` items into the settings of the repository and write the file (ImpostazioniError if wrong)."""
    return impostazioni.save(repo, merge_settings(repo, items))


def make_plan(repo: Path) -> str | None:
    """Regenerate the Piano like /myaoki always did (Metodo root or PJ-* project of the Metodo); the .html path, or None."""
    if is_metodo_root(repo) and repo.resolve() != ROOT.resolve():
        return None  # another checkout of the Metodo: its Piano is made from there, never written from here
    if repo.resolve() == ROOT.resolve():
        lista = lista_radice.trova(ROOT)  # R.4: Metodo list, or (N.57) the empty project list of a copy made by esporta_metodo.py
        args = ["--lista", str(lista)] if lista else None
    else:
        project = next((p for p in [repo, *repo.parents] if p.parent.resolve() == ROOT.resolve() and p.name.startswith("PJ-")), None)
        args = [project.name] if project and any((project / "docs" / "internal").glob("ACCETTAZIONE-*.md")) else None
    if not args:
        return None
    r = subprocess.run([sys.executable, str(ROOT / "_infra" / "piano" / "gen_piano.py"), *args], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=ROOT, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    m = re.match(r"(.+\.html):", r.stdout or "")
    return (ROOT / m.group(1)).as_posix() if m and r.returncode == 0 else None


def lingua_di(repo: Path | None) -> str:
    """The language of the lines and of the copies: `lingua` of the settings; no repository or no file = English (N.49, N.34)."""
    if repo is None:
        return "en"
    try:
        return impostazioni.load(repo)["lingua"]
    except impostazioni.ImpostazioniError:
        return "en"


def registry_title(rule: dict, lingua: str) -> str:
    """The title of a rule of `registro_regole.json` in the language: one entry per rule in the single dictionary (N.52)."""
    if lingua == "it":
        return rule["titolo"]
    slug = re.sub(r"[^a-z0-9]", "_", rule["id"].lower())
    return testi.t(f"cli.rule_title_{slug}", lingua)


# N.34: the states and the type of the repository as the command shows them (the JSON keeps the Italian data words).
STATE_NAMES = {"mancante": "cli.copy_state_missing", "vecchia": "cli.copy_state_old"}
TYPE_NAMES = {"metodo": "cli.type_metodo", "progetto": "cli.type_progetto", "repository": "cli.type_repository"}
# N.52: the names of the checks in the count line, one entry per name (Italian = the data word).
CHECK_NAMES = {"macchina": "cli.check_name_macchina", "progetto": "cli.check_name_progetto",
               "pilota": "cli.check_name_pilota", "revisione": "cli.check_name_revisione",
               "definizione": "cli.check_name_definizione", "solo-testo": "cli.check_name_solo_testo",
               "da-decidere": "cli.check_name_da_decidere"}

def shown_name(value: str, names: dict, lingua: str) -> str:
    """The display name of a data word (a word without a key stays as it is)."""
    chiave = names.get(value)
    return testi.t(chiave, lingua) if chiave else value


def report(folder: Path) -> dict:
    """Everything the script knows about the folder, read only."""
    repo = find_repo(folder)
    is_metodo = is_metodo_root(repo)
    present = is_metodo or has_list(repo) or (repo / ".metodo").is_dir()
    own_repo = (repo / ".git").exists() and not is_metodo
    out = {"nome": "", "cartella": folder.as_posix(), "repository": repo.as_posix(), "metodo": "presente" if present else "assente",
           "tipo": "metodo" if is_metodo else "progetto" if "PJ-" in folder.as_posix() else "repository",
           "mancano": [], "copie": [], "hook": [], "regole": [], "impostazioni": {}, "piano": None}
    # N.34 con N.49: la lingua delle righe e delle copie e' quella delle impostazioni; senza file (o senza voce) e' l'inglese.
    lingua = lingua_di(repo)
    try:
        values = impostazioni.load(repo)
        out["impostazioni"] = {"presenti": impostazioni.exists(repo), "errore": "", "righe": impostazioni.summary_easy(values, lingua)}
        out["nome"] = values["progetto"]
    except impostazioni.ImpostazioniError as exc:
        out["impostazioni"] = {"presenti": True, "errore": str(exc), "righe": []}
    out["lingua"] = lingua
    # N.55: without Git the Metodo still starts; it only says in one line what is missing
    out["senza_git"] = not any((d / ".git").exists() for d in (folder.resolve(), *folder.resolve().parents))
    if not present:
        out["mancano"] = [testi.t("cli.missing_acceptance_list", lingua), testi.t("cli.missing_settings_folder", lingua)]
    if present and own_repo:
        out["censimento_manca"] = not (repo / pezzi_comuni.CENSUS).is_file()  # K.3: proposed until it exists
        out["copie"] = copies_status(repo, lingua)
        out["hook"] = hook_todo(repo, lingua)
        out["regole"] = [{"id": r["id"], "titolo": r["titolo"], "problema": r["problema"]} for r in regole_progetti.mancanti(repo, ROOT, lingua)]
    return out


def behind(info: dict) -> list[dict]:
    """The copies that are not fresh."""
    return [c for c in info["copie"] if c["stato"] != "fresca"]


def show(info: dict, plan: str | None) -> None:
    """Short Easy output: ID — title, one line each, then the question."""
    s = info["impostazioni"]
    lingua = info["lingua"]
    name = info["nome"] or Path(info["cartella"]).name
    print(testi.t("cli.start", lingua).format(nome=name))
    if info.get("senza_git"):
        print(testi.t("cli.no_git", lingua))
    if info["metodo"] == "assente":
        print(testi.t("cli.method_absent", lingua))
        for m in info["mancano"]:
            print(testi.t("cli.missing", lingua).format(cosa=m))
        print(testi.t("cli.propose_settings", lingua))
        for k, v in impostazioni.DEFAULTS.items():
            valore = v if v != "" else testi.t("cli.to_choose", lingua)
            print(testi.t("cli.setting_default", lingua).format(chiave=k, valore=valore))
    else:
        print(testi.t("cli.method_present", lingua).format(tipo=shown_name(info["tipo"], TYPE_NAMES, lingua)))
        old = behind(info)
        if old:
            skills = [c for c in old if c["file"].startswith(".claude/skills/")]
            elenco = "; ".join([f"{c['file']} ({shown_name(c['stato'], STATE_NAMES, lingua)})" for c in old if c not in skills] +
                               ([testi.t("cli.skills_old", lingua).format(n=len(skills))] if skills else []))
            print(testi.t("cli.behind", lingua).format(elenco=elenco))
        for r in info["regole"]:
            print(testi.t("cli.rule_not_applied", lingua).format(id=r["id"], titolo=regole_progetti.titolo(r, lingua),
                                                                problema=r["problema"]))
        for line in info["hook"]:
            print(testi.t("cli.project_hook", lingua).format(riga=line))
        if s["errore"]:
            print(testi.t("cli.settings_invalid", lingua).format(errore=s["errore"]))
        elif not s["presenti"]:
            print(testi.t("cli.settings_to_set", lingua))
        else:
            print(testi.t("cli.settings_line", lingua).format(righe=" · ".join(f"{a} {b}" for a, b in s["righe"][:5])))
        if info.get("censimento_manca"):
            print(testi.t("cli.propose_census", lingua))
        if old or info["regole"] or info["hook"]:
            print(testi.t("cli.question_align", lingua))
        else:
            print(testi.t("cli.all_aligned", lingua))
    if info.get("ci"):  # G.44: CI rossa, ferma o non leggibile (stato_ci.riga)
        print(info["ci"])
    if info.get("actions"):  # G.45: minuti di GitHub Actions (minuti_actions.stato)
        print(info["actions"]["riga"])
    if plan:
        print(testi.t("cli.plan", lingua).format(piano=plan))
    elif info.get("lista"):  # R.1: a list outside the root of the Metodo: say how to make its Piano, write nothing
        print(testi.t("cli.plan_to_make", lingua).format(lista=info["lista"]))
    else:
        print(testi.t("cli.plan_missing", lingua))


# ---- N.19 parte 3: --applica ----

# the link rule -> check of regole_progetti.REGOLE lives only in the registry (`regola_progetto`), see controlla_coerenza.py
# macchina rules that a script can look at on a project: the hook of the Metodo that carries them, or the copies that must be fresh
HOOK_CHECKS = {
    "nucleo:1.1": ("pre-commit", "guardia_stati"), "nucleo:1.2": ("pre-commit", "guardia_stati"), "nucleo:2.1": ("pre-commit", "guardia_stati"),
    "lavoro:1": ("pre-commit", "guardia_stati"), "regia:4": ("pre-commit", "guardia_stati"),
    "nucleo:1.4": ("pre-commit", "guardia_prove"), "nucleo:2.2": ("pre-commit", "guardia_prove"), "regia:3": ("pre-commit", "guardia_prove"),
    "nucleo:3.3": ("commit-msg", "guardia"), "lavoro:7": ("commit-msg", "guardia"), "regia:2": ("pre-commit", "guardia_cartella"),
    "nucleo:4.2": ("pre-commit", "secret-patterns"), "sicurezza:2": ("pre-commit", "secret-patterns"),
}

def not_applicable(repo: Path, rid: str, lingua: str | None = None) -> str | None:
    """Why a progetto rule does not apply to this project (nothing to check: «–», never ✓), or None."""
    lingua = lingua or lingua_di(repo)
    if rid == "documentazione:2":
        f = repo / ".metodo" / "impostazioni.json"
        if not f.is_file() or not json.loads(f.read_text(encoding="utf-8")).get("grande"):
            return testi.t("cli.na_small_project", lingua)
    if rid == "operazioni:4":
        files = [f for d in (repo, repo / "deploy") if d.is_dir() for pat in regole_progetti.COMPOSE_NAMES for f in d.glob(pat)]
        if not files:
            return testi.t("cli.na_no_compose", lingua)
    return None


SYMBOL = {"ok": "✓", "no": "✗", "na": "–"}
# N.24: un file che l'hook chiama non si può copiare nella prova a secco (non esiste, è un segreto): la regola è «–» con
# il motivo, mai il ✗ falso «l'hook blocca anche un commit giusto».
NA_PREFIX = "non si applica: "

# le fasi vere della pagella, nell'ordine in cui le fa: chi guarda (il pannello, N.27) le mostra una per una invece di
# lasciare la pagina ferma per un minuto. Niente percentuali: il tempo non è distribuito come le fasi.
# R.5: i testi stanno nel dizionario; `PAGELLA_STEPS` sono i nomi fissi che il pannello riconosce.
PAGELLA_KEYS = ("script.myaoki.step_prepare", "script.myaoki.step_hooks", "script.myaoki.step_rules", "script.myaoki.step_remote")
PAGELLA_STEPS = tuple(testi.t(k) for k in PAGELLA_KEYS)


def _step(avanzamento, fase: int) -> None:
    """Avvisa chi guarda della fase che comincia; senza chi guarda non fa niente. Il pannello riceve il nome fisso, il terminale
    (il metodo di un `Avanzamento`, che ha `passo`) la frase nella lingua del Metodo, come le altre righe di avanzamento (R.5)."""
    if avanzamento is not None:
        terminale = hasattr(getattr(avanzamento, "__self__", None), "passo")
        avanzamento(testi.messaggio(PAGELLA_KEYS[fase]) if terminale else PAGELLA_STEPS[fase])



def guard_original(name: str) -> Path:
    """Where the root of the Metodo keeps the original of a copy that a guard needs in .metodo/ (relative path)."""
    folders = {n: folder for n, folder in GUARD_SCRIPTS} | {n: ROOT / ".githooks" for n, _ in GUARD_TEXTS}
    return (folders.get(name, HERE) / name).relative_to(ROOT)


def copies_problem(repo: Path, name: str, states: dict | None = None, lingua: str | None = None) -> str | None:
    """The copies a guard needs in .metodo/ that are missing or old (--allinea writes them), or None.
    At the root of the Metodo (N.58) the guard runs from the originals: only a missing original is a problem."""
    lingua = lingua or lingua_di(repo)
    if is_metodo_root(repo):
        missing = [guard_original(n).as_posix() for n in GUARD_NEEDS[name] if not (repo / guard_original(n)).is_file()]
        return testi.t("cli.reason_file_missing", lingua).format(file=", ".join(missing)) if missing else None
    state = states or {c["file"]: c["stato"] for c in copies_status(repo)}
    bad = [f"{n} ({shown_name(state[f'.metodo/{n}'], STATE_NAMES, lingua)})" for n in GUARD_NEEDS[name] if state[f".metodo/{n}"] != "fresca"]
    return testi.t("cli.copies_stale", lingua).format(elenco=", ".join(bad)) if bad else None


# N.24: la prova a secco copia anche i file del progetto che l'hook nomina (percorsi relativi); un file che non si può
# copiare non fa un ✗ falso. Le copie del Metodo e .git/ sono già a posto (o non sono file del progetto).
HOOK_PATH = re.compile(r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+$")
SECRET_NAMES = ("id_rsa", "id_ed25519", "credentials.json")
SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx", ".keystore")


def secret_file(rel: str) -> bool:
    """True for a file a dry run never copies: a .env, a key, a credential (Sicurezza: i segreti non girano nei test)."""
    name = Path(rel).name
    return name == ".env" or name.startswith(".env.") or name in SECRET_NAMES or name.endswith(SECRET_SUFFIXES)


def named_files(repo: Path, hook_dir: Path, lingua: str | None = None) -> tuple[list[str], str | None]:
    """Relative paths of the project that the hooks of `hook_dir` name (the scripts they need to run), and why the dry run
    cannot copy one of them (it does not exist, it is a secret), or (list, None).
    Comments are not calls; .metodo/ and .git/ are copied already or are not files of the project."""
    lingua = lingua or lingua_di(repo)
    files, missing, secret = [], [], []
    for hook in sorted(hook_dir.iterdir()):
        if not hook.is_file() or hook.suffix == ".sample":
            continue
        for line in hook.read_text(encoding="utf-8", errors="replace").splitlines():
            for token in line.split("#", 1)[0].split():
                rel = token.strip("\"'`(){};,")
                if not HOOK_PATH.match(rel) or set(Path(rel).parts) & {".", ".."}:
                    continue
                if rel.startswith((".metodo/", ".git/")):
                    continue
                p = repo / rel
                if p.is_file() and p.resolve().is_relative_to(repo.resolve()):
                    if secret_file(rel):
                        secret.append(rel)
                    elif rel not in files:
                        files.append(rel)
                elif p.is_dir():
                    continue  # una cartella non è un file da copiare
                elif p.is_file():
                    secret.append(rel)  # fuori dal repository del progetto: non si copia
                elif p.parent.is_dir() and rel not in missing:
                    missing.append(rel)
    if secret:
        return files, (NA_PREFIX + testi.t("cli.na_secret", lingua).format(file=", ".join(secret)))
    if missing:
        return files, (NA_PREFIX + testi.t("cli.na_missing", lingua).format(file=", ".join(missing)))
    return files, None


def dry_run_commits(repo: Path, hook_dir: Path, name: str, lingua: str | None = None) -> str | None:
    """Real commits in a temporary copy of the repository with the installed hooks: a right one must pass, a wrong one for `name` must be blocked.
    Returns why the hook does not do it, or None. The date of the judgement is far in the future (METODO_DATA_COMMIT): a guard blocks, not warns.
    The copy has also the files of the project the hook names (N.24): a hook that calls its own script is proved, not blamed."""
    lingua = lingua or lingua_di(repo)
    marker = {"guardia_stati": "G.7", "guardia_prove": "P.10", "guardia": "G.1", "guardia_cartella": "G.25", "secret-patterns": ""}[name]
    to_copy, why_not = named_files(repo, hook_dir, lingua)
    if why_not:
        return why_not  # «–» con il motivo: la prova a secco non può girare, non è un ✗ dell'hook
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env["METODO_DATA_COMMIT"] = "2099-01-01"
    list_path, head = "docs/internal/ACCETTAZIONE-PROVA-R01-20_10_2026.md", "# ACCETTAZIONE PROVA R01\n\n## Fase A\n\n| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n|---|---|---|---|---|---|---|---|\n"

    def row(stato: str, prove: str = "criterio") -> str:
        """The only row of the list of the dry run."""
        return head + f"| X.1 | Uno | c | processo | {stato} | 20/10 | {prove} | n |\n"

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp) / "repo"
        t.mkdir()

        def git(*a: str, check: bool = True) -> subprocess.CompletedProcess:
            """Git in the temporary repository."""
            return subprocess.run(["git", "-C", str(t), *a], capture_output=True, text=True, env=env, encoding="utf-8", errors="replace", check=check,
                                  stdin=subprocess.DEVNULL, timeout=180)

        def commit(message: str) -> subprocess.CompletedProcess:
            """Stage everything and commit through the installed hooks."""
            git("add", "-A")
            return git("commit", "-q", "-m", message, check=False)

        def write(rel: str, text: str) -> None:
            """Write a file of the temporary repository."""
            (t / rel).parent.mkdir(parents=True, exist_ok=True)
            (t / rel).write_text(text, encoding="utf-8", newline="\n")

        # N.24 giro 2: the principal branch of the project (for example master), and a first commit before the hooks, as in a real
        # repository: a script of the hook that looks for `git merge-base master HEAD` finds it
        git("init", "-q", "-b", guardia_cartella.main_branch(repo))
        git("config", "user.email", "prova@prova")
        git("config", "user.name", "prova")
        for rel in (".metodo", ".githooks", "deploy"):
            if (repo / rel).is_dir():
                shutil.copytree(repo / rel, t / rel, ignore=shutil.ignore_patterns("log", "__pycache__", "node_modules", ".git"))
        for rel in to_copy:  # i file del progetto che l'hook chiama (N.24)
            (t / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(repo / rel, t / rel)
        git("add", "-A")
        git("commit", "-q", "--allow-empty", "-m", "partenza della prova a secco")  # hooks not installed yet: nothing runs
        if hook_dir.is_relative_to(repo):
            rel = hook_dir.relative_to(repo)
            shutil.copytree(hook_dir, t / rel, dirs_exist_ok=True)
            if rel.parts[:2] != (".git", "hooks"):
                git("config", "core.hooksPath", rel.as_posix())
        else:
            git("config", "core.hooksPath", hook_dir.as_posix())
        write("AGENTS.md", "Prova\n")
        write(list_path, row("da fare"))
        right = commit("Regia: prova a secco")
        if right.returncode != 0:
            return testi.t("cli.hook_blocks_right", lingua).format(
                motivo=(right.stderr or right.stdout).strip().splitlines()[-1:] or [testi.t("cli.no_message", lingua)])
        if name == "guardia_stati":
            write("AGENTS.md", "Prova\nIl progetto è COMPLETATO.\n")
            wrong = commit("Regia: prova a secco")
        elif name == "guardia_prove":
            write(list_path, row("provato", "criterio · commit:docs@0000000"))
            wrong = commit("Regia: prova a secco")
        elif name == "guardia":
            write(list_path, row("in lavorazione"))
            wrong = commit("Cambio la lista senza dire chi sono")
        elif name == "guardia_cartella":
            git("checkout", "-q", "-b", "lavoro")
            write("ok.txt", "tutto bene\n")
            wrong = commit("Regia: prova a secco")
        else:
            write("conf.txt", "chiave = " + "AKIA" + "0123456789ABCDEF" + "\n")
            wrong = commit("Regia: prova a secco")
        if wrong.returncode == 0 or marker not in wrong.stderr + wrong.stdout:
            return testi.t("cli.hook_no_block", lingua).format(guardia=name)
    return None


def check_hook(repo: Path, hook: str, name: str, cache: dict | None = None, states: dict | None = None,
               lingua: str | None = None) -> str | None:
    """The guard `name` runs from the hook of the project: its copies are fresh, the hook is installed and a dry-run commit is blocked.
    A comment with the name of the guard is not enough. `cache` keeps the answer for the same (hook, guard) in one report card."""
    lingua = lingua or lingua_di(repo)
    key = (hook, name)
    if cache is not None and key in cache:
        return cache[key]
    problem = None
    if not (repo / ".git").exists():
        problem = testi.t("cli.hook_not_git", lingua)
    elif (problem := copies_problem(repo, name, states, lingua)) is None:
        f = installed_hooks_dir(repo) / hook
        problem = None if f.is_file() else testi.t("cli.hook_not_installed", lingua).format(hook=hook)
        if problem is None:
            try:
                problem = dry_run_commits(repo, f.parent, name, lingua)
            except subprocess.TimeoutExpired:
                problem = testi.t("cli.hook_no_answer", lingua).format(hook=hook)
    if cache is not None:
        cache[key] = problem
    return problem


def prefetch_hooks(repo: Path, cache: dict, progress=None) -> None:
    """Run the dry runs of every (hook, guard) of HOOK_CHECKS at the same time (each in its own temporary repository: git is slow to start).
    `progress(fatte, totale)` is called after each dry run and at least every 2 seconds while none finishes (N.28 seguito):
    whoever watches never sees the terminal still, even if the dry runs end all together at the end."""
    pairs = sorted(set(HOOK_CHECKS.values()))
    states = {c["file"]: c["stato"] for c in copies_status(repo)} if (repo / ".git").exists() else None
    if progress is not None:
        progress(0, len(pairs))  # la fase comincia adesso: chi guarda non deve vedere ancora la fase di prima
    with ThreadPoolExecutor(max_workers=len(pairs)) as pool:
        futures = {pool.submit(check_hook, repo, *pair, states=states): pair for pair in pairs}
        pending, fatte = set(futures), 0
        while pending:
            finished, pending = wait(pending, timeout=2, return_when=FIRST_COMPLETED)
            for future in finished:
                cache[futures[future]] = future.result()
                fatte += 1
            if progress is not None:
                progress(fatte, len(pairs))



def _first_problem(repo: Path, ids: list[str], lingua: str | None = None) -> str | None:
    """The first problem found by the regole_progetti checks with these ids."""
    lingua = lingua or lingua_di(repo)
    for r in regole_progetti.REGOLE:
        if r["id"] in ids and (problem := r["controllo"](repo, ROOT, lingua)):
            return f"{r['id']}: {problem}"
    return None


def rule_result(entry: dict, repo: Path, checklist: dict, late: dict, hook_cache: dict | None = None,
                lingua: str | None = None) -> tuple[str, str]:
    """(esito, motivo) of one registry rule on a project: ok / no / na. No ✓ without a real check."""
    lingua = lingua or lingua_di(repo)
    rid, kind = entry["id"], entry["riscontro"]
    if kind == "progetto":
        if reason := not_applicable(repo, rid, lingua):
            return "na", reason
        ids = entry.get("regola_progetto", [])
        ids = [ids] if isinstance(ids, str) else list(ids)
        if not any(r["id"] in ids for r in regole_progetti.REGOLE):
            return "no", testi.t("cli.no_project_check", lingua)
        problem = _first_problem(repo, ids, lingua)
        return ("no", problem) if problem else ("ok", testi.t("cli.project_check_ok", lingua))
    if kind == "pilota":
        if rid not in checklist:
            return "no", testi.t("cli.checklist_missing", lingua)
        ok, motivo = checklist[rid]
        return ("ok", testi.t("cli.checklist_signed", lingua)) if ok else ("no", motivo)
    if kind == "revisione":
        if rid in late:
            r = late[rid]
            if r["ultima"] is None:
                return "no", testi.t("cli.never_reviewed", lingua)
            return "no", testi.t("cli.last_review", lingua).format(data=r["ultima"], giorni=r["giorni"])
        return "ok", testi.t("cli.reviewed_recently", lingua).format(giorni=controlla_revisioni.MAX_DAYS)
    if kind == "macchina":
        if rid in HOOK_CHECKS:
            problem = check_hook(repo, *HOOK_CHECKS[rid], cache=hook_cache, lingua=lingua)
            if problem and problem.startswith(NA_PREFIX):
                return "na", testi.t("cli.na_prefix", lingua) + problem[len(NA_PREFIX):]  # N.24: la regola è «–» con il motivo
            return ("no", problem) if problem else ("ok", testi.t("cli.hook_installed", lingua).format(
                hook=HOOK_CHECKS[rid][0], guardia=HOOK_CHECKS[rid][1]))
        if entry.get("regola_progetto"):
            ids = entry["regola_progetto"]
            problem = _first_problem(repo, [ids] if isinstance(ids, str) else list(ids), lingua)
            return ("no", problem) if problem else ("ok", testi.t("cli.copies_fresh", lingua))
    return "na", testi.t("cli.checked_by_metodo", lingua)


def clean(t: str) -> str:
    return re.sub(r"\s+", " ", t.replace("|", "/")).strip()


def group_key(entry: dict, motivo: str) -> str:
    """Which proposal row a ✗ belongs to: all pilot ✗ together, all review ✗ together, the others by the control that fails."""
    rid, kind = entry["id"], entry["riscontro"]
    if kind in ("pilota", "revisione"):
        return kind
    if rid in HOOK_CHECKS:
        return "hook:{}:{}".format(*HOOK_CHECKS[rid])
    m = re.match(r"([\w.-]+): ", motivo)
    if m and any(r["id"] == m.group(1) for r in regole_progetti.REGOLE):
        return "controllo:" + m.group(1)
    return "regola:" + rid


def proposal_row(n: int, key: str, group: list[tuple[dict, str]], today: date, lingua: str = "it") -> str:
    """One row in the format of the lista ACCETTAZIONE, state «da approvare»; the provisional ID is AP.<n>."""
    ids = ", ".join(e["id"] for e, _ in group)
    one = len(group) == 1
    n_rules = testi.t("cli.proposal_rules_one" if one else "cli.proposal_rules_many", lingua).format(n=len(group))
    first, motivo = group[0]
    if key == "pilota":
        titolo, dove = testi.t("cli.proposal_pilot_title", lingua), ".metodo/checklist.json"
        criterio = testi.t("cli.proposal_pilot_criterion", lingua).format(n=len(group), ids=ids)
    elif key == "revisione":
        titolo, dove = testi.t("cli.proposal_review_title", lingua), ".metodo/revisioni.json"
        criterio = testi.t("cli.proposal_review_criterion", lingua).format(n=len(group), ids=ids)
    elif key.startswith("hook:"):
        _, hook, name = key.split(":")
        titolo, dove = testi.t("cli.proposal_hook_title", lingua).format(hook=hook, guardia=name), f".githooks/{hook}"
        criterio = testi.t("cli.proposal_hook_criterion_one" if one else "cli.proposal_hook_criterion_many", lingua).format(
            ids=ids, hook=hook, guardia=name, motivo=motivo)
    else:
        cid = key.split(":", 1)[1]
        rule = next((r for r in regole_progetti.REGOLE if r["id"] == cid), None)
        name = regole_progetti.titolo(rule, lingua) if rule else first["titolo"]
        dove = first.get("dove", "") if lingua == "it" else first.get("dove", "").split(" — ")[0]
        titolo = testi.t("cli.proposal_check_title", lingua).format(id=cid, titolo=name)
        criterio = testi.t("cli.proposal_check_criterion_one" if one else "cli.proposal_check_criterion_many", lingua).format(
            ids=ids, motivo=motivo)
    nota = testi.t("cli.proposal_note_one" if one else "cli.proposal_note_many", lingua).format(n=len(group), dove=dove)
    return f"| AP.{n} | {clean(titolo)} | {clean(criterio)} | processo | da approvare | {today:%d/%m} | criterio | {clean(nota)} |"


def list_rows(repo: Path) -> list[tuple[str, str]]:
    """(ID, text of the other cells) of every row of the lista ACCETTAZIONE of the project (the repository and, for <progetto>/app, the project folder)."""
    out = []
    for base in ([repo, repo.parent] if repo.name == "app" else [repo]):
        for d in LIST_DIRS:
            for f in sorted((base / d).glob("ACCETTAZIONE-*.md")) if (base / d).is_dir() else []:
                for line in read(f).splitlines():
                    cells = [c.strip() for c in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else []
                    if len(cells) > 2 and cells[0] and not set(cells[0]) <= set("-: "):
                        out.append((cells[0], " | ".join(cells[1:])))
    return out


def mentions(text: str, token: str) -> bool:
    """True when the token (a rule or control ID) appears in the text as a whole word: `K.1` is not in `K.13` nor in `AK.1`."""
    return re.search(r"(?<![\w:.-])" + re.escape(token) + r"(?![\w])(?!\.\d)", text) is not None


def already_listed(entry: dict, rows: list[tuple[str, str]]) -> str | None:
    """The ID of the row of the project list that names the same rule or the same control as this registry entry, or None."""
    ids = entry.get("regola_progetto", [])
    tokens = [entry["id"], *([ids] if isinstance(ids, str) else ids)]
    return next((rid for rid, text in rows if any(mentions(text, t) for t in tokens)), None)


def project_name(repo: Path) -> str:
    """The name of the project: the setting `progetto`, else the project folder (parent of app/) or the repository folder."""
    try:
        name = impostazioni.load(repo).get("progetto", "")
    except impostazioni.ImpostazioniError:
        name = ""
    return name or (repo.parent.name if repo.name == "app" else repo.name)


def _git_last_line(result: subprocess.CompletedProcess, lingua: str = "it") -> str:
    """The last non-empty line of git's message (stderr first), or a generic reason."""
    lines = (result.stderr or result.stdout or "").strip().splitlines()
    return lines[-1] if lines else testi.t("cli.git_no_message", lingua)


def upstream_status(repo: Path, lingua: str | None = None) -> dict:
    """How many commits the current branch is behind its upstream, or why the check could not be done.
    Fetches the remote refs (at most 20 seconds); if the fetch fails, uses the last known remote-tracking ref and says so."""
    lingua = lingua or lingua_di(repo)
    def git(*args: str, timeout: float | None = None) -> subprocess.CompletedProcess:
        """Git in `repo`, with stdin closed so it never waits for credentials."""
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", stdin=subprocess.DEVNULL, timeout=timeout)

    try:
        upstream = git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    except OSError as exc:
        return {"commit": None, "remoto": None, "motivo": testi.t("cli.git_unavailable", lingua).format(errore=exc)}
    remote_ref = upstream.stdout.strip()
    if upstream.returncode != 0 or not remote_ref:
        reason = _git_last_line(upstream, lingua)
        motivo = (testi.t("cli.not_git_repo", lingua).format(motivo=reason) if "not a git repository" in reason
                  else testi.t("cli.no_remote", lingua).format(motivo=reason))
        return {"commit": None, "remoto": None, "motivo": motivo}
    remote = remote_ref.split("/", 1)[0]
    fetch_error = ""
    try:
        fetched = git("fetch", "--quiet", remote, timeout=20)
    except subprocess.TimeoutExpired:
        fetched, fetch_error = None, testi.t("cli.fetch_timeout", lingua)
    except OSError as exc:
        fetched, fetch_error = None, testi.t("cli.git_unavailable", lingua).format(errore=exc)
    if fetched is not None and fetched.returncode != 0:
        fetch_error = testi.t("cli.fetch_failed", lingua).format(motivo=_git_last_line(fetched, lingua))
    try:
        count = git("rev-list", "--count", "HEAD..@{u}")
    except OSError as exc:
        return {"commit": None, "remoto": remote_ref, "motivo": testi.t("cli.git_unavailable", lingua).format(errore=exc)}
    if count.returncode != 0:
        reason = _git_last_line(count, lingua)
        if fetch_error:
            return {"commit": None, "remoto": remote_ref,
                    "motivo": testi.t("cli.fetch_failed_unknown", lingua).format(errore=fetch_error, motivo=reason)}
        return {"commit": None, "remoto": remote_ref, "motivo": testi.t("cli.count_failed", lingua).format(motivo=reason)}
    value = count.stdout.strip()
    if not value.isdigit():
        return {"commit": None, "remoto": remote_ref, "motivo": testi.t("cli.count_empty", lingua)}
    return {"commit": int(value), "remoto": remote_ref, "motivo": fetch_error}


def pagella(folder: Path, today: date | None = None, avanzamento=None) -> dict:
    """The report card of a project: one result per rule of the registry (definitions only in the count), the proposed rows, the counts; `indietro` is the remote status.
    `avanzamento(nome)` (optional) is called with the name of each phase of PAGELLA_STEPS when it begins: the panel shows it while the report card runs."""
    today = today or date.today()
    repo = find_repo(folder)
    lingua = lingua_di(repo)
    _step(avanzamento, 0)
    entries = controlla_regole.load_registry(ROOT)
    checklist = {r["regola"]: (r["ok"], r["motivo"]) for r in controlla_checklist.check(repo, today)}
    late = {r["regola"]: r for r in controlla_revisioni.in_ritardo(repo, entries, today)}
    rules, groups = [], {}
    listed, hook_cache = list_rows(repo), {}
    _step(avanzamento, 1)
    # N.28 seguito: le prove a secco dicono quante sono finite (al massimo ogni 2 s), ma solo sul terminale del comando:
    # il pannello (N.27) riceve i nomi delle fasi, non queste righe.
    av = getattr(avanzamento, "__self__", None)
    passo = getattr(av, "passo", None)
    if passo is not None:
        prefetch_hooks(repo, hook_cache, lambda fatte, totale: passo(testi.messaggio("script.myaoki.hooks_progress", n=fatte, total=totale)))
    else:
        prefetch_hooks(repo, hook_cache)
    to_check = [e for e in entries if e["riscontro"] != "definizione"]
    _step(avanzamento, 2)
    for e in to_check:
        esito, motivo = rule_result(e, repo, checklist, late, hook_cache, lingua)
        if esito == "no" and (row_id := already_listed(e, listed)):
            motivo = testi.t("cli.already_listed", lingua).format(id=row_id, motivo=motivo)
            esito_riga = False
        else:
            esito_riga = esito == "no"
        rules.append({"id": e["id"], "titolo": registry_title(e, lingua), "riscontro": e["riscontro"], "esito": esito, "motivo": motivo})
        if esito_riga:
            groups.setdefault(group_key(e, motivo), []).append((e, motivo))
    rows = [proposal_row(i, k, g, today, lingua) for i, (k, g) in enumerate(groups.items(), 1)]
    kinds = [k for k in controlla_regole.RISCONTRI if any(e["riscontro"] == k for e in entries)]
    count = {"per_esito": {k: sum(r["esito"] == k for r in rules) for k in SYMBOL},
             "per_riscontro": {k: sum(e["riscontro"] == k for e in entries) for k in kinds}}
    count["per_riscontro_esito"] = {k: {x: sum(r["riscontro"] == k and r["esito"] == x for r in rules) for x in SYMBOL}
                                    for k in kinds if k != "definizione"}
    _step(avanzamento, 3)
    indietro = upstream_status(repo)
    return {"nome": project_name(repo), "repository": repo.as_posix(), "data": today.isoformat(), "regole": rules,
            "proposte": rows, "conteggio": count, "indietro": indietro, "lingua": lingua}



def write_proposals(pag: dict, today: date) -> Path:
    """Write the proposed rows in _docs/proposte/ of the Metodo (never into the project: the pilot approves, the Regia of the project adds)."""
    name = re.sub(r"[^\w.-]+", "-", pag["nome"]).strip("-") or "progetto"
    f = PROPOSALS_ROOT / "_docs" / "proposte" / f"APPLICA-{name}-{today:%d_%m_%Y}.md"
    lingua = pag.get("lingua") or "en"
    head = "| ID | Titolo | Criterio | Tipo | Stato | Data | Prove | Note |\n| --- | --- | --- | --- | --- | --- | --- | --- |\n"
    titolo_proposte = testi.t("cli.proposals_title", lingua).format(nome=pag["nome"], data=f"{today:%d/%m/%Y}")
    text = (f"# {titolo_proposte}\n\n"
            + testi.t("cli.proposals_lead", lingua) + "\n" + testi.t("cli.proposals_ids", lingua)
            + "\n\n" + head + "\n".join(pag["proposte"]) + "\n")
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8", newline="\n")
    return f


def show_pagella(pag: dict, lingua: str | None = None) -> None:
    """Easy output: the ✓/✗ lines, the rules only the Metodo checks, the proposed rows, the counts; first the remote status.
    None = the language of the report card (English when it says none)."""
    lingua = lingua or pag.get("lingua") or "en"
    indietro = pag.get("indietro")
    if indietro:
        count, remote, motivo = indietro.get("commit"), indietro.get("remoto"), indietro.get("motivo") or ""
        if count is None:
            print(testi.t("cli.remote_unknown", lingua).format(motivo=motivo or testi.t("cli.reason_missing", lingua)))
        elif motivo:
            if count:
                print(testi.t("cli.remote_unknown_behind", lingua).format(motivo=motivo, n=count, remoto=remote))
            else:
                print(testi.t("cli.remote_unknown_aligned", lingua).format(motivo=motivo))
        elif count:
            print(testi.t("cli.remote_behind", lingua).format(n=count, remoto=remote))
    print(testi.t("cli.pagella_title", lingua).format(nome=pag["nome"], data=pag["data"]))
    for r in (x for x in pag["regole"] if x["esito"] != "na"):
        print(f"  {SYMBOL[r['esito']]} {r['id']} — {r['titolo']}: {r['motivo']}")
    na = [x for x in pag["regole"] if x["esito"] == "na"]
    if na:
        print(testi.t("cli.pagella_none", lingua).format(n=len(na)))
        for r in na:
            print(f"  – {r['id']} — {r['titolo']}: {r['motivo']}")
    if pag["proposte"]:
        print(testi.t("cli.pagella_rows", lingua).format(n=len(pag["proposte"])))
        for row in pag["proposte"]:
            print(row)
    c = pag["conteggio"]
    print(testi.t("cli.pagella_by_result", lingua).format(
        elenco=" · ".join(f"{SYMBOL[k]} {v}" for k, v in c["per_esito"].items())))
    print(testi.t("cli.pagella_by_check", lingua).format(
        elenco=" · ".join(f"{shown_name(k, CHECK_NAMES, lingua)} {v}" for k, v in c["per_riscontro"].items())))


def applica(folder: Path, flags: set[str]) -> int:
    """--applica [--scrivi] [--json]: the report card; exit 1 if any rule is ✗."""
    today = date.today()
    lingua = lingua_di(find_repo(folder))
    av = avanzamento.Avanzamento(testi.messaggio("script.myaoki.pagella_label"))  # N.28: le fasi della pagella su stderr, mai su stdout
    pag = pagella(folder, today, av.fase)
    written = write_proposals(pag, today) if "--scrivi" in flags and pag["proposte"] else None
    if "--json" in flags:
        print(json.dumps({**pag, "scritto": written.as_posix() if written else None}, ensure_ascii=False, indent=1))
    else:
        show_pagella(pag, lingua)
        if written:
            print(testi.t("cli.pagella_written", lingua).format(file=written.as_posix()))
        elif "--scrivi" in flags:
            print(testi.t("cli.pagella_no_write", lingua))
        elif pag["proposte"]:
            print(testi.t("cli.pagella_save_hint", lingua))
    av.fatto()
    return 1 if any(r["esito"] == "no" for r in pag["regole"]) else 0


def main(argv: list[str]) -> int:
    """Run the three cases above; see the module docstring for the options."""
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    args = [a for a in argv]
    items = []
    if "--imposta" in args:
        i = args.index("--imposta")
        j = i + 1
        while j < len(args) and not args[j].startswith("--"):
            items.append(args[j])
            j += 1
        del args[i:j]
    flags = {a for a in args if a.startswith("--")}
    positional = [a for a in args if not a.startswith("--")]
    if not positional:
        print(HELP_EN)
        return 1
    folder = Path(positional[0]).resolve()
    if not folder.is_dir():
        print(testi.t("cli.folder_not_found", lingua_di(None)).format(cartella=positional[0]))
        return 2
    if "--pannello" in flags:
        import pannello  # import qui e non in cima: pannello.py usa myaoki, in cima sarebbe un import circolare
        return pannello.main(folder)
    if "--applica" in flags:
        return applica(folder, flags)
    repo = find_repo(folder)
    if "--disinstalla" in flags or "--rimetti" in flags:
        import disinstalla  # import qui: stesso motivo di pannello.py
        if "--rimetti" in flags:
            return disinstalla.rimetti(repo)
        memoria = next((a.partition("=")[2] for a in flags if a.startswith("--memoria=")), "")
        return disinstalla.main(repo, folder, "--conferma" in flags, memoria)
    if "--imposta" in argv:
        try:
            f = apply_settings(repo, items)
        except impostazioni.ImpostazioniError as exc:
            print(testi.t("cli.settings_invalid", lingua_di(repo)).format(errore=exc))
            return 1
        print(testi.t("cli.settings_written", lingua_di(repo)).format(file=f.relative_to(repo).as_posix()))
        return 0
    info = report(folder)
    info["ci"] = stato_ci.riga(repo)
    info["actions"] = minuti_actions.stato(repo)
    if "--allinea" in flags:
        return allinea(info, repo, "--conferma" in flags)
    plan = make_plan(repo)
    info["piano"] = plan
    lista = None if plan else find_list(repo)
    info["lista"] = lista.as_posix() if lista else None
    if "--json" in flags:
        print(json.dumps(info, ensure_ascii=False, indent=1))
    else:
        show(info, plan)
    return 0


def show_hook_todo(info: dict, repo: Path) -> None:
    """Hooks: what to add to the hooks the project has of its own (never written), or how to turn on the model hooks."""
    lingua = info["lingua"]
    if info["hook"]:
        print(testi.t("cli.hooks_project", lingua))
        for line in info["hook"]:
            print(f"  · {line}")
    models = [rel for rel, _ in model_hooks(repo) if (repo / rel).is_file()]
    if models and installed_hooks_dir(repo) != repo / HOOKS_DIR:
        print(testi.t("cli.hooks_model", lingua).format(cartella=HOOKS_DIR))


def allinea(info: dict, repo: Path, confirmed: bool) -> int:
    """--allinea: show what would change; with --conferma write the Metodo copies and, when missing, the settings."""
    lingua = info["lingua"]
    if info["metodo"] == "assente":
        print(testi.t("cli.align_absent", lingua))
        return 1
    if info["tipo"] == "metodo" or not info["copie"]:
        print(testi.t("cli.align_nothing", lingua))
        return 0
    settings_missing = not impostazioni.exists(repo)
    old = behind(info)
    if not old and not settings_missing:
        print(testi.t("cli.align_all", lingua))
        show_hook_todo(info, repo)
        return 0
    if not confirmed:
        print(testi.t("cli.align_would", lingua))
        for c in old:
            print(testi.t("cli.copy_line", lingua).format(file=c["file"],
                                                          stato=shown_name(c["stato"], STATE_NAMES, lingua)))
        if settings_missing:
            print(testi.t("cli.align_settings_missing", lingua).format(file=impostazioni.FILE.as_posix()))
        print(testi.t("cli.align_dry", lingua))
        show_hook_todo(info, repo)
        return 0
    written = write_copies(repo, lingua)
    if settings_missing:
        # N.49: le impostazioni che --allinea crea hanno i valori predefiniti, quindi `lingua: en`.
        impostazioni.save(repo, impostazioni.defaults())
        written.append(impostazioni.FILE.as_posix())
    print(testi.t("cli.aligned", lingua).format(n=len(written)))
    for w in written:
        print(testi.t("cli.written_line", lingua).format(file=w))
    show_hook_todo(info, repo)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
