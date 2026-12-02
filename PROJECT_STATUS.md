# Project status: what is done and what remains

Last generated: 2026-12-02 from the organisation's GitHub Project board, "Infinity Rail: status and roadmap" (private to the organisation). Re-run `python3 tools/project_status.py` after changing the board.

> **The honest summary:** the software is built, tested and published, but **no real bank is connected and live mode moves no money**. It is a sandbox platform, not a bank. The items under "Needs people outside the code" must happen before real money is ever involved.

## Done (31)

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
| Operator accounts with roles | Platform | Done: named operators with their own tokens and four roles (viewer, support, finance, admin) on all 35 admin endpoints, named audit entries, instant switch-off. Unit tests plus a live HTTP run with every role. See the follow-up for two-person approval and operator login with a second factor. |
| Platform: argon2 0.6 upgrade | Security | Done. argon2 0.6 with tests that hashes made by a different library (and by the old parameters) still verify, so nobody is locked out. 214 tests; CI passes. |
| Add a Linux desktop build to CI | Operations | Done. platforms.yml builds Android, Linux, Windows (VS 2022), macOS and iOS (unsigned) on every push; all five pass. |
| Key rotation for two-factor secrets | Security | Key ids in the stored text, SECRET_ENCRYPTION_KEY_PREVIOUS, and `bank_backend rotate-secrets`. Nobody is signed out. Tests cover rotation and unopenable secrets. |
| Central logs: Loki and Promtail | Operations | In the ops profile; 31 days; reads container log files read-only; Grafana data source; checked end to end with a test container. |
| SLOs, latency histogram and alert routing examples | Operations | 99.9% availability and 95% under 0.5 s targets, error-budget burn alert, slow-request warning, inhibit rule, PagerDuty/email examples. Validated with promtool and amtool. |
| Reference email gateway for NOTIFY_URL | Product | tools/notify-gateway: standard-library Python, 8 tests, header-injection and token checks. |
| Fingerprint/face unlock (code and fake-sensor tests) | App | local_auth behind an interface; off by default; never replaces the MPIN for payments; 8 tests. Not yet tried on a real device (tracked separately). |
| Platform builds in CI (Android, Linux, Windows, macOS, iOS) | Operations | platforms.yml builds all five on every push; iOS and macOS unsigned; Windows on Visual Studio 2022. |
| PostgreSQL 18 and 19 compatibility tested | Operations | All backend tests pass on 17, 18 and 19; CI also runs 19. The real database upgrade is a separate item. |
| Per-customer daily cap | Platform | Cap across all of a customer's accounts of one currency, race-safe, with API, OpenAPI, docs and SDK methods. |
| PDF account statements (backend) | Platform | GET /accounts/{id}/statement.pdf with a dependency-free PDF writer; checked in a real PDF reader. App button is a separate item. |
| Threat model document | Security | docs/THREAT_MODEL.md: assets, actors, 17 threats with what the code does and the honest gaps, and questions for an independent reviewer. |
| Merkle inclusion proof experiment | Product | experiments/merkle-proofs: RFC 6962 style, SHA-256 only; 660-byte proofs for a million blocks verified in about 2 microseconds; honest conclusions in its README. Not a quantum-safety claim. |
| Agent-neutral instructions (AGENTS.md) | Docs | One AGENTS.md per repo for any coding agent; CLAUDE.md, GEMINI.md and Copilot files point to it. |

## In progress: partly done (10)

Each says what is finished and what is left.

