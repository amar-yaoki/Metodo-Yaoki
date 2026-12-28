---
name: operazioni
description: Deploy, produzione, controlli dopo il deploy, monitoraggio, incidenti.
---

# OPERAZIONI — Produzione, deploy e monitoraggio

> Modulo del Metodo Yaoki. Definito: 06/10/2026 (R02). Autore: Amar Amoretti.
> Nato da un caso reale (settembre–ottobre 2026): backend ucciso per memoria **ogni minuto per 3 giorni**,
> widget del chatbot **mai pubblicato**, Gmail **scollegato** dopo 7 giorni — tutto scoperto per caso.
> Principio: **un problema in produzione deve essere visto da un controllo automatico, non dall'utente.**

---

## Regola 1 — Un solo comando di deploy, sempre lo stesso

- Ogni progetto ha **uno e un solo** comando di deploy, versionato nel repo (es. `app/deploy/deploy.sh`).
- Sequenza minima: blocco contro deploy paralleli → backup DB → build → migrazioni → avvio → **verifica post-deploy** (Regola 2) → rollback automatico se fallisce.
- Nessuno script di deploy "vecchio" resta sul server: si rimuove o diventa un rimando al comando ufficiale.
- La memoria e i documenti indicano **il comando esatto**; se un documento e il server non coincidono, vale il server e il documento va corretto subito (ALCOA: Accurate).
- Giro pulito (G.26, G.27): `sh _infra/metodo/lancia.sh .metodo/tipo_giro.py <repo> --base <ramo>` decide «leggero» solo se tutti i file cambiati sono nell'elenco `.metodo/giro.json`, altrimenti «completo»; il deploy accetta solo un rapporto `tipo: completo`, `esito: VERDE` sul commit esatto (`--verifica-rapporto`, codice 3 = no); un giro completo per ramo, sul commit da unire (G.38), non uno per prova. Un blocco di Windows (Smart App Control) è «ROSSO per l'ambiente, non per il codice» (`--ambiente <log>`): nessuna modifica automatica della sicurezza.
- Ritorno indietro provato (N.44): ogni progetto in produzione ha un comando per tornare al commit precedente, provato davvero almeno una volta per gruppo, con il tempo misurato nella prova.

## Regola 2 — Verifica post-deploy automatica (smoke check)

Ogni progetto ha nel repo un **elenco di controlli** eseguito alla fine di ogni deploy (es. `deploy/smoke.sh`): se uno fallisce, il deploy è fallito.

| Cosa | Esempio |
|---|---|
| L'API risponde | `GET /api/v1/...` health → 200 |
| Le pagine pubbliche rispondono **con il tipo giusto** | `/privacy` 200; `/brand/logo.svg` → `image/svg+xml`; `/widget/chat.js` → `javascript` (non `text/html`) |
| Il bundle nuovo è online | hash di `index-*.js` uguale a quello appena costruito |
| Migrazioni allineate | `alembic current` = head del repo |
| Nessun processo ucciso dopo l'avvio | nessun "Killed process" / OOM nel log del kernel dopo l'ora del deploy |

> Lezione: "risponde 200" non basta — una SPA risponde 200 con `index.html` anche a un file mancante.

## Regola 3 — Monitoraggio continuo (cosa deve allarmare)

| Segnale | Soglia | Esempio di causa reale |
|---|---|---|
| Processo ucciso / riavvii ripetuti | ≥ 1 OOM, ≥ 3 riavvii/ora | Container con poca memoria (caso reale 30/09) |
| Connettore/integrazione in errore | errore > 1 h | Token OAuth scaduto (caso reale 04/10) |
| Job ricorrente che non completa | 3 esecuzioni di fila senza "completato" | Sync interrotta da timeout (caso reale) |
| Errori applicativi | picco su Sentry | — |
| Backup | backup giornaliero mancante o non ripristinabile | — |
| Certificati / token / chiavi | scadenza entro 14 giorni | Token GitHub, OAuth, SSL |
| Disco / memoria del server | > 85 % | — |

- Gli allarmi arrivano **al pilota** (e-mail o notifica), non restano in un log.
- Ogni allarme reale diventa un punto nella lista di ACCETTAZIONE, con il suo criterio.

## Regola 4 — Limiti di risorse dichiarati e motivati

- Ogni container ha limiti di memoria/CPU **scritti nel compose con il motivo** (es. "4 worker ≈ 420 MB a riposo").
- I job che leggono dati esterni (mail, file, web) hanno **limiti di dimensione e di tempo** e **salvano i progressi** a ogni passo (un'interruzione non fa perdere il lavoro).

## Regola 5 — Registro degli incidenti

- Ogni incidente di produzione va nel registro degli incidenti del progetto: **cosa, quando, impatto, causa, correzione, prevenzione**.
- La "prevenzione" è sempre un controllo automatico nuovo (Regola 2 o 3), non solo "staremo attenti".

## Regola 6 — Permesso fisso per il giro pulito

- Ogni progetto ha nei permessi di Claude una regola fissa che consente di lanciare il suo giro pulito (per esempio `py deploy/giro_pulito.py <commit>`: cartella temporanea, niente deploy né unione).
- Il permesso lo aggiunge il pilota a mano; `regole_progetti.py` controlla soltanto che ci sia.

## Regola 7 — Correzione urgente senza prova verde

Commit piccolo e urgente senza prova verde per test instabili non legati al cambio (G.46). Strade ammesse, scritte nella riga del punto:
- **Altri giri sullo stesso commit.** Prove: i test toccati dal cambio verdi; i soli rossi già registrati come instabili in una riga della lista. Decide il pilota, anche oltre i 2 giri rossi; il deploy parte solo con un giro verde.
- **Rimedio sui dati, senza deploy.** Prove: backup prima; il comando esatto scritto nella riga. Decide il pilota, con l'ok prima del comando.
- Lo sbarramento dello script di deploy (`--verifica-rapporto`) non si aggira mai: niente rapporti scritti a mano, niente deploy fuori dallo script.

## Regola 8 — Rilancio dei soli e2e rossi

Giro locale rosso solo per test e2e (G.47): si rilanciano 10 volte i soli test falliti, sullo stesso commit, nella stessa copia e con lo stesso database di prova.
- 10/10 verdi: giro verde; il test è segnato instabile nel rapporto (`instabili`) e una riga di diagnosi resta aperta nella lista del progetto (`diagnosi`).
- Anche un solo rosso, meno di 10 rilanci o un altro commit: giro rosso.
- `--verifica-rapporto` accetta solo rapporti così (`rilancio_commit`, `rilancio_giri`, `rilancio_verdi`); il rilancio non conta come giro nuovo nel tetto di 2.
