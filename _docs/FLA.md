# FLA — Functional Layered Architecture

> Architectural paradigm adopted on all projects, present and future.
> Defined: June 2026. Author: Amar Amoretti.
> Complete reference document — update if the principles evolve.

---

## What it is

FLA is not a framework or a library. It is a set of **five orthogonal principles** to apply together, covering every aspect of a web application. It comes from practical experience: architectures such as DDD, Hexagonal or Clean Architecture are correct in theory but overkill for small teams. FLA takes the best of each and simplifies it.

| # | Principle | Problem it solves | Inspiration |
|---|---|---|---|
| 1 | Pragmatic Layered Architecture | "Where do I put this code?" | Simplified MVC |
| 2 | Functional Core / Imperative Shell | "How do I test the logic without touching the DB?" | Gary Bernhardt, "Boundaries" 2012 |
| 3 | Strategy Pattern + OCP at 100% | "How do I add a feature without breaking anything?" | SOLID (Open/Closed Principle) |
| 4 | MinQuery | "Why is the request slow?" | Direct experience with N+1 |
| 5 | JSON in DB | "Is another table really needed?" | Document-oriented thinking |

---

## General diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                        HTTP REQUEST                             │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                     CONTROLLER (max 30 lines)                   │
│  • Receives the request                                         │
│  • Validates input (FormRequest)                                │
│  • Calls the Service                                            │
│  • Returns the JSON response                                    │
│  • ZERO business logic                                          │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                     SERVICE (business logic)                    │
│  • Orchestration                                                │
│  • DB transactions                                              │
│  • Calls the Functional Core for calculations                   │
│  • Raises events                                                │
│  • Complete docblock (@param, @return, @throws)                 │
└──────────┬───────────────────────────────┬──────────────────────┘
           │                               │
           ▼                               ▼
┌─────────────────────┐     ┌─────────────────────────────────────┐
│   FUNCTIONAL CORE   │     │         IMPERATIVE SHELL            │
│                     │     │                                     │
│  Pure functions     │     │  DB::transaction()                  │
│  Zero side effect   │     │  WalletService::credit()            │
│  Zero DB            │     │  event(new XxxEvent())              │
│  Input → Output     │     │  Cache::remember()                  │
│                     │     │  Log::info()                        │
│  PayoutCalculator   │     │                                     │
│  RoundStateMachine  │     │  Only zone with side effects        │
│                     │     │                                     │
│  Test: 50ms, 0 DB   │     │  Test: Feature test with DB         │
└─────────────────────┘     └─────────────────────────────────────┘
           │                               │
           └───────────────┬───────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    MODEL / REPOSITORY                           │
│  • Eloquent / SQLAlchemy                                        │
│  • JSON columns for variable data (MinQuery principle 5)        │
│  • Eager loading with with() (MinQuery principle 4)             │
│  • Indexes on WHERE/JOIN/ORDER BY                               │
└─────────────────────────────────────────────────────────────────┘
```

---

## The five principles in detail

### Principle 1: Pragmatic Layered Architecture

**Three-layer structure, no over-engineering:**

```
Controller  →  Service  →  Model/Repository
```

**Rules:**
- **Controller**: routing and HTTP response only. Max 30 lines. Zero logic.
- **Service**: all the business logic. Testable, commentable, replaceable.
- **Interface**: only where real variability exists (e.g. GameInterface, WalletDriverInterface). Not for every class.

**What is NOT used and why:**

| Architecture | Why not |
|---|---|
| Full DDD | Too many layers, bounded context overkill for a small team |
| Hexagonal (Ports & Adapters) | Too many adapters/ports, over-abstraction |
| Clean Architecture (Uncle Bob) | 4+ layers (Entity/UseCase/Interface/Framework), too much for a team < 5 |

> If the team grows, the FLA structure migrates naturally towards these architectures. FLA does not burn bridges.

**Practical example:**

```php
// ✅ Controller — 5 lines, zero logic
public function store(RegisterRequest $request): JsonResponse
{
    $result = $this->registerService->register($request->validated());
    return response()->json($result, 201);
}

// ✅ Service — all the logic here, with a complete docblock
/**
 * Registers a new player in the system.
 *
 * Runs in a DB transaction: creates User, UserProfile, Wallet.
 * Raises the UserRegistered event.
 *
 * @param  array $data  Data validated by the RegisterRequest
 * @return array        {user: User with roles, token: string}
 * @throws \Throwable   If the transaction fails
 */
