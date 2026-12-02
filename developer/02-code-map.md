# Code map: what is in the code, in numbers

*Generated on 2026-12-02 by `tools/code_stats.py`. Run it again after the code changes.*

> **How to trust these numbers.** A script read the text of every file and counted patterns. It is not a compiler, so
> numbers are close, not exact. Comments and the insides of text strings are ignored. "Production code" means
> everything above the `#[cfg(test)]` line of a Rust file; the rest is tests.

## 1. The whole thing at a glance

| | Backend (Rust) | Customer app (Dart) | Web consoles (JavaScript) |
|---|---:|---:|---:|
| Files | 56 | 48 | 4 |
| Lines in total | 14,993 | 7,708 | 854 |
| Lines of real code | 12,402 | 6,800 | 762 |
| Lines of comments (explanations) | 1,254 | 220 | 20 |
| Functions | 468 | 317 | 251 |
| of which wait for something (async) | 289 | 153 | - |
| Decisions: `if` | 276 | 195 | 45 |
| Decisions: `match` / `switch` blocks | 94 | 7 | - |
| ...their branches (`=>` arms) | 396 | - | - |
| Decisions: one-line `a ? b : c` | - | 146 | 91 |
| Loops: `for` | 57 | 41 | 5 |
| Loops: `while` | 2 | 1 | 0 |
| Loops: plain `loop` | 3 | - | - |
| Hidden loops (`.map`, `.filter`, `.fold`...) | 103 | 37 | 32 |
| Types you can create (struct/class/enum/trait) | 133 | 94 | - |
| Database questions (`sqlx::query`) | 232 | - | - |
| Automated tests | 239 | 80 | - |
| Risky shortcuts (`unwrap` / `expect`) in production code | 4 | - | - |
| `unsafe` blocks | 0 | - | - |

*Backend: about 29% of all Rust lines are tests (the 239 tests above, in `#[cfg(test)]` blocks at the bottom of files and in the test-only files `tests.rs`, `testutil.rs` and `test_support.rs`). The structure counts above (functions, decisions, loops) describe the real program only, not the tests.*
*SDKs (`bank-sdks`): 4 files, 419 lines of real code.*

## 2. What the words mean

| Word | Plain meaning | Why you care |
|---|---|---|
| **Function** | A named little job: "check the password", "move the money". | Fewer, smaller functions are easier to understand. |
| **Type** (struct, class, enum, trait) | A description of a thing: what an *Account* contains, or the list of ways something can *fail*. | Types stop mistakes: you cannot put a name where a number belongs. |
| **`if`** | A decision with two outcomes. | More decisions means more cases to think about. |
| **`match` / `switch`** | A decision with many outcomes (one per *branch*, written `=>` in Rust). | Rust makes you handle EVERY outcome, so none is forgotten. |
| **Loop** (`for`, `while`, `loop`) | Do something again and again. | Loops over money need care; see the "all or nothing" idea in the handbook. |
| **Hidden loop** | `.map`, `.filter`... do a loop in one line, over a list. | Same idea, shorter to write. |
| **`async` / `await`** | "This may take a while (the database, the network): wait without freezing everything." | Every database or network call is an `await` point. |
| **`?` (question mark, Rust)** | "If this failed, stop here and pass the failure upwards." | It is how errors travel to the person who must see them. |
| **`unwrap` / `expect`** | "I am sure this worked; crash if not." | Risky. Counted so you can see where the code is brave. |
| **Nesting depth** | How many `{ }` boxes sit inside each other. | Deeper means harder to read. |

## 3. The layers, one by one

A *layer* is a group of files that do one kind of job. A request travels through the layers from the top down, and the answer travels back up.

### Backend (Rust)

| Layer | Files | Code lines | Functions | `if` | Loops (for+while+loop) | Types | Database questions | Tests |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1  Start-up and wiring | 1 | 275 | 11 | 9 | 0 | 0 | 2 | 0 |
| 2  HTTP reception desk | 12 | 1,803 | 130 | 24 | 0 | 44 | 0 | 8 |
| 3  Banking rules (the cashier) | 5 | 1,304 | 46 | 39 | 6 | 7 | 36 | 25 |
| 4  Security and records | 6 | 1,397 | 56 | 39 | 6 | 9 | 49 | 36 |
| 5  Money in: UPI, cards, owed money, review | 11 | 2,542 | 50 | 57 | 11 | 24 | 58 | 66 |
| 6  Platform for companies (tenants, payouts, webhooks) | 9 | 3,435 | 94 | 65 | 19 | 21 | 83 | 63 |
| 7  Bank connections (rails) | 3 | 470 | 30 | 8 | 0 | 14 | 0 | 12 |
| 8  Ledger integrity, monitoring, background jobs | 3 | 377 | 17 | 13 | 8 | 7 | 0 | 8 |
| 9  Test helpers | 1 | 12 | 0 | 0 | 0 | 0 | 0 | 0 |
| other | 5 | 787 | 34 | 22 | 12 | 7 | 4 | 21 |

