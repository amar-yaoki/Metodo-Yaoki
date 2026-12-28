---
name: sicurezza
description: Secrets, accesses, personal data, external content, rules of the AI providers.
---
<!-- GENERATED from _docs/metodo/sicurezza/SKILL.md with `sh _infra/metodo/lancia.sh _infra/metodo/gen_skill.py` — DO NOT EDIT: change the module and regenerate. -->
> Copy of a module of the Metodo Yaoki. The paths `_docs/…` and `_infra/…` are in the root of the Metodo.

# SECURITY — Client data, secrets, isolation, incidents

> Module of the Metodo Yaoki. Defined: 06/10/2026 (R02). Author: Amar Amoretti.
> Principle: **if they breach one client, they must not breach all; if they breach the server, they must find as little as possible.**
> First application: a product with client data.

---

## Rule 1 — Isolation between clients

Never custom code for a single client: `AGENTS.md` §4.

- In multi-client products every client has **its own data, database and secrets** (separate installation); a code error or a stolen access on one client does not expose the others.
- The management panel **manages the installations without being able to read the data** of the clients; it sees only state, versions, numbers.

## Rule 2 — Secrets

- Secrets (API keys, passwords, tokens, encryption keys) stay **only** in the env files of the server or encrypted in the DB; **never** in the repo, in the logs, in the API responses, in the documents, in the chat with the AIs.
- **One secret per installation/client**: no single key that opens everything. The keys towards paid services (e.g. AI) have a **spending cap**.
- Every secret has a recorded **rotation date**; it is rotated at once if exposed (even just pasted into a chat).
- Documentary repository: the `.githooks/pre-commit` (rules in `.githooks/secret-patterns.txt`) blocks the secrets; passwords and keys only in the **password manager**. Why: on 07/10/2026 WordPress credentials were found and removed from the documents of a project.
- Stored third-party credentials (IMAP password, OAuth token) are **encrypted** and write-only towards the frontend.

## Rule 3 — Accesses

- Access to the server only with an **SSH key**; no password. Routine operations are not done as root if a dedicated user exists.
- **Two-step verification mandatory** for every administrative account (platform panel, hosting, Google Cloud, GitHub, registrar).
- Minimum permissions: every account/token has only the permissions it needs (e.g. fine-grained GitHub token per repo).
- Roles (A.11): `lavoro/DICHIARATI.md`.

## Rule 4 — Server and dependencies

- Firewall active: only the necessary ports open.
- System security updates **automatic**; application dependencies checked every month (`pip-audit`, `npm audit`, `composer audit`).
- Products with client data on a **dedicated server** when possible: a vulnerable site on the same server is a gateway.

## Rule 5 — Backup

- DB backup **before every deploy** and **daily**, **encrypted**, copied **to another server**.
- An untested backup is not a backup: **restore test** at least once a month (OPERATIONS).

## Rule 6 — External content and input

- HTML/text of external origin (mail, web pages, CMS, user input) is **untrusted**: sanitised before saving or showing it; never `v-html`/`innerHTML` without a sanitiser.
- URLs provided from outside pass through the SSRF checks; the links towards the outside have `rel="noopener noreferrer"`.

## Rule 7 — Personal data and privacy

- Every public product has real **privacy notice and terms** (controller, where the data are, providers, retention, rights).
- Data outside the EU: **declared** to the user; transfer to the EU before the paid service.
- Every provider that receives data (hosting, AI, monitoring) is listed in the privacy notice.
- Deletion of personal data (N.39): on a request, what is needed for a legal obligation or for a dispute is kept, blocked and visible only to the admin; anonymous data remain; the rest is deleted. Every request goes in a register (who, when, what was deleted, what was kept and under which law). It is not legal advice: the exact list is confirmed by a lawyer for each product.
- Threat analysis (N.43): before switching on a delicate feature (AI that reads external data, connectors, payments) there is a page with how it can be attacked and which point or test closes every threat; with a threat without a defence the feature is not switched on.

## Rule 8 — Security incident

1. **Contain**: revoke the accesses/keys involved, isolate the installation.
2. **Understand**: what was exposed, of whom, since when (logs, audit).
3. **Notify**: if it involves personal data, evaluate the notification to the supervisory authority **within 72 hours** and to the data subjects.
4. **Correct and prevent**: correction + new automatic check (OPERATIONS Rule 5).
5. **Record** everything in the incident register (ALCOA).

---

## Rule 9 — Rules of the AI providers (Anthropic)

> Added on 12/10/2026 (Metodo Yaoki R04, point U.3, pilot's decision). It also serves as a written and dated declaration
> of how we work, in case of disputes with Anthropic. It is re-checked at every change of the rules.

**Sources checked on 12/10/2026:**
- Usage Policy: https://www.anthropic.com/legal/aup — revision published on 08/10/2026, in force from 12/11/2026.
- Consumer Terms: https://www.anthropic.com/legal/consumer-terms — in force from 08/10/2025.
- Privacy Policy: https://www.anthropic.com/legal/privacy — «Effective September 10, 2026» (read on 12/10/2026). Secondary sources cite a revision of July 2026 on data of agentic tasks and identity verification.

**What we do (and what we do not):**
1. **One account per person.** Claude's credentials are not shared with anyone, not even with other AIs. No multiple accounts to get around limits or checks: beyond the limit the official extra credits are used.
2. **Access only from Anthropic's products** (Claude app, Claude Code) or with an API key. Our scripts (Plan, guards, checks) do not command Claude. A product that uses Claude (for example an assistant inside the product) passes **only** through a commercial API key, never through the personal subscription.
3. **Claude's answers do not train the weights of any model**, including the assistants of the products: no fine-tuning, distillation or collection of Claude's answers to train an AI, without a written authorisation from Anthropic. Keeping them and using them as knowledge (documents, RAG), with source and date, is allowed (N.41, the pilot 18/11).
   - **Allowed and wanted:** measuring the work (model, power, date, duration, outcome, who verified: P.12) to choose models and improve briefs and assistants of the products; using in the product the code and the texts that Claude produces for us; training or improving the assistant of a product with own data (texts written by people, client documents with their consent, human corrections) and with RAG and better prompts.
   - **What the Metodo saves:** only numbers and names (model, duration, outcome, verification), **never the text of the conversations** with Claude.
4. **No tracking of people without consent.** In the products (e.g. timeline of the contacts, openings of the mails) a legal basis is needed and a privacy notice that says it (SECURITY Rule 7, privacy sheet A.5).
5. **Respect towards the model:** normal frustration is fine; no abusive behaviour repeated and without purpose (Usage Policy from 12/11/2026).
6. **Client data in the chats:** only what the task needs; secrets never (Rule 2). Anthropic's option on the use of the chats to improve the models is checked in the account settings.

## Checklist before opening a product to paying clients
- [ ] Isolation per client active and tested
- [ ] Server in the EU (or GDPR guarantees for the transfer)
- [ ] 2FA on all administrative accounts
- [ ] Encrypted backups elsewhere + restore test
- [ ] Privacy notice and terms reviewed by a professional
- [ ] External security review (for Gmail: assessment requested by Google)
