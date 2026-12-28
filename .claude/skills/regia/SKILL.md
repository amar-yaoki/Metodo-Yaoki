---
name: regia
description: "Direction session: Supervisor above the Directions, one direction per project, work sessions, Route, urgencies, goal 8+, messages with LETTO."
---
<!-- GENERATED from _docs/metodo/regia/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# DIRECTION — One direction per project, one source of state, short work sessions

> Module of the Metodo Yaoki. Defined: 09/10/2026 (R03). Author: Amar Amoretti.
> Born from a real case (07–09/10/2026): sessions started in a chain, state in six documents that contradicted each other, nobody with the overview.

---

## Rule 1 — One Direction session per project

- Every active project has **one** Direction session, permanent. Its name is `<Progetto> — Regia`.
- One whole suite at a time per PC, with `una_suite.py` (G.53). A push to `main` that carries `_infra` or `.githooks`, from any Direction, needs the complete suite green on those commits and the pilot's ok (G.54).
- The Direction **does not write code**. It keeps the ACCEPTANCE list and the Plan, writes the briefs, checks the proofs, publishes the Plan.
- Only the Direction adds points, changes the order, opens and closes work sessions.
- If the Direction grows too long, a new one is opened that restarts **only from the files** (Rule 6). No state lives in the conversation.

## Rule 2 — Work sessions: one per point, short, closed at the end

- A work session does **one single point** (or a tight group decided by the Direction), so that the context of the Direction stays free.
- Small and close points of the same area (N.20, M.9): 2–3 in one session, with a brief from the template `_docs/metodo/lavoro/BRIEF-SESSIONE.md` (M.12), one branch, one round or one suite and one note; every point keeps its test that before fails and its row.
- Basket of the touch-ups (M.19): a small and non-critical touch-up has `cestino` in the Proofs and leaves together with the others (one branch, one round, one deploy) when they are 10–20 or with the first big round; each one keeps test and row. The Plan counts them.
- Tokens to the product (N.45): the consumption of the process (Direction, analysis, censuses, Metodo) stays below 30% of the weekly consumption, measured with `get_usage` at the closing of every session; read-only, measurement, census and analysis use the cheap model, the expensive model only the Direction and the difficult project work.
- Only the Direction starts it, **with the pilot's ok**, in its own worktree, never in the shared root (G.25). At most **one** active per area.
- A session without interface starts without the connectors it does not need (documents, charts, browser, computer control): written in the brief, switched off where the app allows it; the saving is measured with the context at the start (M.7).
- In its row it updates state, proofs and date. A new problem it writes in the final note: it does not add it to the list itself.
- After the pilot's verification the Direction **archives** it; with «NON approvato» the same session restarts, which still has the context.

## Rule 3 — Life cycle of a point

| Step | Who | What |
|---|---|---|
| 1 | Pilot | Approves the point in the Plan (or says "approved" to the Direction) |
| 2 | Direction | Writes the brief: criterion, files, required proofs, what not to touch; with the pilot's ok starts the work session |
| 3 | Work | Test that fails → correction → proofs → row updated (state `provato`, Proofs column) → note to the Direction |
| 4 | Direction | Checks the proofs (commit, CI, test), commits the list, asks for the verification; regenerates the Plan once per group of changes, not at every row (M.10) |
| 5 | Pilot | Verifies (in production when needed) |
| 6 | Direction | Marks `verificato` with the date, closes the work session |

## Rule 4 — A single source of state

See `AGENTS.md` §1.

## Rule 5 — Urgencies lane

- At the top of the list there is the **Urgencies** section: serious errors (security, data loss, production stopped) just found, by anyone.
- The Direction puts them there at once, with criterion and state `da approvare`; the pilot decides whether they go before the rest.
- An urgency follows the normal cycle (Rule 3).

## Rule 6 — Start (or restart) of a Direction

1. Read `CLAUDE.md`, this module, the `CLAUDE.md` of the project.
2. Read the short view of the list (`sh _infra/metodo/lancia.sh _infra/metodo/vista_corta.py <lista>`, N.22; a verified row is opened only if needed), open the Plan (`sh _infra/metodo/lancia.sh _infra/metodo/myaoki.py <cartella>`) and follow the settings of the project in `.metodo/impostazioni.json` (N.14).
3. List the linked work sessions and their state; close the verified ones.
4. Tell the pilot, in a few lines: urgencies, what awaits his verification, what is in progress, next proposed point.

## Rule 7 — Quality goal: 8+ in every area, measured with hardness

