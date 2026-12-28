# BRIEF SESSION — Template for Claude work sessions

> Metodo Yaoki R04, point M.12. Usage rules: `_docs/metodo/lavoro/SKILL.md` and `_docs/metodo/regia/SKILL.md` Rule 2.
> The Direction copies the «template» block into the start message of the work session (or into a file outside the repository),
> fills only the «to fill in» (point, criterion, files, proofs) and runs `sh _infra/metodo/lancia.sh _infra/metodo/controlla_brief.py <file>`:
> with code 3 the brief does not start. The fixed rules stay in every copy: the work session reads only the brief.
> Same sections as the brief of external AIs (`_docs/metodo/collaborazione-ia/BRIEF.md`), so the same check applies to everyone.

~~~markdown template
# BRIEF «to fill in: SIGLA» «to fill in: ID» — for «to fill in: model, e.g. claude-sonnet-5-5»

> Written by: Direction «to fill in: project», «to fill in: dd/mm/yyyy». Approved by the pilot: «to fill in: dd/mm».
> Read the whole brief before starting. This brief plus the core `AGENTS.md` apply: nothing else to look for.
> Your work is «proven» only with the proofs below; «verified» is declared only by the pilot.

## ID and criterion
- ID — title: «to fill in: e.g. C.3 — Search contacts by name»
- Criterion (one line, approved by the pilot): «to fill in: an observable behaviour»

## Minimal context
«to fill in: at most 10 lines. What exists today, why it must change, where the code is. No history.»
Connectors: this session does not use documents, charts, browser or computer control, except «to fill in: what is needed, or "none"» (M.7).

## Pieces to reuse (mandatory)
The code is not copied (G.43). Use these pieces that already exist; do not write another one that does the same thing:
- «to fill in: components, composables, functions or classes by name and path, or "none: point without code"»
If you need a piece that is not there or that does almost the same thing as one of these, stop and ask the Direction.

## Allowed files
You may create or modify **only** these files (exact paths from the repository root):
- «to fill in»
- **your** row of the ACCEPTANCE list (state, date, proofs): no other row.

## Forbidden files
Beyond every file not listed above, never touch:
- the other rows of the list, the Route, the Plans (`PIANO-*`), `AGENTS.md`, `CLAUDE.md`, the `_docs/metodo/` modules;
- hooks, guards and CI (`.githooks/`, `.github/`, `_infra/metodo/guardia*`);
- `.env` files, keys, passwords, tokens: do not open them and do not copy them;
- «to fill in: forbidden files specific to this point, or "nothing else"»

## Allowed commands
You may run only:
- `git worktree add .claude/worktrees/<ID> -b claude/<progetto>-<ID> <main>` (then work only inside that folder; the main branch is `main` or `master`: check with `git symbolic-ref refs/remotes/origin/HEAD`), `git add <file>` (only the allowed files, one by one), `git commit`, `git diff`, `git status`;
- «to fill in: test commands for the point, exact»
- the clean round or the full suite (`sh _infra/metodo/lancia.sh _infra/metodo/suite.py` in the Metodo) **only with the Direction's go-ahead**, once, at the end of the point.
Never: push to the main branch, merges, force-push, deploy, `--no-verify`, commands that delete data or history.

## What not to do
- Do nothing that the brief does not ask: no redesigns, refactoring, features or extra «improvements».
- Do not remove docblocks, comments, translated texts (`$t()`); do not change interface strings without IT/EN.
- Do not skip or modify automatic checks (hooks, tests, CI): if a check blocks, fix the work.
- Do not delete or overwrite anything outside the files of the point: before every deletion ask the Direction and wait for the answer (R.7).
- Do not write "completed", "resolved", "100%": write what you did and what you tried.
- Do not guess: if the brief is not enough, stop and ask the Direction with a direct message.
- Do not start other sessions; do not merge your branch: the Direction merges it.
- «to fill in: prohibitions specific to this point, or "nothing else"»

## Expected delivery
1. The branch `claude/<progetto>-<ID>` with your commits; every commit has the line `Punto: <ID>`.
2. Your row of the list brought to `provato`, with the proofs and the date.
3. A direct message to the Direction that starts with «NOTE FOR THE DIRECTION:» (Rule 9 of the Direction): done, not done, files touched, commands with the outcome, questions. Notes outside the repository.
4. Delivery form for this point: «to fill in: branch and expected commits»

## Required proofs
1. Before the code: a test that reproduces the criterion and **fails**: its red output goes in the note.
2. After the code the same test passes. Commands to run and whose output must be attached:
   - «to fill in: exact commands»
3. At the end of the point, with the Direction's go-ahead, the full suite or the clean round: its report goes in the row (`suite:`, `giro:` or `ci:`, G.34).

## Attribution
Every proof and every commit says who produced it: `ia:«to fill in: model»` in the row
and the `Co-Authored-By` line of the model in every commit.
~~~
