# Project status: what is done and what remains

Last generated: 2026-12-02 from the organisation's GitHub Project board, "Infinity Rail: status and roadmap" (private to the organisation). Re-run `python3 tools/project_status.py` after changing the board.

> **The honest summary:** the software is built, tested and published, but **no real bank is connected and live mode moves no money**. It is a sandbox platform, not a bank. The items under "Needs people outside the code" must happen before real money is ever involved.

## Done (17)

| Item | Area | What it covers |
|---|---|---|
| Platform: ledger, tenants, rails sandbox, webhooks | Platform | Rust + PostgreSQL service: hash-chain ledger, integer minor units, idempotent transfers, UPI/IMPS/NEFT/RTGS payouts and collections against a simulator, signed webhooks. 200 tests. |
| Customer security: two-factor, recovery codes, MPIN | Security | TOTP (RFC 6238), one-time recovery codes, Argon2 MPIN with a database-backed lockout. |
| Forgot password by emailed code | Security | 6-digit code, 10 minutes, 5 tries, same answer for unknown emails, ends all sessions. Sends through NOTIFY_URL. |
| Flutter customer app (Aurora) | App | Sign-in, accounts, send money, UPI add-money, security, search, forgot password. 80 tests. |
| Operator console and client portal redesign | Platform | Plain-JS consoles under a strict CSP. |
| SDKs for Python, JavaScript and Dart | SDKs | Same behaviour in all three, with webhook signature checks. |
| Developer handbook | Docs | 20 layer pages, 13 diagrams, 11 Ramu/Somu/Hari stories, glossary, recipes, generated code map, DB guide and API sheet, LaTeX books and PDFs. |
| Screenshots and six narrated videos | Docs | Three app/console tours and three developer videos, offline Piper voice (LJ Speech, public domain). |
| Deployment kit | Operations | Docker Compose with Caddy, Kubernetes manifests, deploy guide, k6 load test (laptop: ~50 transfers/s, p95 37 ms), backups and restore drill. |
| CI, releases and supply chain | Operations | CI on every repo, release workflows (image + SBOM, Android APK), Dependabot, secret scanning, vulnerability alerts, branch protection. |
| Licence and community files | Docs | MIT, CONTRIBUTING.md, SECURITY.md and an agent-neutral AGENTS.md in every repo; CLAUDE.md, GEMINI.md and Copilot files point to it. |
| Public release under the organisation name | Docs | Four public repos, commits authored as Infinity Rail Labs, organisation profile README. |
| Android release APK built | App | Built once, 54 MB, debug-signed: testing only. |
| Review app and SDK Dependabot PRs | Operations | Done. App and SDK action bumps, flutter_lints 6 and flutter_secure_storage 11 are applied (tests and builds pass). The two platform PRs that remain are tracked as their own items. |
| Migrate to axum 0.8 | Platform | Done. Routes use {id} syntax, the Rail trait uses the async-trait crate. 200 tests pass. |
| Migrate to sqlx 0.9 | Platform | Done. All 23 dynamic SQL strings were audited (only compile-time column lists are inserted; every user value is a bound parameter) and marked AssertSqlSafe. The rsa audit exception was dropped. |
| Add a Linux desktop build to CI | Operations | Done. platforms.yml builds Android, Linux, Windows (VS 2022), macOS and iOS (unsigned) on every push; all five pass. |

## In progress: partly done (5)

Each says what is finished and what is left.

