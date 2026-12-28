---
name: seo
description: "A public page of a site is created or changed (any project): base SEO rules and their automatic check."
---
<!-- GENERATED from _docs/metodo/seo/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# SEO — base rules for every site

> Approved by the pilot on 13/10/2026 (A.1), with OpenGraph and AI search. Base rules common to all sites, no perfectionism.
> It applies to any project and technology (custom site, WordPress, app with public pages).

## When it applies
- To every **public page** (visible without login). Pages behind login must not be indexed: `noindex`.
- Test and preview environments: always `noindex` and blocked in `robots.txt`.

## Rule 1 — Every public page has
| Element | Rule |
|---|---|
| `<title>` | unique in the site, ≤ 60 characters, the main keyword at the start |
| meta description | unique, 70–160 characters, it says what those who click will find |
| `<h1>` | **only one**, consistent with the title; below it, h2/h3 headings in order with no jumps |
| canonical URL | `<link rel="canonical">` to the main address of the page |
| language | correct `<html lang="…">`; with several languages, `hreflang` for each version + `x-default` |
| images | alternative text (`alt`) that describes; declared dimensions; light formats |
| links | text that says where it leads (never «click here»); no broken links |
| sharing | **OpenGraph**: `og:title`, `og:description`, `og:image` (1200 × 630), `og:url`, `og:type`, `og:locale`; plus `twitter:card` = `summary_large_image` |

## Rule 2 — Every site has
- `sitemap.xml` with only the public and indexable pages, listed in `robots.txt`.
- `robots.txt` that does not block necessary resources (CSS, JS) and blocks private and test areas.
- **HTTPS** everywhere; a single main domain (with or without `www`): the other redirects with **301**.
- A real **404** page (code 404, not 200); a moved page redirects with **301** to the new address.
- Base **structured data** (JSON-LD): `Organization` or `LocalBusiness` on the home page, `WebSite`; where needed
  `Article`, `Product`, `BreadcrumbList`, `FAQPage`. Only true data visible in the page.

## Rule 3 — Speed (measured, not estimated)
- Google thresholds (Core Web Vitals, measured on mobile): **LCP ≤ 2.5 s**, **INP ≤ 200 ms**, **CLS ≤ 0.1**.
- It is measured on a typical page of every page model (home, list, detail), not on all of them.
- A worsening beyond the thresholds after a change = a point in the project's list, it is not ignored.

## Rule 4 — Content
- One main topic per page; no almost identical pages (duplicate content).
- Text written for people. No hidden text, no keywords repeated by force.
- Several languages: a real translation for each language, never an unreviewed automatic translation.

## Rule 5 — AI search engines (ChatGPT, Claude, Perplexity, Google AI)
- **The content is in the HTML** that arrives from the server: many AI robots do not run JavaScript, so a public page
  only on the client side (Vue/React without server-side rendering or static pages) is empty for them.
- **Written decision** for every project: which AI robots may read the site (`GPTBot`, `ClaudeBot`,
  `PerplexityBot`, `Google-Extended`…), written in `robots.txt` and in a line of the project's documents.
- **Content that answers**: frequent questions with short clear answers, facts with date and source, author and company
  visible (with structured data): it helps classic search and the answers of the AIs.

## Automatic check (A.1)
- A script of the Metodo reads the public pages indicated by each project (list of addresses) and checks:
  title, description, a single h1, canonical, lang, hreflang, alt of the images, OpenGraph, JSON-LD,
  response code, text present in the HTML without JavaScript, `robots.txt` (including the AI robots), `sitemap.xml`,
  `noindex` on the test environments.
- Result per page ✓/✗ with the reason. A **warning**, not a block: it is fixed with a point in the project's list.
- Speed measurements are made by each project with its own tool (as A.4), the Metodo only sets the thresholds.

## What it does NOT ask
- No score of an external tool as a goal; no optimisation beyond the thresholds without a measurement that justifies it.