| Item | Area | Done and left |
|---|---|---|
| Secrets in a key manager, with rotation | Security | PARTLY DONE. Done: two-factor secrets locked with AES-256-GCM, key ids, previous keys and a rotate-secrets command (212 tests). Left: the key is still application-held; moving keys into a cloud KMS/HSM needs a cloud account and a decision on which. No other reversible secrets are stored (passwords, MPINs and API keys are one-way hashes). |
| Real email and SMS gateway | Product | PARTLY DONE. Done: tested reference email gateway. Left, needs a decision: choose a real mail and SMS provider and deploy the gateway; build SMS one-time codes (phone numbers, verification, a second-factor channel). |
| Biometric unlock in the app | App | PARTLY DONE. Done in code and tested with a fake sensor. Left: try it on a real Android phone and an iPhone, which is part of the item 'Real-device test pass'. |
| Mobile and desktop builds | App | PARTLY DONE. Done: all five platforms build in CI; Android release signing reads android/key.properties. Left: create and safeguard your Android upload key, store listings. Running on real devices is tracked in 'Real-device test pass'; iOS and macOS signing in its own deferred item. |
| Alert routing, log aggregation and SLOs | Operations | PARTLY DONE. Done: SLOs and burn-rate alerts, PagerDuty/email routing examples, central logs (Loki + Promtail, verified end to end). Left, needs people: connect Alertmanager to a real on-call person, agree the targets with clients, plan log retention and access control for real money. |
| Customer support tooling and PDF statements | Product | PARTLY DONE. Done: PDF statements (GET /accounts/{id}/statement.pdf). Left: staff look-up and case tools. (The statement download button and the client-API statement are tracked in their own item: 'Statement download button in the app, and client-API statements'.) |
| Per-customer limits and more languages | Platform | PARTLY DONE. Done: per-customer daily cap across all accounts of one currency (race-tested, SDKs updated). Left: more languages generated from openapi.yaml (not started). |
| Quality check of the videos | Docs | PARTLY DONE. Done: the three tours were re-recorded with narration that starts before each action and runs while the app types and loads; the recorder now reports silent stretches. Quiet stretches (2.5 s or more): console 2 (longest 3.2 s), computer app 7 (5.1 s), phone app 10 (7.3 s), down from up to 10 s before, but the tours are now 2 to 2.5 minutes. Left: someone listens to every voiceover start to finish, and the phone tour's pacing could be tightened further. |
| Quantum blockchain experiment | Product | PARTLY DONE. Done: experiment 3, Merkle inclusion proofs (experiments/merkle-proofs): 660-byte proofs for a million blocks, about 2 microseconds to verify, honest limits in its README. Left: hybrid key exchange (idea 2) and the reading list (idea 4). Signed anchors (idea 1) is tracked in its own item. Nothing here makes the bank quantum-safe. |
| Upgrade PostgreSQL 17 to 19 (database and backup image together) | Operations | PARTLY DONE. Done: the full test suite passes on PostgreSQL 17, 18 and 19, and CI now also runs it on 19. Left: the real upgrade of a live database (dump/restore or pg_upgrade), the backup image and a restore drill, staging first. |

## Needs people outside the code (4)

These are not coding tasks. They need a partner bank, lawyers or auditors.

| Item | Area | Why |
|---|---|---|
| Connect a real bank (rail adapter + certification) | Compliance | Needs a licensed partner or sponsor bank, their sandbox, the real adapter behind the Rail trait, and their sign-off. Until then live mode moves no money. |
| Regulatory and licensing route | Compliance | KYC/AML process, transaction monitoring, suspicious-activity reporting, licence or partner model, data-localisation rules. Needs legal advice. |
| Card issuing | Compliance | Needs a card-issuing sponsor bank and PCI certification. |
| iOS and macOS: signing and App Store (needs an Apple Developer account) | App | DEFERRED. No Apple hardware or account yet. CI already builds iOS and macOS unsigned on every push, so they will not silently break. When wanted: join the Apple Developer Program, create signing certificates and an App Store listing, test Face ID on a real iPhone, run on a real Mac. Until then ship web, Android, Windows and Linux. |

## Remaining engineering and operations work (11)

