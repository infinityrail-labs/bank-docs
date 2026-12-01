# 3. Backend walkthrough (Rust)
> **Want more depth?** Each layer has its own detailed page: [the layer pages](layers/README.md).

Repo: `bank-platform`. Folder: `src/`. About 49 Rust files; exact numbers per file are in [the code map](02-code-map.md).
Read the layers in the order below. Each layer says **what it is for**, **which files**, **the types to know**, and **what to read first**.

> **New to Rust?** Three things make the code look unusual:
> - `Result<T, BankError>` means "this either gives a `T` or fails with a named reason". The `?` after a call means "if that failed, stop and pass the failure up".
> - `async` / `.await` mark places where the program waits (for the database or the network) without freezing everything else.
> - A `struct` is a record (like a form with named boxes), an `enum` is "one of these choices", a `trait` is "anything that can do these jobs".

## Layer 1: Start-up (`main.rs`)
**For:** turn the settings into a running server. It reads environment variables (database address, secrets, optional features), runs the database migrations, builds the objects the rest needs, starts the background jobs, and listens for requests.
**Read first:** the doc comment at the top lists every setting. The function `main` is the longest single function; read it top to bottom once.
**Types:** none of its own. It builds `AppState`.

## Layer 2: HTTP reception desk (`routes/`, `api_v1.rs`, `ui.rs`)
**For:** speak HTTP. Each function ("handler") does the same five steps:
1. read the request (the address, the headers, the JSON body),
2. find out **who is calling** (`routes/caller.rs`),
3. call exactly one rule in a lower layer,
4. wrap the answer as JSON,
5. let errors flow out as `BankError`, which becomes the right HTTP status (`errors.rs`).

| File | Area |
|---|---|
| `routes/mod.rs` | `AppState` (everything handlers share) and `router()`, a list of the areas |
| `routes/auth.rs` | register, login, two-factor, MPIN, sign out |
| `routes/accounts.rs` | accounts, deposits (staff), withdrawals, transfers, statements, exchange rates |
| `routes/upi.rs` | add money by UPI, the QR code, the bank's confirmation |
| `routes/cards.rs` | card payments and the provider's webhook |
| `routes/admin.rs` | staff-only: refunds, review queue, owed money, disputes, settlements, audit |
| `routes/chain.rs` | read and verify the ledger, publish anchors |
| `routes/health.rs` | health, readiness, metrics |
| `routes/middleware.rs` | wraps *every* request: safety headers, metrics, browser access (CORS), rate limits |
| `routes/caller.rs` | "who is calling?": `AuthUser` (a customer), `admin()` (staff), shortcuts for optional services |
| `api_v1.rs` | the `/v1` API for client companies, plus staff tools that create clients |
| `ui.rs` | serves the two web consoles from files compiled into the program |