- At the top of the list there is the table **Goal 8+**: for every area today's mark, the goal (8 or more), the points that lead to 8 and **how it is measured**.
- The marks are given **only with measurements** (dependency audit, lint, coverage, headers, Lighthouse, counts), never by impression; measurement and date are in the critique document (`CRITICA-<SIGLA>-Rnn`).
- The Direction **re-measures at every change of phase** and updates the table. An area below 8 keeps its points open; an area is not declared at 8 until the measurement says so.
- The critique is **hard and frank**: what is wrong is written even when it is uncomfortable (also on the process and on the work of the AIs themselves), with the number that proves it.
- The Direction answers the warnings of the Plan: marks older than 30 days (G.48), lowest area outside the Route (G.50), measures without `misura_aree.py` (G.51) or standing still (G.52). A point that is not valid in the table blocks the commit (G.49).

## Rule 8 — The route is written, not remembered

- At the top of the list, after the Goal 8+ table, there is the **Route** section: the order of work decided by the pilot, in numbered steps.
- The Direction always proposes the **next point of the Route**; one goes before only with an **urgency** (Rule 5). Only the pilot changes the Route, and the Direction rewrites it at once in the list.
- Every phase of the Route contains at least one point of the **area with the lowest mark** (measurements of the Goal 8+): the Direction proposes it to the pilot when writing the phase, without changing the Route by itself.
- The new points found during the work enter their phase as `da approvare`: **they do not change the Route** until the pilot decides.
- When a new rule asks something of the projects (a file, a hook, a copy), the Direction of the Metodo adds it to the `REGOLE` register of `_infra/metodo/regole_progetti.py` in the same point: so it appears in the Plan of the projects that do not apply it (G.23).

## Rule 9 — Every message has a read confirmation (N.7)

- The notes between work session and Direction **always pass with a direct message** (SendMessage), even those written halfway through the work: the final note arrives truncated, the notes in the middle of the conversation do not arrive.
- Whoever receives answers **at once** with a message that begins with **«LETTO»** and cites in one line what it received.
- Then the Direction **executes** (row of the list, Plan) and says it to the pilot **with the proof**, that is the commit. The pilot does not have to check whether things have been marked.
- A message that begins with «LETTO» **is not confirmed**: no infinite loop.
- The last message of a work session begins with **«NOTE FOR THE DIRECTION:»**.
- Messages to the pilot, briefs and PRs cite a point as **«ID — short title»** (≤ 6 words, e.g. «N.10 — Code always with title», «PR #n — title»), never the code alone (N.10).
- Easy mode, default: every message to the pilot is short and, for every point or decision, gives in order «ID — title», a one-line explanation, a simple metaphor written directly, without the label «Metaphor:» and the decision to take (one single question at a time). The detailed mode only on the pilot's request (G.22).
- Check: `sh _infra/metodo/lancia.sh _infra/metodo/controlla_letto.py` lists the received messages without «LETTO». It sees only the Claude sessions of this PC; the external AIs deliver with the channel of the AI phase.

## Rule 10 — Supervisor above the Directions (N.9)

- Hierarchy: **Supervisor** → one **Direction** per project (Rule 1) → **work sessions** (Rule 2).
- The Supervisor is opened **on request** of the pilot, for a question on the whole of the projects; answered, it closes.
- **It reads only the Plan of the Plans** (`_docs/piano/PIANO-DEI-PIANI.html`, generated by `_infra/piano/gen_piani.py`). It keeps no states: the source remains the list of every project (Rule 4).
- It brings the requests between projects **to the right Direction**, which writes them in its list as `da approvare`; a request between projects is never written directly in the list of the other.
- The Supervisor **does not write in the lists**, **does not open sessions** and does not write briefs.
- **No forks** (copies of the context of another session): under the Direction only clean work sessions, with a brief.
- **Fixed names** of the sessions: «Supervisor», «<Progetto> — Regia», «<Progetto> — <ID>» (e.g. «Product — C.3», «Metodo — N.9»).

## Rule 11 — The code is not copied (G.43, «AI-Slop prevention»)

- A copy between two modules is the signal that a piece is missing in the Kernel: the Kernel says what exists only once, the guard enforces it.
- Three types of copy: literal, almost equal (names changed), reasoned (the same thing written in two ways). The first two are blocked by the machine (`_infra/metodo/non_copiare.py`, rules of the project in `.metodo/copie.json`); the third one is not.
- Census of the reasoned copies: before the first block on a module, a read-only session lists the things that the module does in more than one way (where, how many times, which piece remains); the copies become points `da approvare` for the Kernel, not work of the block.
- Every brief has the section «Pieces to reuse (mandatory)»: the existing pieces by name and path, taken from the Kernel and from the census. If the session wants a new one that resembles a listed one, it stops and asks.
- The unifications are done in two steps: first the copies are removed with no visible changes, with the existing tests green and not modified; then the visible changes, each approved by the pilot.
- A new copy is admitted only with the line «Copia ammessa: reason» written by the pilot in the commit.