| Item | Area | Done and left |
|---|---|---|
| Secrets in a key manager, with rotation | Security | Done: two-factor secrets locked with AES-256-GCM, key ids, previous keys and a rotate-secrets command (212 tests). Left: the key is still application-held; moving keys into a cloud KMS/HSM needs a cloud account and a decision on which. No other reversible secrets are stored (passwords, MPINs and API keys are one-way hashes). |
| Real email and SMS gateway | Product | Done: tested reference email gateway. Left, needs a decision: choose a real mail and SMS provider and deploy the gateway; build SMS one-time codes (phone numbers, verification, a second-factor channel). |
| Biometric unlock in the app | App | Done in code and tested with a fake sensor; the APK has the permission and iOS has the usage text. Left, needs hardware: try it on a real Android phone and an iPhone. |
| Mobile and desktop builds | App | Done: all five platforms build in CI on every push (Android, Linux, Windows, macOS, iOS unsigned); Android release signing reads android/key.properties. Left, and not doable from code: create and safeguard your Android upload key, an Apple developer account to sign iOS/macOS, run on real devices, store listings. |
| Alert routing, log aggregation and SLOs | Operations | Done: SLOs and burn-rate alerts, PagerDuty/email routing examples, central logs (Loki + Promtail, verified end to end). Left, needs people: connect Alertmanager to a real on-call person, agree the targets with clients, plan log retention and access control for real money. |

## Needs people outside the code (3)

These are not coding tasks. They need a partner bank, lawyers or auditors.

| Item | Area | Why |
|---|---|---|
| Connect a real bank (rail adapter + certification) | Compliance | Needs a licensed partner or sponsor bank, their sandbox, the real adapter behind the Rail trait, and their sign-off. Until then live mode moves no money. |
| Regulatory and licensing route | Compliance | KYC/AML process, transaction monitoring, suspicious-activity reporting, licence or partner model, data-localisation rules. Needs legal advice. |
| Card issuing | Compliance | Needs a card-issuing sponsor bank and PCI certification. |

## Remaining engineering and operations work (19)

| Item | Area | Detail |
|---|---|---|
| Independent security audit and penetration test | Security | Threat model for the ledger and auth, code audit, pen test. PCI scope if cards are ever stored. |
| Real hosting and a staging environment | Operations | Managed PostgreSQL with failover, TLS ingress, staging with sandbox rails, rolling deploys. |
| Disaster recovery for real money | Operations | Point-in-time recovery, cross-region copy, scheduled restore drills. |
| Capacity testing on production-like hardware | Operations | The laptop run is a smoke test, not a capacity plan. Include bank-down and chaos cases. |
| Reconcile with the real bank's settlement files | Platform | Daily statement matching against actual settlements. |
| Operator accounts with roles | Platform | The console uses one admin token today. Add named staff, roles and two-person approval for risky actions. |
| Double-entry accounting and general ledger | Platform | Fees are recorded but there is no general ledger. |
| App features: payees, push notifications, certificate pinning | App | Send to a name or UPI alias instead of a full account id; push notifications; pin the server certificate. |
| Customer support tooling and PDF statements | Product | Look-up and case tools for staff; statements as PDF. |
| Per-customer limits and more languages | Platform | Limits are per account today. Generate more languages from openapi.yaml. |
| Quality check of the videos | Docs | Listen to every voiceover start to finish; consider a second language. |
| Quantum blockchain experiment | Product | Ground rules exist in docs/EXPERIMENTS.md; no code yet. |
| Platform: argon2 0.6 upgrade | Security | Dependabot PR is open and its CI fails. Password hashing is security-critical: check the PHC string format stays compatible so existing password and MPIN hashes still verify, then add a test with a hash made by 0.5. |
| Upgrade PostgreSQL 17 to 19 (database and backup image together) | Operations | Dependabot proposes only the backup image, which would break restores from a 17 server. Plan one change: database, backup image, restore drill, staging first. |
| Real-device test pass | App | Run the Android APK, fingerprint/face unlock and the Linux build on real hardware; record what breaks. Needs a phone and a desktop session. |
| Add a Linux desktop build to CI | Operations | Needs the GTK and libsecret development packages on the runner. Keeps the Linux build from silently breaking again. |
| Platform: argon2 0.6 upgrade | Security | Dependabot PR is open and its CI fails. Password hashing is security-critical: check the PHC string format stays compatible so existing password and MPIN hashes still verify, then add a test with a hash made by 0.5. |
| Upgrade PostgreSQL 17 to 19 (database and backup image together) | Operations | Dependabot proposes only the backup image, which would break restores from a 17 server. Plan one change: database, backup image, restore drill, staging first. |
| Real-device test pass | App | Run the Android APK, fingerprint/face unlock and the Linux build on real hardware; record what breaks. Needs a phone and a desktop session. |

