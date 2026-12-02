# Project status: what is done and what remains

Last reviewed: 2026-12-02. The same list is on the organisation's GitHub Project board, "Infinity Rail: status and roadmap" (private to the organisation), so it can be reviewed and ticked off there.

> **The honest summary:** the software is built, tested and published, but **no real bank is connected and live mode moves no money**. It is a sandbox platform, not a bank. The items under "Needs people outside the code" must happen before real money is ever involved.

## Done (13)
| Item | What it covers |
|---|---|
| Platform: ledger, tenants, rails sandbox, webhooks | Rust + PostgreSQL service: hash-chain ledger, integer minor units, idempotent transfers, UPI/IMPS/NEFT/RTGS payouts and collections against a simulator, signed webhooks. 200 tests. |
| Customer security: two-factor, recovery codes, MPIN | TOTP (RFC 6238), one-time recovery codes, Argon2 MPIN with a database-backed lockout. |
| Forgot password by emailed code | 6-digit code, 10 minutes, 5 tries, same answer for unknown emails, ends all sessions. Sends through NOTIFY_URL. |
| Flutter customer app (Aurora) | Sign-in, accounts, send money, UPI add-money, security, search, forgot password. 80 tests. |
| Operator console and client portal redesign | Plain-JS consoles under a strict CSP. |
| SDKs for Python, JavaScript and Dart | Same behaviour in all three, with webhook signature checks. |
| Developer handbook | 20 layer pages, 13 diagrams, 11 Ramu/Somu/Hari stories, glossary, recipes, generated code map, DB guide and API sheet, LaTeX books and PDFs. |
| Screenshots and six narrated videos | Three app/console tours and three developer videos, offline Piper voice (LJ Speech, public domain). |
| Deployment kit | Docker Compose with Caddy, Kubernetes manifests, deploy guide, k6 load test (laptop: ~50 transfers/s, p95 37 ms), backups and restore drill. |
| CI, releases and supply chain | CI on every repo, release workflows (image + SBOM, Android APK), Dependabot, secret scanning, vulnerability alerts, branch protection. |
| Licence and community files | MIT, CONTRIBUTING.md, SECURITY.md and an agent-neutral AGENTS.md in every repo; CLAUDE.md, GEMINI.md and Copilot files point to it. |
| Public release under the organisation name | Four public repos, commits authored as Infinity Rail Labs, organisation profile README. |
| Android release APK built | Built once, 54 MB, debug-signed: testing only. |

## Needs people outside the code (2)
These are not coding tasks. They need a partner bank, lawyers or auditors.

| Item | Why |
|---|---|
| Connect a real bank (rail adapter + certification) | Needs a licensed partner or sponsor bank, their sandbox, the real adapter behind the Rail trait, and their sign-off. Until then live mode moves no money. |
| Regulatory and licensing route | KYC/AML process, transaction monitoring, suspicious-activity reporting, licence or partner model, data-localisation rules. Needs legal advice. |