public function register(array $data): array
{
    return DB::transaction(function () use ($data) {
        $user = User::create([...]);
        $user->assignRole('player');
        event(new UserRegistered($user));
        return ['user' => $user->load('roles'), 'token' => $user->createToken('auth')->plainTextToken];
    });
}
```

---

### Principle 2: Functional Core / Imperative Shell

*(Gary Bernhardt, "Boundaries", 2012)*

The code is divided into two clear zones:

```
┌──────────────────────────────────────────────┐
│              FUNCTIONAL CORE                  │
│                                              │
│   Input (pure data)                          │
│       ↓                                      │
│   Calculation (pure function)                │
│       ↓                                      │
│   Output (pure data)                         │
│                                              │
│   • Does not know Eloquent/SQLAlchemy        │
│   • Does not write to the DB                 │
│   • Does not raise events                    │
│   • Does not make HTTP calls                 │
│   • Takes data, returns data                 │
│   • Test: pure unit, 50ms, zero setup        │
│                                              │
│   Examples: PayoutCalculator,                │
│           RoundStateMachine,                 │
│           PriceCalculator                    │
└──────────────────────────────────────────────┘
                    │
                    ▼
┌──────────────────────────────────────────────┐
│            IMPERATIVE SHELL                   │
│                                              │
│   • DB::transaction()                        │
│   • $round->update(['status' => 'resolved']) │
│   • WalletService::credit($userId, $amount)  │
│   • event(new RoundResolved($round))         │
│   • Cache::remember(...)                     │
│   • Log::info(...)                           │
│                                              │
│   Only zone with side effects.               │
│   Test: Feature test with a real DB.         │
└──────────────────────────────────────────────┘
```

**Practical example:**

```php
// ✅ Functional Core — pure mathematics, zero side effect
$result = PayoutCalculator::indexDuel($pool, $platformPct, $winners, $carry);
// $result = ['pool_after_fee' => 950, 'payout_per_winner' => 190, 'carry' => 0]

// ✅ Imperative Shell — side effects isolated here
DB::transaction(function () use ($round, $result) {
    $round->update(['status' => 'resolved']);
    WalletService::credit($userId, $result['payout_per_winner']);
});
```

**Why it works:** 90% of bugs are in the logic. If the logic is a pure function, the test is immediate (no DB, no mock, no setup). Side effects are predictable because they are isolated.

---

### Principle 3: Strategy Pattern + OCP at 100%

**Open/Closed Principle**: open to extension, closed to modification.

```
┌───────────────────┐
│    Interface       │  ← Stable contract (e.g. GameInterface)
│  resolve()         │
│  validateBet()     │
│  calculatePayout() │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│    BaseClass       │  ← Default implementations
└────────┬──────────┘
         │
    ┌────┼────┬────┬────┬────┐
    ▼    ▼    ▼    ▼    ▼    ▼
  Duel  Lotto Fight Grid Bingo Currency   ← ConcreteClass × N
    │    │    │    │    │    │
    └────┼────┴────┴────┴────┘
         ▼
┌───────────────────┐
│    Registry        │  ← Singleton, automatic dispatch 
│  tryResolve($type) │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  ServiceProvider   │  ← THE ONLY file to touch to add a game
│  register()        │
└───────────────────┘
```

**Adding a variant = 1 new file + 1 line in ServiceProvider. Zero manual `match`.**

```php
// ❌ BEFORE — match scattered across 6+ files
match ($gameType) {
    'index-duel'  => app(IndexDuelGame::class),
    'index-lotto' => app(IndexLottoGame::class),
    // ...add it here, AND in GameController, AND in RoundController, AND in...
};

// ✅ AFTER — automatic registry, a single dispatch point
app(GameRegistry::class)->tryResolve($gameType);
```

**Rule: if you write `match` or `switch` on a type that can grow, you are violating OCP.**

---

### Principle 4: MinQuery — DB Call Minimization

**Principle**: touch the DB as little as possible per request.

```
┌─────────────────────────────────────────────┐
│              HTTP REQUEST                    │
│                                             │
│  ┌─────────────┐                            │
│  │ L1: In-memory│  ← SiteSetting::get()     │
│  │   (per-request│    Loaded once,           │
│  │    singleton) │    read N times            │
│  └──────┬──────┘                            │
│         │ miss                               │
│         ▼                                    │
│  ┌─────────────┐                            │
│  │ L2: Cache    │  ← Cache::remember()       │
│  │  (Redis/File)│    60s-5min TTL            │
│  └──────┬──────┘                            │
│         │ miss                               │
│         ▼                                    │
│  ┌─────────────┐                            │
│  │ L3: Database │  ← Real query              │
│  │  (PostgreSQL)│    With indexes!            │
│  └─────────────┘                            │
└─────────────────────────────────────────────┘
```

**Tools:**
- **Load-once cache in-memory**: settings loaded once per request, read N times (`MinQueryService`)
- **`Cache::remember()`**: expensive queries (Yahoo prices, aggregates) cached for 60s-5min
- **DB indexes**: on every column used in `WHERE`, `JOIN`, `ORDER BY`
- **Eager loading**: `with()` to avoid N+1
- **JSON columns**: variable structured data in one column instead of N tables with joins

**Anti-patterns to avoid:**

```php
// ❌ Query inside a loop — N+1 problem
foreach ($bets as $bet) {
    $setting = SiteSetting::where('key', 'platform_pct')->first(); // N queries!
}

