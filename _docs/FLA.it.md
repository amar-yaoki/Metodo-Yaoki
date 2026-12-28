# FLA — Functional Layered Architecture

> Paradigma architetturale adottato su tutti i progetti, presenti e futuri.
> Definito: giugno 2026. Autore: Amar Amoretti.
> Documento di riferimento completo — aggiornare se i principi evolvono.

---

## Cos'è

FLA non è un framework ne una libreria. E un insieme di **cinque principi ortogonali** da applicare insieme, che coprono ogni aspetto di un'applicazione web. Nasce dall'esperienza pratica: architetture come DDD, Hexagonal o Clean Architecture sono corrette in teoria ma overkill per team piccoli. FLA prende il meglio di ognuna e lo semplifica.

| # | Principio | Problema che risolve | Ispirazione |
|---|---|---|---|
| 1 | Pragmatic Layered Architecture | "Dove metto questo codice?" | MVC semplificato |
| 2 | Functional Core / Imperative Shell | "Come testo la logica senza toccare il DB?" | Gary Bernhardt, "Boundaries" 2012 |
| 3 | Strategy Pattern + OCP al 100% | "Come aggiungo una feature senza rompere nulla?" | SOLID (Open/Closed Principle) |
| 4 | MinQuery | "Perche la request e lenta?" | Esperienza diretta su N+1 |
| 5 | JSON in DB | "Serve davvero un'altra tabella?" | Document-oriented thinking |

---

## Diagramma generale

```
┌─────────────────────────────────────────────────────────────────┐
│                        RICHIESTA HTTP                           │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                     CONTROLLER (max 30 righe)                   │
│  • Riceve request                                               │
│  • Valida input (FormRequest)                                   │
│  • Chiama il Service                                            │
│  • Restituisce response JSON                                    │
│  • ZERO logica di business                                      │
└──────────────────────────────┬──────────────────────────────────┘
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────┐
│                     SERVICE (business logic)                    │
│  • Orchestrazione                                               │
│  • DB transactions                                              │
│  • Chiama il Functional Core per calcoli                        │
│  • Lancia eventi                                                │
│  • Docblock completo (@param, @return, @throws)                 │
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
│  RoundStateMachine  │     │  Unica zona con side effect         │
│                     │     │                                     │
│  Test: 50ms, 0 DB   │     │  Test: Feature test con DB          │
└─────────────────────┘     └─────────────────────────────────────┘
           │                               │
           └───────────────┬───────────────┘
                           ▼
┌─────────────────────────────────────────────────────────────────┐
│                    MODEL / REPOSITORY                           │
│  • Eloquent / SQLAlchemy                                        │
│  • JSON columns per dati variabili (MinQuery principio 5)       │
│  • Eager loading con with() (MinQuery principio 4)              │
│  • Indici su WHERE/JOIN/ORDER BY                                │
└─────────────────────────────────────────────────────────────────┘
```

---

## I cinque principi nel dettaglio

### Principio 1: Pragmatic Layered Architecture

**Struttura a tre layer, nessun over-engineering:**

```
Controller  →  Service  →  Model/Repository
```

**Regole:**
- **Controller**: solo routing e risposta HTTP. Max 30 righe. Zero logica.
- **Service**: tutta la business logic. Testabile, commentabile, sostituibile.
- **Interface**: solo dove esiste variabilita reale (es. GameInterface, WalletDriverInterface). Non per ogni classe.

**Cosa NON si usa e perche:**

| Architettura | Perche no |
|---|---|
| DDD completo | Troppi layer, bounded context overkill per team piccolo |
| Hexagonal (Ports & Adapters) | Troppi adapter/port, over-abstraction |
| Clean Architecture (Uncle Bob) | 4+ layer (Entity/UseCase/Interface/Framework), troppo per team < 5 |

> Se il team scala, la struttura FLA si migra naturalmente verso queste architetture. FLA non brucia ponti.

**Esempio pratico:**