### Customer app (Dart / Flutter)

| Layer | Files | Code lines | Functions | `if` | Loops (for+while+loop) | Types | Tests |
|---|---:|---:|---:|---:|---:|---:|---:|
| A  Talking to the bank (api) | 2 | 370 | 38 | 10 | 2 | 10 | 0 |
| B  What the app remembers (state, storage) | 2 | 282 | 47 | 16 | 3 | 7 | 0 |
| C  Look and feel (theme) | 3 | 530 | 19 | 1 | 2 | 2 | 0 |
| D  Screens | 21 | 2,709 | 85 | 110 | 15 | 34 | 0 |
| E  Reusable pieces (widgets, aurora) | 10 | 1,207 | 50 | 20 | 10 | 33 | 0 |
| F  Start-up | 1 | 81 | 7 | 3 | 0 | 3 | 0 |
| G  Tests | 8 | 1,581 | 65 | 33 | 10 | 2 | 80 |
| other | 1 | 40 | 6 | 2 | 0 | 3 | 0 |

### Web consoles (JavaScript)

| Layer | Files | Code lines | Functions | `if` | Loops (for+while+loop) | Tests |
|---|---:|---:|---:|---:|---:|---:|
| Consoles (operator and client portal) | 3 | 732 | 247 | 44 | 5 | 0 |
| other | 1 | 30 | 4 | 1 | 0 | 0 |

## 4. The database (the filing cabinets)

- **10 migration files** (each one is a numbered change to the filing cabinets, applied in order).
- **28 tables**, **16 indexes** (fast look-up shortcuts).
- **62 CHECK rules** (the database itself refuses wrong values, such as a negative balance), **23 links between tables**, **16 UNIQUE rules** (no duplicates).

| File | Tables made | Rules (CHECK) |
|---|---:|---:|
| `migrations/0001_init.sql` | 8 | 5 |
| `migrations/0002_card_payments.sql` | 1 | 2 |
| `migrations/0003_refunds_disputes_fees.sql` | 2 | 7 |
| `migrations/0004_operations.sql` | 5 | 10 |
| `migrations/0005_platform.sql` | 5 | 13 |
| `migrations/0006_controls_fees_routing.sql` | 3 | 22 |
| `migrations/0007_two_factor_mpin.sql` | 2 | 0 |
| `migrations/0008_password_reset.sql` | 1 | 0 |
| `migrations/0009_customer_limit.sql` | 0 | 1 |
| `migrations/0010_operators.sql` | 1 | 2 |

## 5. File by file

Sorted by size inside each repo. *Nest* = deepest `{ }` nesting. A high number means a harder file to read.

### bank-platform

