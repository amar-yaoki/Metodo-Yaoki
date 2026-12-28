---
name: operazioni
description: Deploy, production, checks after the deploy, monitoring, incidents.
---
<!-- GENERATED from _docs/metodo/operazioni/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# OPERATIONS — Production, deploy and monitoring

> Module of the Metodo Yaoki. Defined: 06/10/2026 (R02). Author: Amar Amoretti.
> Born from a real case (September–October 2026): backend killed for memory **every minute for 3 days**,
> chatbot widget **never published**, Gmail **disconnected** after 7 days — all discovered by chance.
> Principle: **a problem in production must be seen by an automatic check, not by the user.**

---

## Rule 1 — A single deploy command, always the same

- Every project has **one and only one** deploy command, versioned in the repo (e.g. `app/deploy/deploy.sh`).
- Minimum sequence: block against parallel deploys → DB backup → build → migrations → start → **post-deploy check** (Rule 2) → automatic rollback if it fails.
- No "old" deploy script stays on the server: it is removed or becomes a pointer to the official command.
- Memory and documents indicate **the exact command**; if a document and the server do not coincide, the server wins and the document is corrected at once (ALCOA: Accurate).
- Clean round (G.26, G.27): `sh _infra/metodo/lancia.sh .metodo/tipo_giro.py <repo> --base <ramo>` decides «leggero» only if all changed files are in the list `.metodo/giro.json`, otherwise «completo»; the deploy accepts only a report `tipo: completo`, `esito: VERDE` on the exact commit (`--verifica-rapporto`, code 3 = no); one full round per branch, on the commit to merge (G.38), not one per proof. A Windows block (Smart App Control) is «RED because of the environment, not the code» (`--ambiente <log>`): no automatic change of security.
- Tested rollback (N.44): every project in production has a command to go back to the previous commit, really tested at least once per group, with the time measured in the proof.

## Rule 2 — Automatic post-deploy check (smoke check)

Every project has in the repo a **list of checks** run at the end of every deploy (e.g. `deploy/smoke.sh`): if one fails, the deploy has failed.

| What | Example |
|---|---|
| The API answers | `GET /api/v1/...` health → 200 |
| The public pages answer **with the right type** | `/privacy` 200; `/brand/logo.svg` → `image/svg+xml`; `/widget/chat.js` → `javascript` (not `text/html`) |
| The new bundle is online | hash of `index-*.js` equal to the one just built |
| Migrations aligned | `alembic current` = head of the repo |
| No process killed after the start | no "Killed process" / OOM in the kernel log after the deploy time |

> Lesson: "it answers 200" is not enough — a SPA answers 200 with `index.html` even to a missing file.

## Rule 3 — Continuous monitoring (what must raise an alarm)

| Signal | Threshold | Example of a real cause |
|---|---|---|
| Process killed / repeated restarts | ≥ 1 OOM, ≥ 3 restarts/hour | Container with little memory (real case 30/09) |
| Connector/integration in error | error > 1 h | Expired OAuth token (real case 04/10) |
| Recurring job that does not complete | 3 runs in a row without "completed" | Sync interrupted by timeout (real case) |
| Application errors | spike on Sentry | — |
| Backup | daily backup missing or not restorable | — |
| Certificates / tokens / keys | expiry within 14 days | GitHub token, OAuth, SSL |
| Disk / memory of the server | > 85 % | — |

- The alarms arrive **to the pilot** (e-mail or notification), they do not stay in a log.
- Every real alarm becomes a point in the ACCEPTANCE list, with its criterion.

## Rule 4 — Declared and motivated resource limits

- Every container has memory/CPU limits **written in the compose with the reason** (e.g. "4 workers ≈ 420 MB at rest").
- Jobs that read external data (mail, files, web) have **size and time limits** and **save their progress** at every step (an interruption does not lose the work).

## Rule 5 — Incident register

- Every production incident goes in the project's incident register: **what, when, impact, cause, correction, prevention**.
- The "prevention" is always a new automatic check (Rule 2 or 3), not just "we will be careful".

## Rule 6 — Fixed permission for the clean round

- Every project has in Claude's permissions a fixed rule that allows running its clean round (for example `py deploy/giro_pulito.py <commit>`: temporary folder, no deploy and no merge).
- The permission is added by the pilot by hand; `regole_progetti.py` only checks that it is there.

## Rule 7 — Urgent fix without a green proof

A small, urgent commit with no green proof because of flaky tests not related to the change (G.46). Allowed paths, written in the point's row:
- **More rounds on the same commit.** Proofs: the tests touched by the change are green; the only red ones are already registered as flaky in a row of the list. The pilot decides, even beyond the 2 red rounds; the deploy starts only with a green round.
- **Data remedy, without a deploy.** Proofs: backup first; the exact command written in the row. The pilot decides, with the ok before the command.
- The gate of the deploy script (`--verifica-rapporto`) is never bypassed: no reports written by hand, no deploy outside the script.

## Rule 8 — Rerun of the red e2e tests only

Local round red only for e2e tests (G.47): rerun only the failed tests 10 times, on the same commit, in the same copy and with the same test database.
- 10/10 green: green round; the test is marked flaky in the report (`instabili`) and a diagnosis row stays open in the project's list (`diagnosi`).
- Even one red, fewer than 10 reruns or another commit: red round.
- `--verifica-rapporto` accepts only such reports (`rilancio_commit`, `rilancio_giri`, `rilancio_verdi`); the rerun does not count as a new round in the cap of 2.