## Proposed timeline

These dates are a **proposal for planning**, not a promise. They assume one small team and ignore waiting time for banks, regulators and auditors. The same dates are on the board's **Timeline** view.

### Now (Dec 2026)

| Item | Status | Area | Start | Target |
|---|---|---|---|---|
| Alert routing, log aggregation and SLOs | In Progress | Operations | 2026-12-02 | 2027-03-12 |
| Biometric unlock in the app | In Progress | App | 2026-12-02 | 2027-01-15 |
| Mobile and desktop builds | In Progress | App | 2026-12-02 | 2027-01-15 |
| Real email and SMS gateway | In Progress | Product | 2026-12-02 | 2027-02-26 |
| Secrets in a key manager, with rotation | In Progress | Security | 2026-12-02 | 2027-03-05 |
| Quality check of the videos | Todo | Docs | 2026-12-03 | 2026-12-08 |
| Real-device test pass | Todo | App | 2026-12-07 | 2026-12-18 |
| Real-device test pass | Todo | App | 2026-12-07 | 2026-12-18 |

### Next (Q1 2027)

| Item | Status | Area | Start | Target |
|---|---|---|---|---|
| Add a Linux desktop build to CI | Todo | Operations | 2027-01-11 | 2027-01-22 |
| Real hosting and a staging environment | Todo | Operations | 2027-01-11 | 2027-02-12 |
| Platform: argon2 0.6 upgrade | Todo | Security | 2027-02-01 | 2027-02-12 |
| Platform: argon2 0.6 upgrade | Todo | Security | 2027-02-01 | 2027-02-12 |
| Disaster recovery for real money | Todo | Operations | 2027-03-01 | 2027-03-26 |
| Capacity testing on production-like hardware | Todo | Operations | 2027-03-15 | 2027-03-31 |

### Later (Q2 2027)

| Item | Status | Area | Start | Target |
|---|---|---|---|---|
| Independent security audit and penetration test | Todo | Security | 2027-04-05 | 2027-05-14 |
| Operator accounts with roles | Todo | Platform | 2027-04-05 | 2027-05-07 |
| Quantum blockchain experiment | Todo | Product | 2027-04-05 | 2027-06-30 |
| Upgrade PostgreSQL 17 to 19 (database and backup image together) | Todo | Operations | 2027-04-05 | 2027-04-30 |
| Upgrade PostgreSQL 17 to 19 (database and backup image together) | Todo | Operations | 2027-04-05 | 2027-04-30 |
| App features: payees, push notifications, certificate pinning | Todo | App | 2027-04-12 | 2027-05-28 |
| Double-entry accounting and general ledger | Todo | Platform | 2027-04-12 | 2027-06-04 |
| Customer support tooling and PDF statements | Todo | Product | 2027-05-03 | 2027-06-11 |
| Per-customer limits and more languages | Todo | Platform | 2027-05-03 | 2027-06-04 |
| Reconcile with the real bank's settlement files | Todo | Platform | 2027-05-17 | 2027-06-25 |

### Outside code (long lead)

| Item | Status | Area | Start | Target |
|---|---|---|---|---|
| Connect a real bank (rail adapter + certification) | Todo | Compliance | 2026-12-07 | 2027-06-30 |
| Regulatory and licensing route | Todo | Compliance | 2026-12-07 | 2027-06-30 |
| Card issuing | Todo | Compliance | 2027-07-01 | 2027-12-31 |

## How to use this page

Review the board, move items to In Progress and Done as work lands, then regenerate this page. If the page and the board disagree, the board is the live one.