| Item | Area | Detail |
|---|---|---|
| Independent security audit and penetration test | Security | Prepared: docs/THREAT_MODEL.md lists assets, actors, threats, what the code does, honest gaps and questions for a reviewer. Left: hire an independent reviewer and pen-tester (people outside the code). |
| Real hosting and a staging environment | Operations | Managed PostgreSQL with failover, TLS ingress, staging with sandbox rails, rolling deploys. |
| Disaster recovery for real money | Operations | Point-in-time recovery, cross-region copy, scheduled restore drills. |
| Capacity testing on production-like hardware | Operations | The laptop run is a smoke test, not a capacity plan. Include bank-down and chaos cases. |
| Reconcile with the real bank's settlement files | Platform | Daily statement matching against actual settlements. |
| Double-entry accounting and general ledger | Platform | Fees are recorded but there is no general ledger. |
| App features: payees, push notifications, certificate pinning | App | Three app features in one item. (1) Payees by name: save a payee with a nickname (backend table and endpoints, app screen) so people do not paste full account ids. (2) Push notifications (needs a push provider account). (3) Certificate pinning (needs the real server certificate and a rotation plan). None started. |
| Real-device test pass | App | Run the Android APK, fingerprint/face unlock and the Linux build on real hardware; record what breaks. Needs a phone and a desktop session. |
| Two-person approval and a second factor for operators | Security | Operator roles exist, but one finance operator can approve a refund alone and operator tokens are long-lived bearer tokens. Add maker-checker approval for refunds, write-offs and rail changes, and an operator login with a second factor. |
| Statement download button in the app, and client-API statements | App | The PDF endpoint exists for customers. Add a download/share button in the Flutter app (web, Android, desktop) and a matching /v1 endpoint for client companies. |
| Post-quantum signed anchors (experiment 1) | Security | Sign published ledger anchors with a standardised post-quantum signature (SLH-DSA, FIPS 205, or ML-DSA, FIPS 204) in an isolated experiment, and record the result honestly. Name the exact algorithm and what it does not protect. |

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
| Quality check of the videos | In Progress | Docs | 2026-12-03 | 2026-12-08 |
| Real-device test pass | Todo | App | 2026-12-07 | 2026-12-18 |
| Customer support tooling and PDF statements | In Progress | Product | 2027-05-03 | 2027-06-11 |
| Per-customer limits and more languages | In Progress | Platform | 2027-05-03 | 2027-06-04 |

### Next (Q1 2027)

| Item | Status | Area | Start | Target |
|---|---|---|---|---|
| Real hosting and a staging environment | Todo | Operations | 2027-01-11 | 2027-02-12 |
| Statement download button in the app, and client-API statements | Todo | App | 2027-02-01 | 2027-02-26 |
| Disaster recovery for real money | Todo | Operations | 2027-03-01 | 2027-03-26 |
| Two-person approval and a second factor for operators | Todo | Security | 2027-03-01 | 2027-04-09 |
| Capacity testing on production-like hardware | Todo | Operations | 2027-03-15 | 2027-03-31 |

### Later (Q2 2027)

| Item | Status | Area | Start | Target |
|---|---|---|---|---|
| Independent security audit and penetration test | Todo | Security | 2027-04-05 | 2027-05-14 |
| Quantum blockchain experiment | In Progress | Product | 2027-04-05 | 2027-06-30 |
| Upgrade PostgreSQL 17 to 19 (database and backup image together) | In Progress | Operations | 2027-04-05 | 2027-04-30 |
| App features: payees, push notifications, certificate pinning | Todo | App | 2027-04-12 | 2027-05-28 |
| Double-entry accounting and general ledger | Todo | Platform | 2027-04-12 | 2027-06-04 |
| Post-quantum signed anchors (experiment 1) | Todo | Security | 2027-05-03 | 2027-06-11 |
| Reconcile with the real bank's settlement files | Todo | Platform | 2027-05-17 | 2027-06-25 |

### Outside code (long lead)

| Item | Status | Area | Start | Target |
|---|---|---|---|---|
| Connect a real bank (rail adapter + certification) | Todo | Compliance | 2026-12-07 | 2027-06-30 |
| Regulatory and licensing route | Todo | Compliance | 2026-12-07 | 2027-06-30 |
| Card issuing | Todo | Compliance | 2027-07-01 | 2027-12-31 |
| iOS and macOS: signing and App Store (needs an Apple Developer account) | Todo | App | 2027-07-01 | 2027-09-30 |

## How to use this page

Review the board, move items to In Progress and Done as work lands, then regenerate this page. If the page and the board disagree, the board is the live one.