| File | Code lines | Functions | `if` | Loops | Tests | Nest |
|---|---:|---:|---:|---:|---:|---:|
| `src/tenant/tests.rs` | 1,168 | 0 | 0 | 0 | 55 | 0 |
| `src/bank.rs` | 829 | 32 | 27 | 6 | 21 | 5 |
| `src/security.rs` | 722 | 24 | 21 | 5 | 14 | 5 |
| `src/api_v1.rs` | 618 | 56 | 0 | 0 | 0 | 3 |
| `src/tenant/mod.rs` | 557 | 33 | 13 | 2 | 0 | 4 |
| `src/cards.rs` | 446 | 7 | 8 | 0 | 15 | 5 |
| `src/cards/refunds.rs` | 399 | 7 | 10 | 0 | 11 | 6 |
| `src/payments.rs` | 392 | 9 | 12 | 1 | 12 | 5 |
| `ui/common.js` | 361 | 77 | 30 | 4 | 0 | 5 |
| `src/webhooks.rs` | 342 | 12 | 9 | 3 | 5 | 5 |
| `src/tenant/payouts.rs` | 339 | 11 | 6 | 1 | 0 | 4 |
| `src/tenant/fees.rs` | 327 | 11 | 12 | 5 | 3 | 5 |
| `src/auth.rs` | 310 | 19 | 7 | 0 | 11 | 4 |
| `src/tenant/collections.rs` | 290 | 9 | 10 | 1 | 0 | 4 |
| `src/cards/disputes.rs` | 286 | 5 | 6 | 0 | 10 | 6 |
| `src/pdf.rs` | 280 | 8 | 11 | 7 | 6 | 4 |
| `src/main.rs` | 275 | 11 | 9 | 0 | 0 | 4 |
| `src/cards/settlement.rs` | 249 | 2 | 9 | 5 | 3 | 5 |
| `src/routes/admin.rs` | 225 | 16 | 5 | 0 | 0 | 3 |
| `src/cards/resolve.rs` | 212 | 4 | 6 | 0 | 5 | 6 |
| `src/rails/mod.rs` | 206 | 12 | 3 | 0 | 5 | 4 |
| `src/tenant/controls.rs` | 205 | 11 | 10 | 1 | 0 | 5 |
| `ui/operator.js` | 204 | 75 | 6 | 1 | 0 | 7 |
| `src/errors.rs` | 201 | 4 | 1 | 0 | 0 | 4 |
| `src/receivables.rs` | 180 | 6 | 4 | 0 | 2 | 4 |
| `src/reset.rs` | 175 | 4 | 4 | 0 | 5 | 3 |
| `src/operators.rs` | 174 | 9 | 4 | 0 | 3 | 3 |
| `src/routes/caller.rs` | 173 | 6 | 2 | 0 | 6 | 3 |
| `ui/portal.js` | 167 | 95 | 8 | 0 | 0 | 7 |
| `src/tenant/routing.rs` | 163 | 6 | 5 | 5 | 0 | 5 |
| `src/rails/router.rs` | 157 | 9 | 1 | 0 | 4 | 3 |
| `src/routes/auth.rs` | 154 | 15 | 1 | 0 | 0 | 2 |
| `experiments/merkle-proofs/src/lib.rs` | 147 | 7 | 4 | 2 | 6 | 3 |
| `src/routes/accounts.rs` | 145 | 11 | 0 | 0 | 0 | 2 |
| `src/secretbox.rs` | 145 | 9 | 3 | 0 | 6 | 3 |
| `src/chain.rs` | 144 | 7 | 3 | 1 | 4 | 4 |
| `src/cards/report.rs` | 138 | 2 | 0 | 4 | 2 | 5 |
| `src/routes/middleware.rs` | 135 | 6 | 10 | 0 | 1 | 4 |
| `src/worker.rs` | 123 | 3 | 9 | 2 | 2 | 8 |
| `src/cards/test_support.rs` | 116 | 0 | 0 | 0 | 0 | 0 |
| `src/metrics.rs` | 110 | 7 | 1 | 5 | 2 | 4 |
| `src/rails/simulator.rs` | 107 | 9 | 4 | 0 | 3 | 4 |
| `src/upi.rs` | 106 | 8 | 2 | 1 | 6 | 3 |
| `src/models.rs` | 99 | 2 | 0 | 0 | 0 | 3 |
| `src/currency.rs` | 93 | 5 | 5 | 0 | 4 | 2 |
| `src/routes/upi.rs` | 83 | 5 | 1 | 0 | 0 | 4 |
| `src/controls.rs` | 82 | 3 | 6 | 0 | 0 | 3 |
| `src/ratelimit.rs` | 77 | 3 | 5 | 0 | 4 | 3 |
| `src/audit.rs` | 76 | 3 | 0 | 1 | 2 | 3 |
| `src/ui.rs` | 60 | 2 | 0 | 0 | 1 | 2 |
| `src/routes/chain.rs` | 57 | 5 | 0 | 0 | 0 | 2 |
| `src/routes/mod.rs` | 56 | 1 | 0 | 0 | 0 | 2 |
| `src/routes/health.rs` | 53 | 3 | 5 | 0 | 0 | 2 |
| `src/routes/cards.rs` | 44 | 4 | 0 | 0 | 0 | 2 |
| `src/tenant/overview.rs` | 44 | 1 | 0 | 1 | 0 | 4 |
| `experiments/merkle-proofs/src/main.rs` | 41 | 1 | 0 | 3 | 0 | 3 |
| `src/notify.rs` | 37 | 3 | 2 | 0 | 0 | 4 |
| `loadtest/k6.js` | 30 | 4 | 1 | 0 | 0 | 3 |
| `src/review.rs` | 18 | 0 | 0 | 0 | 0 | 1 |
| `src/testutil.rs` | 12 | 0 | 0 | 0 | 0 | 0 |

### bank-app