// ✅ Load once outside the loop
$platformPct = SiteSetting::get('platform_pct', 5, 'float');
foreach ($bets as $bet) { ... }
```

---

### Principle 5: JSON in DB

**When to use JSON columns**: variable structured data that is not used as a search criterion.

```
┌─────────────────────────────────────────────────────┐
│                  DECISION                            │
│                                                     │
│  Do I need WHERE/JOIN on this data?                 │
│      │                                              │
│      ├── YES → Dedicated column with index          │
│      │        (status, user_id, created_at)          │
│      │                                              │
│      └── NO → JSON column                           │
│               (predictions, prices, metadata)        │
│                                                     │
│  Does the data have a variable structure per type/context?  │
│      │                                              │
│      ├── YES → JSON (each game has its own prediction)│
│      │                                              │
│      └── NO → Normal columns                        │
└─────────────────────────────────────────────────────┘
```

```php
// ✅ JSON — structure varies by game, no WHERE on a single field needed
$round->prices_open  = ['AAPL' => 182.50, '^GSPC' => 5234.18, ...]
$round->direction    = ['AAPL' => 'up', '^GSPC' => 'down', ...]
$round->prediction   = ['up', 'down', 'up', 'push', 'up']

// ❌ Do not use JSON — if you need a WHERE on the field
// In that case a separate column/table with an index is needed
```

---

## Complete flow of an FLA request

```
Browser → GET /api/v1/game/duel/round/42
    │
    ▼
┌─ Controller (5 lines) ─────────────────────────────┐
│  $round = $this->gameService->getRound(42);         │
│  return response()->json($round);                   │
└──────────────────────────┬──────────────────────────┘
                           │
                           ▼
┌─ Service ───────────────────────────────────────────┐
│  1. $round = Round::with('bets.user')->find(42);    │  ← MinQuery: eager load
│  2. $settings = SiteSetting::get('platform_pct');   │  ← MinQuery: cached
│  3. $game = GameRegistry::tryResolve($round->type); │  ← OCP: registry
│  4. $result = $game->calculateState($round);        │  ← Functional Core
│  5. return $result;                                 │
└──────────────────────────┬──────────────────────────┘
                           │
                    ┌──────┴──────┐
                    ▼             ▼
            Functional Core   Imperative Shell
            (pure function)   (if a write is needed)
            ↓                 ↓
            Pure data         DB::transaction()
            returned          event()
```

---

## Checklist for a new FLA project

- [ ] Controller < 30 lines, zero business logic
- [ ] Service layer for every domain (Auth, Game, Wallet, ...)
- [ ] Docblock on every public/protected method
- [ ] Interface only where real variability exists
- [ ] Pure functions isolated for the core mathematics/logic
- [ ] Registry + ServiceProvider for extensible systems
- [ ] `MinQueryService` or equivalent for settings/config
- [ ] Cache on external fetches (API, aggregate queries)
- [ ] JSON columns for variable structured data that is not searchable
- [ ] Unit tests on the Functional Core (no DB, < 100ms)
- [ ] i18n: `$t()` frontend, `TranslationService` backend — zero hardcode

---

## Adoption in projects

| Project | Stack | FLA status |
|---|---|---|
| First project | Laravel 11 + Vue 3 | ✅ Complete — since June 2026 |
| A second project | FastAPI + Vue 3 | To apply |
| SAF | WordPress PHP | Partial (no OCP/Registry, it is a plugin) |
| New projects | Python + FastAPI + Vue + PostgreSQL | To apply from day 0 |

---

## References

- Gary Bernhardt, *"Boundaries"* (2012) — talk that inspired Functional Core / Imperative Shell
- Robert C. Martin, *"Clean Architecture"* (2017) — from which FLA takes OCP and simplifies the rest
- Martin Fowler, *"Patterns of Enterprise Application Architecture"* (2002) — Service Layer pattern

---

*Part of the Metodo Yaoki. The complete context is in the pilot's repository.*
