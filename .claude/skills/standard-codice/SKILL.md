---
name: standard-codice
description: "Code is written: rules per language (PHP/Laravel, Python/FastAPI, Vue) and cross-cutting rules."
---
<!-- GENERATED from _docs/metodo/standard-codice/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# Code standards — Universal

> Extracted from the technical README of the first project (section 9). R02 06/10/2026: added Python/FastAPI sections (stack of the new products) and cross-cutting rules on clients, external content, limits.
> Valid for ALL projects. Mandatory.
> Goal: "2 humans + 2 different AIs can work on the same codebase without losing context."

---

## PHP — Controller

```php
/**
 * Registers a new player.
 *
 * Validates the data, creates the user through RegisterService,
 * assigns the player role and returns token + profile.
 *
 * @param  RegisterRequest $request  Validated data: name, email, password, nickname, privacy_accepted
 * @return JsonResponse              201: {user, token} | 422: validation errors
 */
public function store(RegisterRequest $request): JsonResponse
{
    $result = $this->registerService->register($request->validated());
    return response()->json($result, 201);
}
```

---

## PHP — Service

```php
/**
 * Registers a new player in the system.
 *
 * Runs in a DB transaction: creates User, UserProfile, Wallet.
 * Raises the UserRegistered event (listener: welcome email, audit log).
 *
 * @param  array $data  Data validated by the RegisterRequest
 * @return array        {user: User with roles, token: string}
 * @throws \Throwable   If the transaction fails
 */
public function register(array $data): array
```

---

## PHP — Migration

- Inline comments on every non-obvious field
- Explain constraints, defaults, and the reason of the choices

```php
$table->char('country_code', 2)->nullable()->default('IT'); // ISO 3166-1 alpha-2
$table->string('state_province', 100)->nullable();          // "CA" for California, "MI" for Milan
$table->timestamp('privacy_accepted_at')->nullable();       // NULL = not accepted yet
```

---

## Python — FastAPI (route, service, script)

- **Thin route**: validate input (Pydantic), call the service, return; no queries or business logic in the route.
- **Service layer** (`app/services/`): the business logic; pure functions where possible (FLA Principle 2).
- **Mandatory docstring** on every public function/class (blocked by the pre-commit); in English, one line that says *what* it does.
- **Pydantic schemas** for every input: maximum lengths, formats, allowed values; for partial updates `exclude_unset` (a field not sent is never zeroed).
- **Errors** with code and translatable message (`AppError(status, CODE, fallback)`), never bare strings to the user.
- **Time**: single helpers for UTC (`utcnow`), never `datetime.utcnow()`; the dates exposed to the frontend have the time zone.
- **Background jobs**: lock against parallel runs, time budget, saving of progress at every step.
- **Migrations** (Alembic): one per change, with a docstring that explains the why; models = migrations (`alembic check` in CI).

```python
@router.put("/contacts/{contact_id}")
async def update_contact(contact_id: int, req: ContactUpdate, user: User = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    """Update only the fields sent by the client (partial update)."""
    return await contacts_service.update(db, user, contact_id, req.model_dump(exclude_unset=True))
```

---

## Vue — Component

- Comment at the top of `<script setup>`: purpose, state (Pinia store), permissions, notes
- No business logic — everything through the API

```vue
<script setup>
/**
 * PlayerProfile.vue
 *
 * Shows the full profile of the player and lets them edit it.
 * The data are loaded from the API /api/v1/profile.
 *
 * State: profileStore.profile (Pinia)
 * Permissions: only for authenticated users (navigation guard in the router)
 */
</script>
```

---

## API routes — mandatory comments

- Comment above every route: method, auth, query params, response format

```php
// GET /api/v1/admin/players
// Auth: Bearer token, role admin or operator with the permission 'view players'
// Query params: ?search=&country=&status=active|blocked&page=1
// Response: { data: Player[], meta: { current_page, total, per_page } }
Route::get('/admin/players', [PlayerController::class, 'index']);
```

---

## Cross-cutting rules

- Permissions: FLA 3; other: `AGENTS.md` §4, `operazioni` Rule 4.
- **Communication between modules**: through events, not direct calls
- **Frontend i18n**: `$t('chiave')` — never strings hardcoded in the local language
- **Backend i18n**: `TranslationService::forUser('chiave', $user, 'fallback')` — never hardcoded strings
- **API addresses in a single place** (R02): the API paths in the frontend come from a single source (e.g. `services/api`), never prefixes written by hand in scattered places (lesson of a real case)
- **No mute command** (N.28): a command that can last more than ~2 seconds writes to stderr the phase, the progress (how many done out of how many) and the elapsed seconds, at least every ~2 seconds; stdout, `--json` and the written files stay the same. In the Metodo `_infra/metodo/avanzamento.py` is used (`fase`, `passo`, `fatto`); the copies that go to the projects receive only a function, never the module
- **Scripts in UTF-8** (N.40): the scripts of the Metodo print in UTF-8 (`sys.stdout.reconfigure(encoding="utf-8")`): on Windows a character like «↔» does not make a check crash; a test finds the scripts that do not do it