| File | Code lines | Functions | `if` | Loops | Tests | Nest |
|---|---:|---:|---:|---:|---:|---:|
| `lib/theme/app_theme.dart` | 356 | 10 | 1 | 0 | 0 | 2 |
| `lib/ui/login_screen.dart` | 355 | 10 | 15 | 0 | 0 | 6 |
| `test/widget_test.dart` | 333 | 18 | 0 | 0 | 17 | 3 |
| `lib/ui/add_money_page.dart` | 319 | 14 | 16 | 2 | 0 | 4 |
| `lib/api/bank_api.dart` | 315 | 34 | 6 | 0 | 0 | 3 |
| `test/security_test.dart` | 298 | 14 | 0 | 0 | 15 | 3 |
| `lib/ui/widgets.dart` | 294 | 15 | 5 | 1 | 0 | 3 |
| `lib/ui/send_money_page.dart` | 261 | 7 | 17 | 4 | 0 | 5 |
| `test/theme_test.dart` | 241 | 10 | 2 | 6 | 15 | 6 |
| `test/fake_bank.dart` | 222 | 3 | 29 | 1 | 0 | 5 |
| `lib/ui/aurora/navigation.dart` | 201 | 3 | 0 | 2 | 0 | 2 |
| `lib/state/app_state.dart` | 197 | 20 | 16 | 3 | 0 | 5 |
| `lib/ui/aurora/cards.dart` | 176 | 7 | 0 | 1 | 0 | 3 |
| `lib/ui/security/forgot_password.dart` | 175 | 6 | 10 | 0 | 0 | 3 |
| `lib/ui/accounts_page.dart` | 173 | 7 | 14 | 3 | 0 | 4 |
| `test/aurora_test.dart` | 173 | 8 | 0 | 2 | 11 | 4 |
| `lib/ui/aurora/charts.dart` | 171 | 9 | 1 | 3 | 0 | 3 |
| `lib/ui/security/two_factor_dialogs.dart` | 158 | 3 | 7 | 0 | 0 | 2 |
| `lib/ui/dashboard/account_carousel.dart` | 151 | 5 | 2 | 1 | 0 | 4 |
| `lib/theme/tokens.dart` | 148 | 6 | 0 | 2 | 0 | 2 |
| `lib/ui/aurora/backdrop.dart` | 147 | 4 | 0 | 0 | 0 | 3 |
| `lib/ui/home_shell.dart` | 141 | 4 | 4 | 0 | 0 | 3 |
| `test/biometric_test.dart` | 130 | 7 | 2 | 0 | 8 | 3 |
| `lib/ui/dashboard_page.dart` | 122 | 4 | 2 | 0 | 0 | 3 |
| `lib/ui/security/lock_screen.dart` | 117 | 6 | 7 | 0 | 0 | 3 |
| `lib/ui/security/mpin_dialogs.dart` | 111 | 2 | 6 | 0 | 0 | 3 |
| `lib/ui/security/security_card.dart` | 109 | 2 | 2 | 0 | 0 | 2 |
| `test/bank_api_test.dart` | 109 | 3 | 0 | 0 | 9 | 3 |
| `lib/ui/command_palette.dart` | 100 | 6 | 2 | 1 | 0 | 3 |
| `lib/ui/insights.dart` | 99 | 6 | 13 | 3 | 0 | 3 |
| `lib/ui/settings_page.dart` | 90 | 1 | 0 | 0 | 0 | 3 |
| `lib/storage/stores.dart` | 85 | 27 | 0 | 0 | 0 | 3 |
| `lib/main.dart` | 81 | 7 | 3 | 0 | 0 | 3 |
| `test/money_test.dart` | 75 | 2 | 0 | 1 | 5 | 4 |
| `lib/ui/dashboard/balance_hero.dart` | 67 | 1 | 0 | 2 | 0 | 3 |
| `lib/ui/security/pin_field.dart` | 67 | 2 | 1 | 0 | 0 | 2 |
| `lib/ui/common.dart` | 61 | 4 | 1 | 0 | 0 | 2 |
| `lib/api/money.dart` | 55 | 4 | 4 | 2 | 0 | 2 |
| `lib/ui/dashboard/open_account_dialog.dart` | 52 | 1 | 2 | 1 | 0 | 2 |
| `lib/ui/dashboard/recent_activity.dart` | 51 | 1 | 3 | 1 | 0 | 2 |
| `lib/ui/txn_row.dart` | 48 | 1 | 0 | 0 | 0 | 2 |
| `lib/ui/dashboard/week_flow_card.dart` | 45 | 2 | 0 | 0 | 0 | 2 |
| `lib/ui/dashboard/quick_actions.dart` | 41 | 1 | 0 | 0 | 0 | 2 |
| `lib/security/biometrics.dart` | 40 | 6 | 2 | 0 | 0 | 3 |
| `lib/theme/theme_controller.dart` | 26 | 3 | 0 | 0 | 0 | 3 |
| `lib/ui/aurora.dart` | 6 | 0 | 0 | 0 | 0 | 0 |
| `lib/ui/aurora/motion.dart` | 4 | 1 | 0 | 0 | 0 | 0 |
| `lib/ui/security_ui.dart` | 4 | 0 | 0 | 0 | 0 | 0 |

### bank-sdks

| File | Code lines | Functions | `if` | Loops | Tests | Nest |
|---|---:|---:|---:|---:|---:|---:|
| `dart/lib/bank_client.dart` | 164 | 37 | 12 | 3 | 0 | 5 |
| `js/bank-client.mjs` | 149 | 5 | 5 | 1 | 0 | 6 |
| `dart/test/bank_client_test.dart` | 56 | 3 | 0 | 1 | 2 | 3 |
| `js/test.mjs` | 50 | 7 | 0 | 1 | 0 | 2 |

## 6. The longest functions (where to read slowly)

Long functions hide the most surprises. These are the 12 longest in the backend. Each has step-by-step comments in plain words where it matters.

| Function | File | Starts at line | Length (lines) |
|---|---|---:|---:|
| `main` | `src/main.rs` | 228 | 147 |
| `create_payout` | `src/tenant/payouts.rs` | 84 | 118 |
| `discrepancies` | `src/cards/settlement.rs` | 93 | 114 |
| `transfer` | `src/bank.rs` | 263 | 112 |
| `apply_dispute_event` | `src/cards/disputes.rs` | 23 | 96 |
| `create_collection` | `src/tenant/collections.rs` | 83 | 96 |
| `statement` | `src/pdf.rs` | 106 | 82 |
| `refund` | `src/cards/refunds.rs` | 47 | 80 |
| `apply_captured` | `src/cards.rs` | 307 | 69 |
| `fmt` | `src/errors.rs` | 84 | 68 |
| `apply_refund_event` | `src/cards/refunds.rs` | 164 | 62 |
| `confirm` | `src/payments.rs` | 160 | 60 |

