---
name: sessione-memoria
description: Opening, during and closing of a session; commit; messages between sessions; memory and backup.
---
<!-- GENERATED from _docs/metodo/sessione-memoria/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# SESSION — Opening, work and closing of an AI session

<!-- Rev: R01 2026-10-12 -->

## Session opening
1. Read the core `AGENTS.md` (Claude Code loads it by itself through `CLAUDE.md`)
2. Read the CLAUDE.md of the specific project and the settings of the Metodo (`.metodo/impostazioni.json`, N.14): metaphors, Easy or detailed answers, language, spending cap; if the file is missing, `sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella>` proposes it (N.15, `/myaoki`). They never loosen production, «verificato», secrets, personal data
3. Read the current ACCEPTANCE list of the project (single source of state) — is it a Direction session? follow `_docs/metodo/regia/SKILL.md` Rule 6; is it a work session? read the brief and the row of your point
4. If another AI has worked on the project, read the interchange file in `_interchange/`

## During the session (periodically, before compactions)
- Save a summary of the session in `_backup-claude-memory/sessioni/SESSIONE-<data>-<tema>.md`
- Update the index `_backup-claude-memory/sessioni/INDEX.md` with a one-liner
- The summary contains: what was done, decisions taken, what remains to be done
- Cost (M.5): a line `Costo: <numero> <USD|EUR> · Punto: <ID>[, <ID>]` (several points: cost divided in equal parts); the Plan of the Metodo sums it per point and per phase
- Saving (M.6): at least one line `Risparmio: <consiglio>` with the measurement it is based on (e.g. «5-hour window at 74%», «context at 45%»), also at important passages; a suggestion without a measurement is worth nothing. The Plan of the Metodo warns for the summaries that do not have it (from 20/10).
- Codes (M.17): a line `Sigle G.30: <n>` with the blocks of the codes hook of the session, from `sh _infra/metodo/lancia.sh _infra/metodo/controlla_sigle_chat.py --conta` (the day, per session). If for 3 sessions in a row they are more than 1, the Direction proposes the hook that asks to rewrite only the lines with the code.
- Do it BEFORE the context is compacted, so that nothing is lost

## Session closing
1. Update the row of the point in the ACCEPTANCE list (state, date, proofs) and commit the list (the checkpoint is no longer written: R03). The Plan is regenerated and republished once per group of changes (M.10), not at every row; the list is always committed
2. Save/update session summary in `_backup-claude-memory\sessioni\`
3. Backup of Claude memory in `_backup-claude-memory/`
4. If interchange with another AI is needed, create/update the file in `_interchange/`
5. **Commit and push of the documentary repository** (see `_docs/metodo/struttura/SKILL.md`, section «Documentary repository»)
6. Consumption (N.45): `get_usage`, written in the line «Risparmio:» of the summary

## Messages between sessions (N.7)
- Notes, «LETTO», format: `_docs/metodo/regia/SKILL.md` Rule 9.
- The notes for the Direction go to the «parent» (the session that started the work session) or to the active Direction of the project, never to an id written by hand in the brief. Whoever takes over as Direction writes at once to every child session «I am the Direction now», with its own id (G.20).

## Commit: who did the work (P.12)
Every work commit on a point has in its subject the ID of the point (`fix(c10): …` or `… (C.10)`) and, at the bottom of the message, the line:

    IA: <modello> · <potenza>        e.g. IA: claude-opus-5-5 · high

In work commits also add the line `Punto: <ID>`: without it, the Plan does not know who worked on the point. **One commit per point** (the pilot 13/10): the guard reads a single line `Punto:`; several rows of the list together only with `Regia: <progetto>`.

The Plan of the project derives from it model, power, date and estimated duration (table «Who did the work»). A session that does not know its power writes only the model. Only numbers and names: never the text of the conversations (`_docs/metodo/sicurezza/SKILL.md` Rule 9). An external AI declares the model with the proof `ia:<modello>` in the row of the list.

## Pre-commit hooks of the projects (automatic enforcement)
Every project with Git has a pre-commit hook in `deploy/hooks/pre-commit` that blocks the commit if:
- Public/protected PHP methods without docblock
- Vue components without comment `/**` at the top of `<script setup>`
- Italian strings hardcoded in the PHP code (outside TranslationService)
- Public Dart classes without doc comment `///`

To install/reinstall: `cp deploy/hooks/pre-commit app/.git/hooks/pre-commit && chmod +x app/.git/hooks/pre-commit`
If the hook blocks: `AGENTS.md` §5.

The documentary repository of the Metodo has its hooks in `.githooks/` (secrets, guards of the Metodo): see `_docs/metodo/struttura/SKILL.md`.

## During the session — behaviour
- In the root of the Metodo (folder shared by all sessions) the branch is not changed: you stay on `main`. A work on a branch is done in a worktree, never with `git switch` or `git checkout` in the shared folder (G.18).
- The work sessions always work in a worktree, even without changing branch; in the shared root only the Directions stay, which make commits with `git commit -- <file>` after `git branch --show-current`. The guard `guardia_cartella.py` checks it at the commit (G.25).
- If you find non-compliant code, report it: `AGENTS.md` §4.

---

# Structure of Claude memory and backup

> How the persistent memory of Claude Code works, how to make a backup, how to sync between PCs.

---

## Where the memory is

```
C:\Users\<utente>\.claude\projects\C--Users-<utente>\memory\
  MEMORY.md          <- index (loaded automatically at every session)
  <tipo>_<nome>.md   <- single memory files
```

### Types of memory

Prefixes: `user_`, `feedback_`, `project_`, `reference_`.

---

## Mandatory backup

### When
- At the **end of every work session**
- Before moving the project to another PC

### Where
```
_backup-claude-memory/
  <data>\                            <- folder with the date of the backup
    MEMORY.md
    project_<nome>.md
    feedback_context_loss_priority.md
    ...all the memory files
```

### How
Copy the whole memory folder into `_backup-claude-memory\<data>\`.

---

## Sync between PCs

The user works on several PCs. The folder `_backup-claude-memory\` is copied by hand.
At the first start on a new PC:
1. Copy the most recent backup into the memory folder of Claude
2. Check that MEMORY.md is updated
3. Proceed normally

---

## Memory update rules

3. **MEMORY.md < 200 lines**: every entry is one line with link + summary under 150 char
5. **Absolute dates**: always convert relative dates ("Thursday") into absolute ones ("2026-07-03")