```php
// ✅ Controller — 5 righe, zero logica
public function store(RegisterRequest $request): JsonResponse
{
    $result = $this->registerService->register($request->validated());
    return response()->json($result, 201);
}

// ✅ Service — tutta la logica qui, con docblock completo
/**
 * Registra un nuovo player nel sistema.
 *
 * Esegue in DB transaction: crea User, UserProfile, Wallet.
 * Lancia UserRegistered event.
 *
 * @param  array $data  Dati validati dal RegisterRequest
 * @return array        {user: User con ruoli, token: string}
 * @throws \Throwable   Se la transazione fallisce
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

### Principio 2: Functional Core / Imperative Shell

*(Gary Bernhardt, "Boundaries", 2012)*

Il codice si divide in due zone nette:

```
┌──────────────────────────────────────────────┐
│              FUNCTIONAL CORE                  │
│                                              │
│   Input (dati puri)                          │
│       ↓                                      │
│   Calcolo (pure function)                    │
│       ↓                                      │
│   Output (dati puri)                         │
│                                              │
│   • Non conosce Eloquent/SQLAlchemy          │
│   • Non scrive su DB                         │
│   • Non lancia eventi                        │
│   • Non fa HTTP call                         │
│   • Riceve dati, restituisce dati            │
│   • Test: unitario puro, 50ms, zero setup    │
│                                              │
│   Esempi: PayoutCalculator,                  │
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
│   Unica zona con side effect.                │
│   Test: Feature test con DB reale.           │
└──────────────────────────────────────────────┘
```

**Esempio pratico:**

```php
// ✅ Functional Core — pura matematica, zero side effect
$result = PayoutCalculator::indexDuel($pool, $platformPct, $winners, $carry);
// $result = ['pool_after_fee' => 950, 'payout_per_winner' => 190, 'carry' => 0]

// ✅ Imperative Shell — side effect isolati qui
DB::transaction(function () use ($round, $result) {
    $round->update(['status' => 'resolved']);
    WalletService::credit($userId, $result['payout_per_winner']);
});
```

**Perche funziona:** il 90% dei bug sta nella logica. Se la logica e una pure function, il test e immediato (niente DB, niente mock, niente setup). I side effect sono prevedibili perche isolati.

---

### Principio 3: Strategy Pattern + OCP al 100%

**Open/Closed Principle**: aperto all'estensione, chiuso alla modifica.

```
┌───────────────────┐
│    Interface       │  ← Contratto stabile (es. GameInterface)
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
│    Registry        │  ← Singleton, dispatch automatico
│  tryResolve($type) │
└────────┬──────────┘
         │
         ▼
┌───────────────────┐
│  ServiceProvider   │  ← L'UNICO file da toccare per aggiungere un gioco
│  register()        │
└───────────────────┘
```

**Aggiungere una variante = 1 file nuovo + 1 riga in ServiceProvider. Zero `match` manuali.**

```php
// ❌ PRIMA — match sparsi in 6+ file
match ($gameType) {
    'index-duel'  => app(IndexDuelGame::class),
    'index-lotto' => app(IndexLottoGame::class),
    // ...aggiungere qui, E in GameController, E in RoundController, E in...
};

// ✅ DOPO — registry automatico, un solo punto di dispatch
app(GameRegistry::class)->tryResolve($gameType);
```

**Regola: se scrivi `match` o `switch` su un tipo che puo crescere, stai violando OCP.**

---

### Principio 4: MinQuery — DB Call Minimization

**Principio**: tocca il DB il meno possibile per request.

```
┌─────────────────────────────────────────────┐
│              REQUEST HTTP                    │
│                                             │
│  ┌─────────────┐                            │
│  │ L1: In-memory│  ← SiteSetting::get()     │
│  │   (per-request│    Caricato 1 volta,      │
│  │    singleton) │    letto N volte           │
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
│  │ L3: Database │  ← Query reale             │
│  │  (PostgreSQL)│    Con indici!              │
│  └─────────────┘                            │
└─────────────────────────────────────────────┘
```

**Strumenti:**
- **Load-once cache in-memory**: settings caricate una volta per request, lette N volte (`MinQueryService`)
- **`Cache::remember()`**: query costose (prezzi Yahoo, aggregati) cachate 60s-5min
- **Indici DB**: su ogni colonna usata in `WHERE`, `JOIN`, `ORDER BY`
- **Eager loading**: `with()` per evitare N+1
- **JSON columns**: dati strutturati variabili in una colonna invece di N tabelle con join

**Anti-pattern da evitare:**

```php
// ❌ Query dentro un loop — N+1 problem
foreach ($bets as $bet) {
    $setting = SiteSetting::where('key', 'platform_pct')->first(); // N query!
}

