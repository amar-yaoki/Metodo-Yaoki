---
name: nuovo-progetto
description: "A new project is created (or an existing one is brought into the Metodo): folders, initial ACCEPTANCE list, hooks, KERNEL.md, level 4 .claude/, copies of the core and of the skills."
---
<!-- GENERATED from _docs/metodo/nuovo-progetto/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# NEW PROJECT — From the empty folder to the first point of the list

> Module of the Metodo Yaoki. Defined: 18/10/2026 (last module of the R04 proposal). Author: Amar Amoretti.
> It is a list of steps: the detail of each step is in its module and is not copied here.
> It also applies to a project that already exists and enters the Metodo: the missing steps are done.

---

## Rule 1 — First the decision, then the folders

- A new project is decided by the pilot. The Direction of the project is born with it (`_docs/metodo/regia/SKILL.md` Rule 1, Rule 6).
- It is given a **code** (2–4 letters, e.g. ALFA, SH) and, if the project is in the root of the Metodo (`PJ-*`), a row in the register `_docs/PROGETTI.md`: code, name, stack, path. The state of the project does not go in the register: it is in the list (Rule 3).
- Stack of new products: the one decided by the pilot, unless a reason written in an ADR (`_docs/metodo/documentazione/SKILL.md`).

## Rule 2 — Folders and CLAUDE.md

See `_docs/metodo/struttura/SKILL.md`, «Single project structure».

## Rule 3 — Initial ACCEPTANCE list and Plan

- Without a list a project has no Plan and no state. File: `PJ-<nome>/docs/internal/ACCETTAZIONE-<SIGLA>-R01-<gg_mm_aaaa>.md`.
- Format of the rows and states: `_docs/metodo/lavoro/SKILL.md` («Standard format of a points list»).
- At the top, in order (`_docs/metodo/regia/SKILL.md` Rules 5, 7, 8): **Goal 8+**, **Route** (written by the pilot), **Urgencies** (even empty).
- Goal template: title `## Obiettivo 8+ — voto per area (misurato il gg/mm)`, columns `Area | Oggi | Obiettivo | Punti che portano a 8 | Come si misura`. «Oggi» is a number: until an area is measured the Plan warns, and the first measurement is one of the first points.
- The first points are the ones of this list that are missing (hooks, KERNEL.md, deploy), each with a criterion and state `da approvare`.
- Plan: `sh _infra/metodo/lancia.sh _infra/piano/gen_piano.py PJ-<nome>`. The Plan of the Plans finds it by itself (`_infra/piano/gen_piani.py` reads every `PJ-*` with a list).

## Rule 4 — Code repository: core, skills, hooks

- Copies of the Metodo in the repository (core `AGENTS.md`, skills, `controlla_kernel.py`, `tipo_giro.py`), for any project even outside the root: `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <PJ-cartella> --allinea --conferma`. For the `PJ-*` of the root: `sh _infra/metodo/lancia.sh _infra/metodo/gen_agents.py --scrivi` copies `AGENTS.md` into every `PJ-*/app` with Git. Skills: `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py --scrivi` (into `.claude/skills/`). The commit is made by whoever keeps that repository; without `--scrivi` the two scripts check that the copies are fresh.
- The same command copies into `.metodo/` the guards of the Metodo (guardia, guardia_prove, guardia_stati, guardia_cartella, their patterns and `guardia.json`): they run in the project without the root of the Metodo. If the project has no hooks, it writes the two model hooks `deploy/hooks/pre-commit` and `commit-msg` that call them; if it already has them, it does not touch them and says what to add. The report card (`--applica`) gives ✓ only if the installed hook really blocks a wrong case.
- Pre-commit of the project in `deploy/hooks/pre-commit`, installed in the repository: `_docs/metodo/sessione-memoria/SKILL.md` («Pre-commit hooks of the projects»). If it blocks, the work is fixed (`AGENTS.md` §5).
- Secrets: never in the repository, `.env` ignored by Git, values only in the password manager (`_docs/metodo/sicurezza/SKILL.md`).
- Code rules for the chosen language: `_docs/metodo/standard-codice/SKILL.md`.

## Rule 5 — KERNEL.md from the first day

See `_docs/metodo/kernel-fla/SKILL.md`, «KERNEL.md — template».

## Rule 6 — Level 4 `.claude/` only when needed

See `documentazione` Rule 6.

## Rule 7 — Production and public pages

See `AGENTS.md` §7.

---

## Final check (the project is in the Metodo when)

- [ ] row in `_docs/PROGETTI.md` with code and path (only projects in the root of the Metodo)
- [ ] `PJ-<nome>/CLAUDE.md` that recalls the core
- [ ] list `ACCETTAZIONE-<SIGLA>-R01` with Goal 8+, Route, Urgencies; Plan generated
- [ ] `AGENTS.md` and skills fresh in the code repository (the two scripts without `--scrivi` say «fresh»)
- [ ] pre-commit installed; `KERNEL.md` written
- [ ] `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <PJ-cartella> --applica`: the complete report card, rule by rule; every ✗ is fixed or becomes a point of the list (the proposed rows are already ready, `--scrivi` saves them in `_docs/proposte/`)
- [ ] in detail, `sh _infra/metodo/lancia.sh _infra/metodo/regole_progetti.py <PJ-cartella>` from the root of the Metodo: ✓ for every rule that asks something of the project (folders and CLAUDE.md, preview, smoke check, resource limits, accessibility, manual if the project is «large», permission of the clean round). The permission of the clean round in Claude's permissions is added by the pilot by hand
- [ ] `sh _infra/metodo/lancia.sh _infra/metodo/controlla_checklist.py <repository> --registro`: rows of the pilot to sign. Every ✗ is fixed or becomes a point of the list
- [ ] commit and push of the documentary repository with only the files of the project, by name