## 7. How big are the functions?

Of **464** backend functions: **365** are 20 lines or fewer, **84** are 21 to 50 lines, **15** are longer than 50 lines.

## 8. Every file, and what is inside

Read this like a table of contents. The first column is the file, then what the file says about itself, then the main things it offers to the rest of the program (`fn` = function).

### bank-platform

| File | What it is for | Main names inside |
|---|---|---|
| `experiments/merkle-proofs/src/lib.rs` | A Merkle tree over ledger blocks, with short inclusion proofs. | `fn leaf_hash`, `fn root`, `fn prove`, `fn verify`, `fn proof_bytes`, `struct Step` |
| `experiments/merkle-proofs/src/main.rs` | Measures it: how long a proof takes to build and check, how big it is, and how that compares with re-checking a |  |
| `loadtest/k6.js` | Load test for the bank service (k6). It signs up customers, opens accounts, deposits, and transfers between two |  |
| `src/api_v1.rs` | The client-facing API (`/v1`) and the operator endpoints that create clients. | `fn routes`, `struct TenantAuth` |
| `src/audit.rs` | The audit log: a permanent record of everything an administrator does. | `fn actor_for`, `fn record`, `fn recent`, `struct AuditEntry` |
| `src/auth.rs` | Customer login: register, log in, check a token, log out. | `fn new`, `fn with_secret_box`, `fn register`, `fn login`, `fn login_step`, `fn start_session`, `fn logout_all` and 13 more |
| `src/bank.rs` | The rules of the bank, stored in PostgreSQL. No HTTP in here. | `fn new`, `fn open`, `fn pool`, `fn ping`, `fn open_account`, `fn get_account_for`, `fn list_accounts` and 21 more |
| `src/cards/disputes.rs` | Disputes (chargebacks): the cardholder's bank asks for the money back. | `fn apply_dispute_event`, `fn contest_dispute`, `fn hold`, `fn set_status` |
| `src/cards/refunds.rs` | Refunds: sending money back to the customer's card. | `fn refund`, `fn apply_refund_event`, `fn set_refund_status`, `fn reverse_refund_in`, `struct Refund` |
| `src/cards/report.rs` | Numbers for the finance team: what was captured, what the provider charged, | `fn report`, `fn review_items`, `struct CurrencyReport`, `struct CardReport` |
| `src/cards/resolve.rs` | How an administrator settles a review item. Every action here is meant to be | `fn resolve_review` |
| `src/cards/settlement.rs` | Settlement reconciliation: does the provider's own report agree with our records? | `fn import_settlement`, `fn discrepancies`, `struct SettlementLine`, `struct ImportResult`, `struct Discrepancy` |
| `src/cards/test_support.rs` | Helpers shared by the card tests (not part of the real server). | `fn spawn_fake_provider`, `fn setup_with`, `fn setup`, `fn captured_event`, `fn captured_event_with_fees`, `fn refund_event`, `fn dispute_event` and 3 more |
| `src/cards.rs` | Credit and debit card payments, the safe way. | `fn new`, `fn create_order`, `fn get_order`, `fn handle_webhook`, `struct CardConfig`, `struct CardOrder`, `enum WebhookOutcome` and 1 more |
| `src/chain.rs` | A tamper-evident ledger: a hash chain ("blockchain") of every transaction. | `fn genesis`, `fn build_block`, `fn new`, `fn feed`, `fn finish`, `fn verify`, `struct Block` and 3 more |
| `src/controls.rs` | Who may send money out, and how much. Enforced inside the same database transaction that | `fn outflow_last_day`, `fn outflow_last_day_for_customer`, `fn check_outflow_in` |
| `src/currency.rs` | World currencies and exchange-rate math. No floating point anywhere. | `fn validate`, `fn parse_rate`, `fn format_rate`, `fn convert` |
| `src/errors.rs` | Every failure the bank can report, and the HTTP status it maps to. | `fn is_unique_violation`, `enum BankError` |
| `src/main.rs` | Entry point. Reads settings from environment variables, connects to |  |
| `src/metrics.rs` | Numbers for monitoring, in the Prometheus text format (`GET /metrics`, admin token). | `fn new`, `fn request`, `fn latency`, `fn event`, `fn set_chain_ok`, `fn chain_ok`, `fn render` and 1 more |
| `src/models.rs` | The data the bank stores. No logic here. | `fn parse`, `fn as_str`, `struct Account`, `enum TransactionKind`, `struct Transaction`, `struct TransferReceipt` |
| `src/notify.rs` | Sending a message to a person (an email or an SMS) without this program knowing which company delivers it. | `fn new`, `fn is_configured`, `fn send`, `struct Notifier` |
| `src/operators.rs` | Named bank staff (operators) with roles. | `fn parse`, `fn as_str`, `fn allows`, `fn valid_name`, `fn create`, `fn list`, `fn disable` and 5 more |
| `src/payments.rs` | UPI payment sessions, stored in PostgreSQL. | `fn new`, `fn create`, `fn get`, `fn confirm`, `fn record_unmatched`, `fn unmatched_items`, `fn resolve_unmatched` and 3 more |
| `src/pdf.rs` | A small, dependency-free account statement as a PDF. | `fn format_minor`, `fn utc_text`, `fn statement` |
| `src/rails/mod.rs` | Rails: the roads money travels on outside this system (UPI, IMPS, NEFT, RTGS). | `fn as_str`, `fn limits`, `fn validate_payout`, `fn new`, `fn register_live`, `fn sandbox`, `fn live_adapters` and 10 more |
| `src/rails/router.rs` | Choosing between several banks for the same rail. | `fn new`, `fn is_open`, `fn record_success`, `fn record_failure`, `fn order`, `struct RouteRule`, `struct Router` |
| `src/rails/simulator.rs` | A pretend bank, used for ALL test-mode traffic. | `fn new`, `struct Simulator` |
| `src/ratelimit.rs` | A simple per-client request limiter: "at most N requests per minute per bucket". | `fn new`, `fn check`, `fn bucket_for`, `struct RateLimiter` |
| `src/receivables.rs` | Receivables: money a customer owes the bank. | `fn create_and_sweep`, `fn collect_in`, `fn receivables`, `fn collect_receivable`, `fn write_off_receivable`, `struct Receivable` |
| `src/reset.rs` | Forgot-password, in plain words. | `fn request_password_reset`, `fn confirm_password_reset` |
| `src/review.rs` | Things a person must look at, in one shape, whatever part of the bank they came from. | `struct ReviewItem`, `struct Resolution` |
| `src/routes/accounts.rs` | Customer accounts and money: open, list, withdraw, transfer, statements, exchange rates. | `fn routes` |
| `src/routes/admin.rs` | Operator-only endpoints: refunds, review queue, receivables, disputes, settlements, audit log. | `fn routes` |
| `src/routes/auth.rs` | Customer sign-in: register, log in (with an optional second step), two-factor, MPIN, sign out. | `fn routes` |
| `src/routes/caller.rs` | Who is calling: customer login, operator token, and shortcuts for optional services. | `fn bearer`, `fn admin`, `fn audited`, `fn payments`, `fn cards`, `struct AuthUser` |
| `src/routes/cards.rs` | Card payments: create an order, read it, and the provider's signed webhook. | `fn routes` |
| `src/routes/chain.rs` | The tamper-evident hash chain: read it, verify it, publish anchors. | `fn routes`, `struct LimitQuery` |
| `src/routes/health.rs` | Liveness, readiness and the Prometheus metrics page. | `fn routes` |
| `src/routes/middleware.rs` | Layers around every request: security headers, request metrics, browser access (CORS), rate limits. | `fn security_headers`, `fn observe`, `fn origin_allowed`, `fn cors`, `fn rate_limit` |
| `src/routes/mod.rs` | The HTTP endpoints. Each handler: read the request, call the bank, return JSON. | `fn router`, `struct AppState` |
| `src/routes/upi.rs` | Adding money by UPI: payment sessions, the QR code, and the bank's signed confirmation. | `fn routes`, `struct NewSessionBody` |
| `src/secretbox.rs` | Locking small secrets before they go into the database (used for two-factor secrets), with key rotation. | `fn from_hex`, `fn with_previous`, `fn seal`, `fn open`, `fn is_current`, `fn current_id`, `fn is_locked` and 1 more |
| `src/security.rs` | Extra sign-in and payment safety for customers: two-factor codes and the MPIN. | `fn base32_encode`, `fn base32_decode`, `fn totp_code`, `fn match_step`, `fn mpin_is_acceptable`, `fn security_status`, `fn rotate_two_factor_secrets` and 10 more |
| `src/tenant/collections.rs` | Collections: money coming IN through a rail (a UPI collect request to a payer). | `fn create_collection`, `fn get_collection`, `fn list_collections`, `fn sandbox_resolve_collection`, `fn mark_collection_succeeded`, `fn mark_collection_failed`, `fn expire_collections` and 2 more |
| `src/tenant/controls.rs` | A client's tools to control its own customers and accounts: freeze, limits, close, KYC status. | `fn tenant_settings`, `fn freeze_account`, `fn unfreeze_account`, `fn set_limits`, `fn close_account`, `fn set_customer_limit`, `fn set_kyc_status` and 5 more |
| `src/tenant/fees.rs` | What a client pays for using the platform, per rail, set by the operator per client. | `fn compute_fee`, `fn fee_schedule`, `fn set_fee_schedule`, `fn quote_fee`, `fn billing`, `fn operator_billing`, `fn fee_for_in` and 7 more |
| `src/tenant/mod.rs` | The platform: client companies ("tenants") use the bank through an API. | `fn as_str`, `fn parse`, `fn livemode`, `fn new`, `fn master_key`, `fn create_tenant`, `fn list_tenants` and 30 more |
| `src/tenant/overview.rs` | One call that feeds the operator dashboard's front page. | `fn overview`, `struct Overview` |
| `src/tenant/payouts.rs` | Payouts: sending money OUT through a rail (UPI, IMPS, NEFT, RTGS). | `fn create_payout`, `fn get_payout`, `fn list_payouts`, `fn sandbox_settle_payout`, `fn review_payouts`, `fn resolve_payout_review`, `fn mark_payout_settled` and 3 more |
| `src/tenant/routing.rs` | Picking the bank for a payment, and moving on to the next one only when that is SAFE. | `fn route`, `fn payout_via`, `fn collection_via`, `fn rail_status`, `fn set_route_rule`, `struct RailStatus` |
| `src/tenant/tests.rs` | Tests for the client platform: isolation, rails, payouts, collections, webhooks. |  |
| `src/testutil.rs` | Helpers shared by the tests (not compiled into the real server). | `fn insert_user` |
| `src/ui.rs` | The two web dashboards, served by the backend itself. | `fn routes` |
| `src/upi.rs` | UPI helpers: payment links, QR codes and signed-message checks. | `fn validate_vpa`, `fn format_amount`, `fn build_uri`, `fn qr_svg`, `fn sign`, `fn verify_signature`, `fn constant_time_eq` |
| `src/webhooks.rs` | Webhooks: telling a client company that something happened. | `fn webhook_secret`, `fn signature_header`, `fn verify_signature_header`, `fn is_public_ip`, `fn validate_url`, `fn emit`, `fn backoff_secs` and 3 more |
| `src/worker.rs` | Background jobs that run while the server is up: | `fn spawn`, `fn anchor_and_verify`, `fn recover_all`, `struct WorkerConfig` |
| `ui/common.js` | Shared building blocks for both web consoles (the operator console and the client portal). |  |
| `ui/operator.js` | Operator dashboard: onboard clients, resolve what needs a person, watch the system. */ |  |
| `ui/portal.js` | Client portal: a company sees and runs its own customers, accounts, payouts and webhooks. */ |  |

