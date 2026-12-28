---
name: standard-codice
description: "Si scrive codice: regole per linguaggio (PHP/Laravel, Python/FastAPI, Vue) e regole trasversali."
---

# Standard di codice — Universali

> Estratto dal README tecnico del primo progetto (sezione 9). R02 06/10/2026: aggiunte sezioni Python/FastAPI (stack dei nuovi prodotti) e regole trasversali su clienti, contenuti esterni, limiti.
> Valido per TUTTI i progetti. Obbligatorio.
> Obiettivo: "2 umani + 2 AI diverse possano lavorare sullo stesso codebase senza perdere contesto."

---

## PHP — Controller

```php
/**
 * Registra un nuovo player.
 *
 * Valida i dati, crea l'utente tramite RegisterService,
 * assegna il ruolo player e restituisce token + profilo.
 *
 * @param  RegisterRequest $request  Dati validati: name, email, password, nickname, privacy_accepted
 * @return JsonResponse              201: {user, token} | 422: errori validazione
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
 * Registra un nuovo player nel sistema.
 *
 * Esegue in DB transaction: crea User, UserProfile, Wallet.
 * Lancia UserRegistered event (listener: welcome email, audit log).
 *
 * @param  array $data  Dati validati dal RegisterRequest
 * @return array        {user: User con ruoli, token: string}
 * @throws \Throwable   Se la transazione fallisce
 */
public function register(array $data): array
```

---

## PHP — Migration

- Commenti inline su ogni campo non ovvio
- Spiegare vincoli, default, e perche delle scelte

```php
$table->char('country_code', 2)->nullable()->default('IT'); // ISO 3166-1 alpha-2
$table->string('state_province', 100)->nullable();          // "CA" per California, "MI" per Milano
$table->timestamp('privacy_accepted_at')->nullable();       // NULL = non ha ancora accettato
```

---

## Python — FastAPI (route, service, script)

- **Route thin**: valida input (Pydantic), chiama il service, restituisce; niente query o logica di business nella route.
- **Service layer** (`app/services/`): la logica di business; funzioni pure dove possibile (FLA Principio 2).
- **Docstring obbligatoria** su ogni funzione/classe pubblica (bloccato dal pre-commit); in inglese, una riga che dice *cosa* fa.
- **Schemi Pydantic** per ogni input: lunghezze massime, formati, valori ammessi; per gli update parziali `exclude_unset` (un campo non inviato non si azzera mai).
- **Errori** con codice e messaggio traducibile (`AppError(status, CODE, fallback)`), mai stringhe nude all'utente.
- **Tempo**: helper unici per UTC (`utcnow`), mai `datetime.utcnow()`; le date esposte al frontend hanno il fuso.
- **Job in background**: lock contro esecuzioni parallele, budget di tempo, salvataggio dei progressi a ogni passo.
- **Migrazioni** (Alembic): una per cambiamento, con docstring che spiega il perché; modelli = migrazioni (`alembic check` in CI).

```python
@router.put("/contacts/{contact_id}")
async def update_contact(contact_id: int, req: ContactUpdate, user: User = Depends(get_current_user),
                         db: AsyncSession = Depends(get_db)):
    """Update only the fields sent by the client (partial update)."""
    return await contacts_service.update(db, user, contact_id, req.model_dump(exclude_unset=True))
```

---

## Vue — Componente

- Commento in cima a `<script setup>`: scopo, stato (Pinia store), permessi, note
- Nessuna logica di business — tutto via API

```vue
<script setup>
/**
 * PlayerProfile.vue
 *
 * Mostra e permette la modifica del profilo completo del player.
 * I dati vengono caricati dall'API /api/v1/profile.
 *
 * Stato: profileStore.profile (Pinia)
 * Permessi: accessibile solo a utenti autenticati (navigation guard in router)
 */
</script>
```

---

## Route API — commenti obbligatori

- Commento sopra ogni route: metodo, auth, query params, response format

```php
// GET /api/v1/admin/players
// Auth: Bearer token, ruolo admin o operator con permesso 'view players'
// Query params: ?search=&country=&status=active|blocked&page=1
// Response: { data: Player[], meta: { current_page, total, per_page } }
Route::get('/admin/players', [PlayerController::class, 'index']);
```

---

## Regole trasversali

- Permessi: FLA 3; altro: `AGENTS.md` §4, `operazioni` Regola 4.
- **Comunicazione tra moduli**: via eventi, non chiamate dirette
- **i18n frontend**: `$t('chiave')` — mai stringhe hardcoded nella lingua locale
- **i18n backend**: `TranslationService::forUser('chiave', $user, 'fallback')` — mai stringhe hardcoded
- **Indirizzi API in un solo posto** (R02): i path delle API nel frontend vengono da un'unica fonte (es. `services/api`), mai prefissi scritti a mano sparsi (lezione di un caso reale)
- **Nessun comando muto** (N.28): un comando che può durare più di ~2 secondi scrive su stderr la fase, l'avanzamento (quanti fatti su quanti) e i secondi trascorsi, almeno ogni ~2 secondi; stdout, `--json` e i file scritti restano uguali. Nel Metodo si usa `_infra/metodo/avanzamento.py` (`fase`, `passo`, `fatto`); le copie che vanno nei progetti ricevono solo una funzione, mai il modulo
- **Script in UTF-8** (N.40): gli script del Metodo stampano in UTF-8 (`sys.stdout.reconfigure(encoding="utf-8")`): su Windows un carattere come «↔» non fa crollare un controllo; un test trova gli script che non lo fanno
