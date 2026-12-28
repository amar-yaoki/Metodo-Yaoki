---
name: kernel-fla
description: "The architecture of the code is designed or reviewed: Kernel (stable core, independent modules) and the 5 FLA principles. It applies to any project and language."
---
<!-- GENERATED from _docs/metodo/kernel-fla/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# KERNEL and FLA — architecture of the code

> Two ideas, one single direction: **avoid breakages**. The Kernel says what must never change;
> FLA says how to write the code around it. Complete examples and history: `_docs/FLA.md` (it will become a chapter of the Manual).

## Kernel — stable core, independent modules

- **Kernel**: few sure primitives on which everything leans. Everything else is a **replaceable shell**.
- **Modules as independent and functional as possible**: if one breaks, the others do not notice.
- The two halves serve together: without a stable core, «independent» modules copy each other's data or hook up in secret.

Kernel invariants (every project writes them in its `KERNEL.md`, K.1):
1. **Stable and immutable IDs**: every object has an ID that never changes. The data bind to the ID, **never to a name** that may change.
2. **Versioned data schema**: never modify the schema in place; only explicit migrations.
3. **Explicit contracts between modules**: a module uses another only through its contract (API, service, event). **No module reads or writes the database of another module.**
4. **Pure logic at the centre**: the calculation rules are pure functions, tested without a database (FLA 2).

The kernel **is not touched without declaration and test**: the commit has the line `Kernel: <motivo>` and at least one test file (K.1).
If the **invariants** change, an ADR is also needed, cited in the message (`ADR-012`). Pilot's decision of 13/10/2026.

### KERNEL.md — template (in the root of the project repository)
The sections with `##` have these exact names: the machine reads them. The paths go between backticks and accept `*` and `**`, so they apply to any language.

```
# KERNEL — <project>
## Invariants
1. Stable IDs: … (which objects, which field)
## Modules and boundaries
| Module | Owns | Talks with (contract) |
## Kernel files
- `app/Services/Payout*.php`
- `database/migrations/**`
## Tests
- `tests/**`
## Unique components
- `src/ui/Composer.vue` — mounted in: `src/views/Mail.vue`, `src/views/Contact.vue`
## Check
- Blocking from: YYYY-MM-DD   (7 days after the check arrives: before that it only warns)
```

- **Check:** `.metodo/controlla_kernel.py` in the repository: copy **generated** by `sh _infra/metodo/lancia.sh _infra/metodo/controlla_kernel.py --copie --scrivi`, never by hand.
  - Hook commit-msg: the template below, in `.git/hooks/commit-msg`, executable (`chmod +x`). Code 3 is the block.
  - CI: `python .metodo/controlla_kernel.py --range`. Every commit is judged on its date.

```bash
#!/bin/bash
PY="$(command -v py || command -v python3 || command -v python)"; PY="${PY:-py}"
"$PY" .metodo/controlla_kernel.py "$1"
[ $? -eq 3 ] && exit 1
exit 0
```
- **Do not worsen (G.15):** in the pre-commit and in the CI of the project, after the kernel check, `python .metodo/non_peggiorare.py . --base origin/main` (copy of `_infra/metodo/non_peggiorare.py`; thresholds in `.metodo/soglie.json`); code 3 is the block.
- **Without `KERNEL.md`**, or with a path that no longer finds files: warning.
- **Plan:** lists the kernel commits of the last 30 days, «to be seen by the pilot».
- **Limit:** a test in the commit is **a brake, not a proof**. The proof remains the «red first» in the row of the point.
- **Dependencies between modules:** the measurement is added by each project, for its language (as A.4).
Examples: an online game → PayoutCalculator, RoundStateMachine. A product with custom fields: data bound to a name detach when the name changes (invariant 1 violated).

## FLA — Functional Layered Architecture (5 orthogonal principles, June 2026)

### 1. Pragmatic Layered Architecture — «where do I put this code?»
- Three layers: **Controller → Service → Model/Repository**. No over-engineering (DDD, hexagonal, Clean: too much for small teams).
- **Controller**: routing and response only. Max 30 lines. Zero logic.
- **Service**: all the business logic, with docblock; testable and replaceable.
- **Interface** only where there is real variability, not for every class.

### 2. Functional Core / Imperative Shell — «how do I test the logic without the database?»
- **Core**: pure functions, zero side effect, zero database. Immediate tests (< 100 ms).
- **Shell**: database, network, files, events: the side effects stay only here and call the core.
- It is the «code» side of the Kernel: the core is the part that does not break.

### 3. Strategy + OCP at 100% — «how do I add without breaking?»
- Open to extension, closed to modification. A new variant = **1 new file + 1 registration line** (registry).
- **Rule: a `match`/`switch` on a type that can grow violates OCP.**
- Permissions: never check the role, always the permission.

### 4. MinQuery — «why is the request slow?»
- Touch the database as little as possible per request.
- Settings loaded once per request and read N times; cache on expensive queries and on external calls.
- **Indexes** on every column used in filter, join, ordering. **Never queries inside a loop** (N+1): eager loading.

### 5. JSON in the database — «is another table really needed?»

| Case | Rule |
|---|---|
| Fixed data that are searched (state, date, user) | dedicated column with index |
| Data with variable structure that are not searched (e.g. predictions of a game) | JSON column |
| **User-defined fields**, searched and sorted | JSON with key = **stable ID of the field** (never the name); types checked on read and write by **a single access point** of the code; indexes in the JSON only when a measurement asks for them (MinQuery). If the measurement is not enough: separate table of values, with an ADR |

Source: the decision on custom fields by ID and a real case of data bound to a name.