**Types to know:** `AppState` (shared tools: the bank, auth, payments, cards, platform, secrets, rate limiter), `AuthUser` (a signed-in customer), `TenantAuth` (a client company's API key), and a small request struct next to each handler (for example `TransferBody`).
**Read first:** `routes/mod.rs` (`router()` is a short list of areas), then `routes/accounts.rs` `transfer`. The whole list of endpoints: [API cheat sheet](09-api-cheatsheet.md).

## Layer 3: Banking rules (`bank.rs`, `controls.rs`, `currency.rs`, `models.rs`, `errors.rs`)
**For:** the **cashier**. No HTTP in here. Every function that changes money is one database transaction.
- `bank.rs`: open accounts, deposit, withdraw, **transfer**, statements, exchange rates, and access to the ledger.
- `controls.rs`: who may send out, how much (per payment and per 24 hours), frozen accounts, KYC caps. Checked **inside** the same transaction as the money change, so nothing can slip between the check and the change.
- `currency.rs`: world currencies and conversion with whole numbers only.
- `models.rs`: the records (`Account`, `Transaction`, `TransferReceipt`) with no logic.
- `errors.rs`: `BankError`, **every** way something can fail, each with a plain sentence and an HTTP status.

**Read first:** `bank.rs` `transfer` (it has a numbered plain-words list above it).
**Idea to hold on to:** *lock, check, change, record.* Both accounts are locked in a fixed order (so two transfers cannot wait on each other forever), everything is checked, the balances change, the ledger is written, and the transaction commits or rolls back as one.

## Layer 4: Security and records (`auth.rs`, `security.rs`, `ratelimit.rs`, `audit.rs`)
- `auth.rs`: sign up and sign in. Passwords are stored only as **Argon2id** hashes. A session token is random; only its SHA-256 fingerprint is stored. Five wrong passwords in 15 minutes lock that email for a while. An unknown email takes as long as a wrong password, so nobody can tell them apart by timing.
- `security.rs`: two-factor sign-in (one-time codes, RFC 6238), ten one-time recovery codes, the MPIN (6 digits, Argon2id hash, five wrong tries lock it for 30 minutes), "sign out everywhere". See `docs/CUSTOMER_SECURITY.md` in `bank-platform`.
- `ratelimit.rs`: at most N requests per minute per caller.
- `audit.rs`: an append-only record of everything staff do, written **before** the action.

**Types:** `Auth`, `User`, `LoginOutcome` (a session **or** a code challenge), `SecurityStatus`, `TwoFactorSetup`.

## Layer 5: Money in (`payments.rs`, `upi.rs`, `cards.rs` + `cards/`, `receivables.rs`, `review.rs`)
- **UPI** (`upi.rs`, `payments.rs`): build a payment link and QR code; a payment is credited only when the bank's **signed** message arrives. A late payment is still credited and flagged; an unmatched one is never lost (it goes to the review list).
- **Cards** (`cards.rs`, `cards/refunds.rs`, `disputes.rs`, `settlement.rs`, `report.rs`, `resolve.rs`): the customer pays on the provider's own checkout (card numbers **never** touch this system). We handle the provider's signed webhooks, refunds, chargebacks, and reconcile the provider's report with our records.
- `receivables.rs`: money a customer owes the bank (a lost chargeback, say).
- `review.rs`: one shape for "a person must look at this", whatever part of the bank it came from.

## Layer 6: Platform for companies (`tenant/`, `webhooks.rs`)
**For:** companies ("tenants") using the bank through the API with their own keys.
- `tenant/mod.rs`: tenants, API keys (test or live, shown once, stored hashed), customers, accounts, scoping by tenant **and** mode.
- `tenant/payouts.rs`: money **out** through a rail (UPI, IMPS, NEFT, RTGS). `create_payout` holds the money, asks the rail, and ends in one of four states (settled, processing, failed, review).
- `tenant/collections.rs`: money **in** (a UPI collect request).
- `tenant/fees.rs`: what a client pays, per rail (none, deducted, or invoiced).
- `tenant/controls.rs`: a client's tools to freeze, limit, close, and mark KYC.
- `tenant/routing.rs`: choose the bank for a payment, and move to the next bank **only when that is provably safe**.
- `tenant/overview.rs`: the numbers on the operator console's front page.
- `webhooks.rs`: tell a client "something happened". The event is written in the **same transaction** as the change (the "outbox" idea), then delivered signed, with retries, from a background job.

**Read first:** `tenant/payouts.rs` `create_payout`, then the tests in `tenant/tests.rs`: they read like a list of promises ("retrying a payout never sends money twice").

## Layer 7: Rails (`rails/`)
**For:** the roads to other banks, behind one small interface:

```rust
pub trait Rail: Send + Sync {
    fn name(&self) -> &'static str;
    async fn submit_payout(&self, request: &PayoutRequest) -> Result<RailAck, RailError>;
    async fn request_collection(&self, request: &CollectionRequest) -> Result<RailAck, RailError>;
    fn parse_callback(&self, headers: &HeaderMap, body: &[u8]) -> Result<RailEvent, RailError>;
}
```
- `rails/mod.rs`: the interface, validation and limits per rail, and `Rails` (which adapter handles which rail, per mode). **Test mode always uses the simulator; live mode has no rails until real adapters are registered**, so nothing can pretend to move real money.
- `rails/simulator.rs`: a pretend bank. A UPI address ending `@fail` is refused, `@pending` stays processing, `@timeout` never answers.
- `rails/router.rs`: pick among several banks for one rail (cheapest healthy one), with a circuit breaker.

To connect a real bank you write **one adapter** (see [How to change things](08-how-to-change-things.md)).

## Layer 8: Integrity and upkeep (`chain.rs`, `worker.rs`, `metrics.rs`)
- `chain.rs`: every transaction becomes a **block** holding the fingerprint (hash) of the block before it. Change any old block and every later fingerprint stops matching. The database also refuses to edit or delete blocks. **Anchors** are fingerprints published outside the bank.
- `worker.rs`: jobs that run while the server is up: deliver queued webhooks (every 5 s), close unanswered UPI requests (every 60 s), record an anchor and re-verify the whole chain (hourly), optionally collect owed money (off by default; it is a policy decision).
- `metrics.rs`: numbers for monitoring (Prometheus format).

## Patterns that repeat (learn these once)
| Pattern | What it looks like | Why |
|---|---|---|
| **Ask the database** | `sqlx::query("... WHERE id = $1").bind(id).fetch_one(&pool).await?` | Every question is a query with **placeholders** (`$1`), never text glued together, so nobody can inject SQL. |
| **One transaction** | `let mut tx = pool.begin().await?; ... tx.commit().await?;` | All or nothing. Dropping `tx` without commit undoes everything. |
| **Idempotency lock** | `SELECT pg_advisory_xact_lock(hash(key))` | Two requests with the same key wait for each other, so a retry cannot race the original. |
| **Slow work off the main path** | `tokio::task::spawn_blocking(...)` around Argon2 | Password hashing is deliberately slow; this keeps the server responsive. |
| **Failures are values** | `Err(BankError::InsufficientFunds)` | Each failure has a name, a sentence for people, and an HTTP status in `errors.rs`. |
| **Staff action** | `admin(&state, &headers)?; audited(&state, &actor, "action", ...).await?;` | Prove who, record first, then act. |

## How failures reach a person
1. A rule returns `Err(BankError::X)`.
2. Each layer above uses `?` to pass it up unchanged.
3. `errors.rs` turns it into an HTTP status and `{"error": "a sentence a person can read"}`.
4. The app shows that sentence. Database details are **never** shown; they are logged for operators.

## Tests
- **Where:** `#[cfg(test)]` blocks at the bottom of files, plus `tenant/tests.rs` (about a thousand lines of promises about the client platform).
- **How they run:** against a **real PostgreSQL** database (each test gets its own temporary one via `#[sqlx::test]`), not a pretend one.
- **How many:** see the "Automated tests" row in the [code map](02-code-map.md).
- **Run them:** see [How to change things](08-how-to-change-things.md).
