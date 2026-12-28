---
name: seo
description: "Si crea o si cambia una pagina pubblica di un sito (qualsiasi progetto): regole SEO di base e il loro controllo automatico."
---

# SEO — regole di base per ogni sito

> Approvato dal pilota il 13/10/2026 (A.1), con OpenGraph e ricerca con IA. Regole di base comuni a tutti i siti, niente perfezionismo.
> Vale per qualsiasi progetto e tecnologia (sito su misura, WordPress, app con pagine pubbliche).

## Quando si applica
- A ogni **pagina pubblica** (visibile senza login). Le pagine dietro login non vanno indicizzate: `noindex`.
- Ambienti di prova e anteprime: sempre `noindex` e bloccati in `robots.txt`.

## Regola 1 — Ogni pagina pubblica ha
| Elemento | Regola |
|---|---|
| `<title>` | unico nel sito, ≤ 60 caratteri, la parola chiave principale all'inizio |
| meta description | unica, 70–160 caratteri, dice cosa trova chi clicca |
| `<h1>` | **uno solo**, coerente con il titolo; sotto, titoli h2/h3 in ordine senza salti |
| URL canonico | `<link rel="canonical">` verso l'indirizzo principale della pagina |
| lingua | `<html lang="…">` corretto; con più lingue, `hreflang` per ogni versione + `x-default` |
| immagini | testo alternativo (`alt`) che descrive; dimensioni dichiarate; formati leggeri |
| link | testo che dice dove porta (mai «clicca qui»); nessun link rotto |
| condivisione | **OpenGraph**: `og:title`, `og:description`, `og:image` (1200 × 630), `og:url`, `og:type`, `og:locale`; più `twitter:card` = `summary_large_image` |

## Regola 2 — Ogni sito ha
- `sitemap.xml` con le sole pagine pubbliche e indicizzabili, indicata in `robots.txt`.
- `robots.txt` che non blocca risorse necessarie (CSS, JS) e blocca aree private e di prova.
- **HTTPS** ovunque; un solo dominio principale (con o senza `www`): l'altro reindirizza con **301**.
- Pagina **404** vera (codice 404, non 200); una pagina spostata reindirizza con **301** al nuovo indirizzo.
- **Dati strutturati** (JSON-LD) di base: `Organization` o `LocalBusiness` sulla home, `WebSite`; dove serve
  `Article`, `Product`, `BreadcrumbList`, `FAQPage`. Solo dati veri e visibili nella pagina.

## Regola 3 — Velocità (misurata, non stimata)
- Soglie Google (Core Web Vitals, misura su mobile): **LCP ≤ 2,5 s**, **INP ≤ 200 ms**, **CLS ≤ 0,1**.
- Si misura su una pagina tipo di ogni modello di pagina (home, elenco, dettaglio), non su tutte.
- Peggioramento oltre le soglie dopo un cambio = punto nella lista del progetto, non si ignora.

## Regola 4 — Contenuti
- Un argomento principale per pagina; niente pagine quasi uguali (contenuto duplicato).
- Testo scritto per le persone. Niente testo nascosto, niente parole chiave ripetute a forza.
- Più lingue: traduzione vera per ogni lingua, mai traduzione automatica non rivista.

## Regola 5 — Motori di ricerca con IA (ChatGPT, Claude, Perplexity, Google AI)
- **Il contenuto sta nell'HTML** che arriva dal server: molti robot delle IA non eseguono JavaScript, quindi una pagina pubblica
  solo lato client (Vue/React senza rendering lato server o pagine statiche) per loro è vuota.
- **Decisione scritta** per ogni progetto: quali robot delle IA possono leggere il sito (`GPTBot`, `ClaudeBot`,
  `PerplexityBot`, `Google-Extended`…), scritta in `robots.txt` e in una riga dei documenti del progetto.
- **Contenuto che risponde**: domande frequenti con risposte brevi e chiare, fatti con data e fonte, autore e azienda
  visibili (con dati strutturati): aiuta la ricerca classica e le risposte delle IA.

## Controllo automatico (A.1)
- Uno script del Metodo legge le pagine pubbliche indicate da ogni progetto (elenco di indirizzi) e controlla:
  titolo, description, un solo h1, canonico, lang, hreflang, alt delle immagini, OpenGraph, JSON-LD,
  codice di risposta, testo presente nell'HTML senza JavaScript, `robots.txt` (anche robots delle IA), `sitemap.xml`,
  `noindex` sugli ambienti di prova.
- Esito per pagina ✓/✗ con il motivo. **Avviso**, non blocco: si corregge con un punto nella lista del progetto.
- Le misure di velocità le fa ogni progetto con il suo strumento (come A.4), il Metodo fissa solo le soglie.

## Cosa NON chiede
- Nessun punteggio di uno strumento esterno come obiettivo; nessuna ottimizzazione oltre le soglie senza una misura che la giustifichi.
