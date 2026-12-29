# Metodo Yaoki

<a href="README.it.md">Italiano</a>

**The AI writes. A machine checks the proofs. Only a person says "verified".**

> **v1.0 beta** · free to use and to change, just name the author, Amar Amoretti · advice is welcome: [open an issue](https://github.com/amar-yaoki/Metodo-Yaoki/issues)<br>
> 七転び八起き — fall seven times, get up eight.

<a href="#why-it-exists">Why</a> · <a href="#what-it-does-today-v1">What it does today</a> · <a href="#compared-with-the-usual-ways">Compared with other ways</a> · <a href="#where-it-is-going-v2">Where it is going</a> · <a href="#limits-said-plainly">Limits</a> · <a href="#install-once-on-a-new-pc">Install</a>

## Why it exists
AIs are fast, and they say "done" even when it is not true. Whoever builds software with them ends up asking the same questions: is it really finished? who checked it? where did we stop yesterday?

Metodo Yaoki is a way of working, plus the scripts that enforce it. It was born from the mistakes made while building real projects with AIs, so as not to repeat them.

## What it does today (v1)
- **One list says where the work stands.** No states scattered in chats, notes and memories.
- **"Proven" needs a proof.** The job names a commit or a test: if it does not exist, the commit is stopped.
- **"Verified" is said only by a person.** The rule is written for every AI, and the signature stays in the list.
- **Secrets are stopped before the commit**, when they look like a password or a key.
- **The AI reads little.** A short core always, the 13 modules only when they are needed.
- **You are not tied to one AI.** The rules are plain text and the checks are Git hooks. Claude Code is the best connected; the others work from a written brief.
- **You can go back.** One command removes it from a project and puts your files back as they were.

## Compared with the usual ways
| | Only chat | A file of rules | Tools that start from a specification | Metodo Yaoki |
|---|---|---|---|---|
| Where the state of the work is | in the conversation | usually nowhere | in the documents of the specification | in one list, in Git |
| Who says it is finished | the AI | the AI | often a person, step by step | the machine checks the proof, a person signs |
| If the AI skips a rule | nobody notices | you notice, if you reread | it depends on the tool | the checked rules stop the commit |
| Effort to start | none | a few minutes | medium | **the highest** |

The table describes how these ways usually work: single tools can differ. We have **no measurement** that proves Metodo Yaoki gives better results than the others. If you try it, that is the feedback we need most.

**It is not for you if** you are writing a throwaway script or a quick prototype: it asks for more steps at the start to have fewer mistakes later.

## Where it is going (v2)
The drawing is the **plan for v2, not what you install today**.

<img src="_docs/metodo-v2-star.svg" alt="Plan for v2: a core in the middle, the services around it, the proofs that come back, and a fence of checks around everything" width="900">

| | v1, today | v2, planned |
|---|---|---|
| Core | short, always loaded | the same, with a length limit |
| Modules | 13, a few of them call others | services that do not call each other, except the start guide |
| Scripts | all in one folder | each one belongs to a single service |
| Checks | on commits, on pushes to `main` and in CI | more rules checked by a machine, and a proof before every way out |
| Rules | they grew with every mistake | for each one that enters, we look at which can leave |

v2 starts after people have really used v1: what you tell us decides what stays.

## Limits, said plainly
- **It is a beta by one author.** Nobody outside has used it for long yet.
- **Less than half of the rules are checked by a machine.** The others depend on whoever works.
- **A local check can be skipped on purpose** by whoever wants to: for this reason the CI repeats the checks.
- **Some words stay in Italian**, for example the states `provato` (proven) and `verificato` (verified). They are explained in the [glossary](_docs/SIGLE.md).
- **The tests run on Windows, Linux and Mac** in the CI. By hand it has been used only on Windows.

## How it is made (what calls what)
Metodo Yaoki is a way of working with AIs where the state of the work lives in **one single place**, a machine checks every proof, and only a person says "verified". This repository holds the rules, the scripts that enforce them and the documents of your projects. The **code** of the projects lives in their own repositories. **No secrets** here: the pre-commit hook blocks them.

- `AGENTS.md` is the **core**: every AI always reads it, in a few lines, and it points to the modules. `CLAUDE.md` imports it for Claude Code.
- The **modules** live in `_docs/metodo/<nome>/SKILL.md` (regia, lavoro, sessione-memoria, sicurezza…). The copies that the AIs load live in `.claude/skills/` and are generated, not written by hand.
- The **ACCEPTANCE list** of a project (`_docs/ACCETTAZIONE-*.md`, or `PJ-<nome>/docs/internal/…`) is the only source of the state of the work. The **Plan** is the page generated from that list.
- The **scripts** live in `_infra/metodo/` (guards and measurements) and `_infra/piano/` (the Plan).
- You find a **code** like G.25? It is the number of a rule: each one is explained, with examples, in [SIGLE](_docs/SIGLE.md).
- It is not a shortcut: the Metodo asks for more steps at the start to have fewer mistakes later. The AI always reads only the core; it opens the other modules when they are needed.

## Install (once, on a new PC)
You need Git, Python 3.10 or newer, `pytest`, `pytest-xdist`, `pyyaml` and the programs that measure the code, `ruff`, `radon`, `lizard` and `shellcheck` (inside the folder of the Metodo: `sh _infra/metodo/lancia.sh -m pip install pytest pytest-xdist pyyaml ruff radon lizard shellcheck-py`, so they go into the Python that the Metodo uses, even if the PC has more than one). If one is missing and the project has code to measure, the "do not get worse" check stops the commit and says how to install it.
The commands use `sh`: on Windows run them from **Git Bash**; in **PowerShell** `sh` is not on the PATH, so write the full path (`& 'C:\Program Files\Git\bin\sh.exe' _infra/metodo/lancia.sh ...`) or add `C:\Program Files\Git\bin` to the PATH.
Where it is proven: on **Windows** yes (where the Metodo was born); on **Linux** in CI (`ubuntu-latest`; the date of the last proof is in the CI of the repository); on **Mac** in CI (`macos-latest`); the author has not tried it by hand.
1. Clone the repository (you have a copy without a clone? see below) and turn on the checks: `git config core.hooksPath .githooks` (blocks secrets, false proofs and a manual not regenerated).
2. Generate the copies for the AIs: `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py --scrivi` (modules) and `sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py --scrivi` (core in the project repositories).
3. Install the commands in your user: `sh _infra/metodo/lancia.sh _infra/metodo/gen_comandi.py --scrivi` (today `/myaoki`).
4. Check that everything is in place: `sh _infra/metodo/lancia.sh -m pytest -q -n auto _infra/metodo/tests _infra/piano/tests`.

### From a copy, without cloning
If you received the folder and there is no Git repository yet, instead of step 1 run these commands inside the folder, in order; then go on from step 2.

```
git init -b main
git config core.hooksPath .githooks
chmod +x .githooks/pre-commit .githooks/commit-msg .githooks/pre-push   # Linux and Mac only: on Windows skip this line
git add -A
git add --chmod=+x .githooks/pre-commit .githooks/commit-msg .githooks/pre-push
git commit -m "First commit of the Metodo" -m "Regia: Metodo" -m "Kernel: first commit of the copy"
```

- The branch must be called `main`: on another branch (for example `master`) the commit is blocked (G.25).
- The executable bit: without it Linux and Mac ignore the hooks; a commit made on Windows loses it for whoever clones later.
- `Regia:` and `Kernel:` are needed because the first commit contains the ACCEPTANCE list and the Kernel files.

## Where to keep it
You choose where to keep the Metodo. Three ways, and for each what works and what is lost:
- **GitHub**: the proven way. The commit hooks work and the CI (Linux, Windows, Mac) is already ready in `.github/workflows/`.
- **Another Git service** (GitLab, Bitbucket, a server of your own): the commit hooks work the same, because they are Git. There is no CI: you set it up with your own service; `rapporto_ci.py` reads only GitHub today, so for the proof on a commit you use the local clean round.
- **No Git** (without Git): the ACCEPTANCE list, the Plan and the panel work. You lose the commit guards (secrets, false proofs, manual not regenerated) and the proofs tied to commits. `myaoki.py` still starts and tells you in one line; with `--applica` it prints the full report card instead, and the lines about the hooks say they cannot be active without Git.

## Use it every day
- **`/myaoki`** (in a Claude Code session, inside a project): opens the Plan of that project and sums up what you must decide and verify.
- The Plan is regenerated by hand with `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py --lista _docs/ACCETTAZIONE-PROGETTO-R01.md` (Metodo) or `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py PJ-<nome>` (a project).
- One job at a time: approved criterion, failing test, code, proofs. The details are in `_docs/metodo/lavoro/SKILL.md`.

## Add a project
1. Create the folder `PJ-<nome>/` with a `CLAUDE.md` that imports `AGENTS.md`.
2. Create its list `PJ-<nome>/docs/internal/ACCETTAZIONE-<NOME>-…md` (format in `_docs/metodo/lavoro/SKILL.md`): without a list a project has no Plan.
3. If the project has its own repository: `sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py --scrivi` copies the core there.

All the steps, with the final check: `_docs/metodo/nuovo-progetto/SKILL.md`.

## Uninstall
Changed your mind? The Metodo is removed from a project with one command, or from the panel («Alignment» tab, «Uninstall»):
1. `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <folder> --disinstalla` shows what it removes and what it leaves, and writes nothing.
2. `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <folder> --disinstalla --conferma` saves a copy of everything in `~/.metodo-disinstallati/`, then removes the Metodo and puts back the files and the hooks of before. You make the commit.
3. Changed your mind again? `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <folder> --rimetti` puts everything back.

Code, ACCEPTANCE list, documents and Git history are never touched. If a step fails everything goes back as it was; if there are uncommitted changes in the files to remove, it stops. The rules of the Metodo in the AI's memory are listed, and removed only if you say so: `--memoria=all` or `--memoria=<file,file>`.

Full map of the modules: `_docs/metodo/struttura/SKILL.md`. History and archive: only in the pilot's repository.

<!-- strati:inizio -->
## Start
For one person working with one AI: in an hour you have the core, the ACCEPTANCE list and the guards.

- [lavoro](_docs/metodo/lavoro/SKILL.md) — Work session on one point: cycle of the point, format of the ACCEPTANCE list, proofs, states, revisions.
- [sessione-memoria](_docs/metodo/sessione-memoria/SKILL.md) — Opening, during and closing of a session; commit; messages between sessions; memory and backup.
- [nuovo-progetto](_docs/metodo/nuovo-progetto/SKILL.md) — A new project is created (or an existing one is brought into the Metodo): folders, initial ACCEPTANCE list, hooks, KERNEL.md, level 4 .claude/, copies of the core and of the skills.
- [struttura](_docs/metodo/struttura/SKILL.md) — Folders of the workspace and of the projects, documentary repository, names and revisions of the documents, archive, interchange between AIs.

The Plan (the state of the work) opens with `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py --lista <ACCEPTANCE list>`.

## Team
For running several sessions or several AIs on the same project.

- [regia](_docs/metodo/regia/SKILL.md) — Direction session: Supervisor above the Directions, one direction per project, work sessions, Route, urgencies, goal 8+, messages with LETTO.
- [collaborazione-ia](_docs/metodo/collaborazione-ia/SKILL.md) — An AI other than Claude is involved (DeepSeek, Qwen, GPT, Nemotron, OpenCode…) or a product with several AIs: roles, brief, delivery, check, attribution.
- [documentazione](_docs/metodo/documentazione/SKILL.md) — Manual, generated documents, level 4 .claude/, decisions (ADR) and their register.

## Advanced
For production and code: deploy, security, public pages, interfaces, architecture.

- [operazioni](_docs/metodo/operazioni/SKILL.md) — Deploy, production, checks after the deploy, monitoring, incidents.
- [sicurezza](_docs/metodo/sicurezza/SKILL.md) — Secrets, accesses, personal data, external content, rules of the AI providers.
- [seo](_docs/metodo/seo/SKILL.md) — A public page of a site is created or changed (any project): base SEO rules and their automatic check.
- [ux](_docs/metodo/ux/SKILL.md) — An interface is designed or changed (any project): graphic system and shared dictionaries, usability, readability for all, responsive, proofs.
- [kernel-fla](_docs/metodo/kernel-fla/SKILL.md) — The architecture of the code is designed or reviewed: Kernel (stable core, independent modules) and the 5 FLA principles. It applies to any project and language.
- [standard-codice](_docs/metodo/standard-codice/SKILL.md) — Code is written: rules per language (PHP/Laravel, Python/FastAPI, Vue) and cross-cutting rules.

The Plan of Plans (all projects, with their costs) is built with `sh _infra/metodo/lancia.sh _infra/piano/gen_piani.py`.
<!-- strati:fine -->

## License
The Metodo is by Amar Amoretti and is free of charge, with mandatory attribution: texts CC BY 4.0, scripts MIT. See `LICENSE`.