// ✅ Load once fuori dal loop
$platformPct = SiteSetting::get('platform_pct', 5, 'float');
foreach ($bets as $bet) { ... }
```

---

### Principio 5: JSON in DB

**Quando usare colonne JSON**: dati strutturati variabili che non servono come criteri di ricerca.

```
┌─────────────────────────────────────────────────────┐
│                  DECISIONE                           │
│                                                     │
│  Devo fare WHERE/JOIN su questo dato?               │
│      │                                              │
│      ├── SI → Colonna dedicata con indice           │
│      │        (status, user_id, created_at)          │
│      │                                              │
│      └── NO → Colonna JSON                          │
│               (predictions, prices, metadata)        │
│                                                     │
│  Il dato ha struttura variabile per tipo/contesto?  │
│      │                                              │
│      ├── SI → JSON (ogni gioco ha prediction diversa)│
│      │                                              │
│      └── NO → Colonne normali                       │
└─────────────────────────────────────────────────────┘
```

```php
// ✅ JSON — struttura variabile per gioco, non serve WHERE su singolo campo
$round->prices_open  = ['AAPL' => 182.50, '^GSPC' => 5234.18, ...]
$round->direction    = ['AAPL' => 'up', '^GSPC' => 'down', ...]
$round->prediction   = ['up', 'down', 'up', 'push', 'up']

// ❌ Non usare JSON — se devi fare WHERE sul campo
// In quel caso serve una colonna/tabella separata con indice
```

---

## Flusso completo di una request FLA

```
Browser → GET /api/v1/game/duel/round/42
    │
    ▼
┌─ Controller (5 righe) ─────────────────────────────┐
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
            (pure function)   (se serve write)
            ↓                 ↓
            Dati puri         DB::transaction()
            restituiti        event()
```

---

## Checklist per un nuovo progetto FLA

- [ ] Controller < 30 righe, zero logica di business
- [ ] Service layer per ogni dominio (Auth, Game, Wallet, ...)
- [ ] Docblock su ogni metodo pubblico/protetto
- [ ] Interface solo dove c'e variabilita reale
- [ ] Pure functions isolate per la matematica/logica core
- [ ] Registry + ServiceProvider per i sistemi estendibili
- [ ] `MinQueryService` o equivalente per settings/config
- [ ] Cache su fetch esterne (API, query aggregate)
- [ ] JSON columns per dati strutturati variabili non ricercabili
- [ ] Test unitari sul Functional Core (senza DB, < 100ms)
- [ ] i18n: `$t()` frontend, `TranslationService` backend — zero hardcode

---

## Adozione nei progetti

| Progetto | Stack | Status FLA |
|---|---|---|
| Primo progetto | Laravel 11 + Vue 3 | ✅ Completo — da giugno 2026 |
| Un secondo progetto | FastAPI + Vue 3 | Da applicare |
| SAF | WordPress PHP | Parziale (no OCP/Registry, e un plugin) |
| Nuovi progetti | Python + FastAPI + Vue + PostgreSQL | Da applicare fin dal giorno 0 |

---

## Riferimenti

- Gary Bernhardt, *"Boundaries"* (2012) — talk che ha ispirato Functional Core / Imperative Shell
- Robert C. Martin, *"Clean Architecture"* (2017) — da cui FLA prende OCP e semplifica il resto
- Martin Fowler, *"Patterns of Enterprise Application Architecture"* (2002) — Service Layer pattern

---

*Parte del Metodo Yaoki. Il contesto completo sta nel repository del pilota.*