## Remaining engineering and operations work (21)
| Item | Detail |
|---|---|
| Independent security audit and penetration test | Threat model for the ledger and auth, code audit, pen test. PCI scope if cards are ever stored. |
| Secrets in a key manager, with rotation | Keys are environment variables or files today. Use a KMS/HSM and a rotation schedule. Consider encrypting TOTP secrets per column. |
| Real email and SMS gateway | Build or buy the service behind NOTIFY_URL. Then add SMS one-time codes. |
| Biometric unlock in the app | local_auth with the MPIN as fallback. Needs a real device to test. |
| Mobile and desktop builds | Android signing key and a run on a real phone; iOS, macOS, Windows, Linux builds never made; store listings. |
| Review app and SDK Dependabot PRs | 7 open (4 app, 3 SDKs). Mostly action and package bumps; flutter_secure_storage 9→11 needs care. |
| Migrate to axum 0.8 | ~94 compile errors: async_trait removal makes the Rail trait non-object-safe; path syntax changes. |
| Migrate to sqlx 0.9 | 23 dynamic SQL strings need an injection review and AssertSqlSafe; password-hash RNG import moved. |
| Real hosting and a staging environment | Managed PostgreSQL with failover, TLS ingress, staging with sandbox rails, rolling deploys. |
| Alert routing, log aggregation and SLOs | Prometheus/Grafana alerts exist. Add on-call routing, central JSON logs, agreed targets. |
| Disaster recovery for real money | Point-in-time recovery, cross-region copy, scheduled restore drills. |
| Capacity testing on production-like hardware | The laptop run is a smoke test, not a capacity plan. Include bank-down and chaos cases. |
| Reconcile with the real bank's settlement files | Daily statement matching against actual settlements. |
| Operator accounts with roles | The console uses one admin token today. Add named staff, roles and two-person approval for risky actions. |
| Double-entry accounting and general ledger | Fees are recorded but there is no general ledger. |
| Card issuing | Needs a card-issuing sponsor bank and PCI certification. |
| App features: payees, push notifications, certificate pinning | Send to a name or UPI alias instead of a full account id; push notifications; pin the server certificate. |
| Customer support tooling and PDF statements | Look-up and case tools for staff; statements as PDF. |
| Per-customer limits and more languages | Limits are per account today. Generate more languages from openapi.yaml. |
| Quality check of the videos | Listen to every voiceover start to finish; consider a second language. |
| Quantum blockchain experiment | Ground rules exist in docs/EXPERIMENTS.md; no code yet. |


## Proposed timeline

These dates are a **proposal for planning**, not a promise. They assume one small team and ignore waiting time for banks, regulators and auditors. The long-lead items start now because they take longest.

The same dates are on the project board's **Timeline** view.

### Now (Dec 2026)

| Item | Area | Start | Target |
|---|---|---|---|
| Quality check of the videos | Docs | 2026-12-03 | 2026-12-08 |
| Review app and SDK Dependabot PRs | Operations | 2026-12-03 | 2026-12-10 |
| Mobile and desktop builds | App | 2026-12-07 | 2027-01-15 |
| Biometric unlock in the app | App | 2026-12-14 | 2027-01-15 |

### Next (Q1 2027)

| Item | Area | Start | Target |
|---|---|---|---|
| Migrate to axum 0.8 | Platform | 2027-01-04 | 2027-01-29 |
| Real hosting and a staging environment | Operations | 2027-01-11 | 2027-02-12 |
| Real email and SMS gateway | Product | 2027-01-18 | 2027-02-26 |
| Migrate to sqlx 0.9 | Platform | 2027-02-01 | 2027-02-26 |
| Secrets in a key manager, with rotation | Security | 2027-02-01 | 2027-03-05 |
| Alert routing, log aggregation and SLOs | Operations | 2027-02-15 | 2027-03-12 |
| Disaster recovery for real money | Operations | 2027-03-01 | 2027-03-26 |
| Capacity testing on production-like hardware | Operations | 2027-03-15 | 2027-03-31 |

### Later (Q2 2027)

| Item | Area | Start | Target |
|---|---|---|---|
| Operator accounts with roles | Platform | 2027-04-05 | 2027-05-07 |
| Independent security audit and penetration test | Security | 2027-04-05 | 2027-05-14 |
| Quantum blockchain experiment | Product | 2027-04-05 | 2027-06-30 |
| App features: payees, push notifications, certificate pinning | App | 2027-04-12 | 2027-05-28 |
| Double-entry accounting and general ledger | Platform | 2027-04-12 | 2027-06-04 |
| Per-customer limits and more languages | Platform | 2027-05-03 | 2027-06-04 |
| Customer support tooling and PDF statements | Product | 2027-05-03 | 2027-06-11 |
| Reconcile with the real bank's settlement files | Platform | 2027-05-17 | 2027-06-25 |

### Outside code (long lead)

| Item | Area | Start | Target |
|---|---|---|---|
| Connect a real bank (rail adapter + certification) | Compliance | 2026-12-07 | 2027-06-30 |
| Regulatory and licensing route | Compliance | 2026-12-07 | 2027-06-30 |
| Card issuing | Compliance | 2027-07-01 | 2027-12-31 |

## How to use this page
Review the board, move items to In Progress and Done as work lands, and re-date this page when you do. If the list and the board disagree, the board is the live one.