### bank-app

| File | What it is for | Main names inside |
|---|---|---|
| `lib/api/bank_api.dart` | Talks to the bank backend over HTTPS. Every screen goes through this one class, so there is one | `ApiException`, `Account`, `Txn`, `StatementPage`, `LoginStep`, `SecurityStatus`, `TwoFactorSetup` and 3 more |
| `lib/api/money.dart` | Money is always an integer in the smallest unit of a currency (paise for INR): 25000 = 250.00. | `fn formatMinor`, `fn newIdempotencyKey` |
| `lib/main.dart` |  | `BankApp` |
| `lib/security/biometrics.dart` | Fingerprint or face unlock, behind a small interface so it can be tested without a phone. | `Biometrics`, `LocalAuthBiometrics`, `NoBiometrics` |
| `lib/state/app_state.dart` | What the whole app knows: who is signed in and their accounts. Screens read this and call its methods; | `AppState`, `fn defaultBaseUrl` |
| `lib/storage/stores.dart` | Where the app keeps the sign-in token and the server address. | `TokenStore`, `SecureTokenStore`, `MemoryTokenStore`, `SettingsStore`, `PrefsSettingsStore`, `MemorySettingsStore` |
| `lib/theme/app_theme.dart` | The app's Material theme, built from the Tailwind tokens. Components follow Material UI conventions: | `SemanticColors`, `fn buildTheme` |
| `lib/theme/theme_controller.dart` | Remembers whether you chose light, dark, or "follow my phone". | `ThemeController` |
| `lib/theme/tokens.dart` | Design tokens: the same values Tailwind CSS uses (colour palette, 4-point spacing scale, radii, shadows), |  |
| `lib/ui/accounts_page.dart` | One account: its card on top, and below it every transaction, grouped by day. | `AccountDetailPage` |
| `lib/ui/add_money_page.dart` | "Add money": type an amount, get a UPI QR code, pay from any UPI app, and watch it arrive. | `AddMoneyPage` |
| `lib/ui/aurora/backdrop.dart` | The aurora backdrop, the scaffold that wears it, and frosted glass. | `AuroraBackground`, `AuroraScaffold`, `GlassCard` |
| `lib/ui/aurora/cards.dart` | Bank-card faces and the round quick-action buttons. | `AccountCardFace`, `CardChip`, `OrbAction` |
| `lib/ui/aurora/charts.dart` | Number count-up, the balance line, and the weekly in/out bars. | `CountUpText`, `Sparkline`, `FlowBars` |
| `lib/ui/aurora/motion.dart` | Whether the person asked the device for less animation. | `fn reduceMotion` |
| `lib/ui/aurora/navigation.dart` | The floating pill bar (phones) and the icon rail (wide screens). | `NavEntry`, `FloatingNavBar`, `SideRail` |
| `lib/ui/aurora.dart` | The Aurora look: night backdrop, frosted glass, bank cards, charts and |  |
| `lib/ui/command_palette.dart` | The Ctrl+K "jump to anything" box. | `PaletteAction`, `fn showCommandPalette` |
| `lib/ui/common.dart` | Small helpers every screen shares: error pop-ups, page spacing, the sign-out question. | `Constrained`, `fn showApiError`, `fn pagePadding`, `fn confirmSignOut` |
| `lib/ui/dashboard/account_carousel.dart` | Your accounts as swipeable bank cards. | `AccountsHeader`, `AccountCarousel`, `AccountCardView` |
| `lib/ui/dashboard/balance_hero.dart` | The total-balance panel with the balance line. | `BalanceHero` |
| `lib/ui/dashboard/open_account_dialog.dart` | The dialog that opens an account. Used from Home and from the command palette. | `fn showOpenAccountDialog` |
| `lib/ui/dashboard/quick_actions.dart` | The row of round shortcut buttons. | `QuickActions` |
| `lib/ui/dashboard/recent_activity.dart` | The latest transactions across all accounts. | `RecentActivity` |
| `lib/ui/dashboard/week_flow_card.dart` | Money in and out over the last seven days. | `WeekFlowCard` |
| `lib/ui/dashboard_page.dart` | The Home screen: your balance, your cards, quick buttons, and recent activity. | `DashboardPage` |
| `lib/ui/home_shell.dart` | The frame around the signed-in app: the top bar, the menu (side rail or bottom bar) and which page shows. | `HomeShell` |
| `lib/ui/insights.dart` | Small pure functions that turn statements into what the Home screen shows. No widgets, so they are easy to test. | `Flow`, `fn greeting`, `fn firstName`, `fn weeklyFlow`, `fn relativeTime` |
| `lib/ui/login_screen.dart` | The sign-in and sign-up screen, with the extra step for the one-time code. | `LoginScreen` |
| `lib/ui/security/forgot_password.dart` | Forgot password: ask for a code by email, then type the code and a new password. | `ForgotPasswordPage` |
| `lib/ui/security/lock_screen.dart` | Covers the app until the MPIN is entered. | `LockScreen` |
| `lib/ui/security/mpin_dialogs.dart` | Setting or changing the MPIN, and signing out everywhere. | `fn showSetMpinDialog`, `fn confirmSignOutEverywhere` |
| `lib/ui/security/pin_field.dart` | The 6-digit MPIN box and the dialog that asks for it. | `PinField`, `fn askMpin` |
| `lib/ui/security/security_card.dart` | The Settings card: two-factor, MPIN, sign out everywhere. | `SecurityCard`, `SettingRow` |
| `lib/ui/security/two_factor_dialogs.dart` | Turning two-factor on and off, and the one-time recovery codes. | `fn showEnableTwoFactorDialog`, `fn showRecoveryCodes`, `fn showDisableTwoFactorDialog` |
| `lib/ui/security_ui.dart` | MPIN and two-factor screens. Each piece lives in its own file under |  |
| `lib/ui/send_money_page.dart` | "Send money": choose from and to, type an amount, confirm, and enter the MPIN if one is set. | `SendMoneyPage` |
| `lib/ui/settings_page.dart` | Settings: who you are, light or dark, security options, and which bank server the app talks to. | `SettingsPage` |
| `lib/ui/txn_row.dart` | One line in a list of transactions: an icon, what happened, when, and the amount. | `TxnRow` |
| `lib/ui/widgets.dart` | Reusable pieces in the Tailwind / Material UI style. Screens are assembled from these, so a design change | `Tone`, `AppCard`, `StatusChip`, `IconBadge`, `Skeleton`, `AccountsSkeleton`, `EmptyState` and 6 more |
| `test/aurora_test.dart` |  | `fn txn`, `fn account` |
| `test/bank_api_test.dart` |  |  |
| `test/biometric_test.dart` | A pretend fingerprint sensor. | `FakeBiometrics`, `fn withSensor` |
| `test/fake_bank.dart` | A pretend bank server, so the app can be tested without a network. | `FakeBank`, `fn signedInState` |
| `test/money_test.dart` |  |  |
| `test/security_test.dart` |  | `fn forgotPasswordTests` |
| `test/theme_test.dart` |  |  |
| `test/widget_test.dart` | Pump the whole app (it picks sign-in or the signed-in screens itself). | `fn pumpApp`, `fn pumpPage` |

### bank-sdks

| File | What it is for | Main names inside |
|---|---|---|
| `dart/lib/bank_client.dart` | A client for the bank platform API, for Dart and Flutter. | `BankError`, `BankClient`, `fn verifyWebhook` |
| `dart/test/bank_client_test.dart` |  | `fn sign` |
| `js/bank-client.mjs` | A client for the bank platform API. Node 18+ (uses the built-in fetch). One file, no dependencies. |  |
| `js/test.mjs` | Run:  node --test sdk/js/test.mjs |  |

