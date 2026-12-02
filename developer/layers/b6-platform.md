# Layer 6: The platform for companies (`tenant/`, `webhooks.rs`)

*Backend, layer 6 of 8. Generated numbers were measured on 2026-12-02.*

## In one sentence
This layer lets **other companies** ("tenants" or "clients") use the bank through an API: their own keys, customers and accounts, **payouts** (money out), **collections** (money in), fees, limits, and **webhooks** that tell them what happened.

## An everyday picture
A bank that rents out banking to businesses. Each business gets its own **sealed office**: it can see and spend only its own customers' money. It gets keys to the office (API keys, one set for a play-money **test** wing, one for the real **live** wing). When it asks the bank to pay someone, the bank first **sets the money aside**, then asks the road to the other bank, and phones the business back with the result.

## Ramu, Somu and Hari
Somu's shop is a tenant. He has his own sealed office with a play-money wing (test) and a real-money wing (live). When his computer asks the bank to pay a customer, Hari sets the money aside first, asks the other bank, and phones Somu back with a sealed message that is never lost.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 5, 7 and 8.*

## Where it sits
![Where it sits](../../diagrams/layer-b6-platform-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Co["Company server"] -->|"bk_test_... or bk_live_..."| API["api_v1.rs (layer 2)"]
  API --> Auth["tenant/mod.rs: authenticate the key, scope to (company, mode)"]
  Auth --> P["tenant/payouts.rs, collections.rs"]
  P --> F["fees.rs: price and charge once"]
  P --> Ctl["tenant/controls.rs: freeze, limits, KYC"]
  P --> R["tenant/routing.rs: pick a bank"]
  R --> Rails["Layer 7: rails"]
  P --> WH["webhooks.rs: queue the event, same transaction"]
  P --> Core["Layer 3: move money"]
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 9 |
| Lines in total | 3,963 |
| Lines of real code | 3,435 |
| Lines of comments (explanations) | 217 |
| Functions | 94 |
| Functions that wait (`async`) | 75 |
| Decisions: `if` | 65 |
| Decisions: `match` blocks, with their branches | 14, 45 branches |
| Loops (`for` + `while` + `loop`) | 19 |
| Hidden loops (`.map`, `.filter`, ...) | 21 |
| Types you can create | 21 |
| Database questions (`sqlx::query`) | 83 |
| Automated tests | 63 |
| Deepest `{ }` nesting in any file | 5 |
| Longest functions | `create_payout` (118 lines); `create_collection` (96 lines); `mark_collection_succeeded` (45 lines) |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `src/tenant/collections.rs` | 323 | 9 | 10 | 1 | 0 | Collections: money coming IN through a rail (a UPI collect request to a payer). |
| `src/tenant/controls.rs` | 241 | 11 | 10 | 1 | 0 | A client's tools to control its own customers and accounts: freeze, limits, close, KYC status. |
| `src/tenant/fees.rs` | 376 | 11 | 12 | 5 | 3 | What a client pays for using the platform, per rail, set by the operator per client. |
| `src/tenant/mod.rs` | 649 | 33 | 13 | 2 | 0 | The platform: client companies ("tenants") use the bank through an API. |
| `src/tenant/overview.rs` | 52 | 1 | 0 | 1 | 0 | One call that feeds the operator dashboard's front page. |
| `src/tenant/payouts.rs` | 390 | 11 | 6 | 1 | 0 | Payouts: sending money OUT through a rail (UPI, IMPS, NEFT, RTGS). |
| `src/tenant/routing.rs` | 185 | 6 | 5 | 5 | 0 | Picking the bank for a payment, and moving on to the next one only when that is SAFE. |
| `src/tenant/tests.rs` | 1,342 | 0 | 0 | 0 | 55 | Tests for the client platform: isolation, rails, payouts, collections, webhooks. |
| `src/webhooks.rs` | 405 | 12 | 9 | 3 | 5 | Webhooks: telling a client company that something happened. |

## Keys, modes and "sealed offices" (`tenant/mod.rs`)
- A **tenant** has **API keys**. A key is `bk_test_...` (the simulator, fake money) or `bk_live_...` (real banks, none connected yet). A key is shown **once**, when created, and only its SHA-256 fingerprint is stored.
- `authenticate` (called for every `/v1` request): the key must start with `bk_test_` or `bk_live_` (and be at most 100 characters); the key must exist and not be revoked; the tenant must be `active` (else `TenantSuspended`). `last_used_at` is updated at most **once a minute** per key, so it does not slow every request.
- The result is a **`TenantContext`** `{tenant_id, mode, key_id, rate_limit_per_min}`. **Every** query after this is scoped by `tenant_id` **and** `mode`. That is the whole isolation story:
  - one company can never read, spend or send from another company's accounts,
  - a test key can never see live data, and the reverse.
- A company's own end customers are rows in `users` that **cannot log in** (no password). The unique `(tenant_id, mode, external_ref)` is what makes "create customer" safe to repeat.

## A payout, step by step (`tenant/payouts.rs`)
The order protects the bank (it is the same idea as refunds in layer 5):

1. **In ONE database transaction:** check the idempotency key, check controls (frozen? limits? KYC?), take the money out of the account, save the payout as `pending`, charge the fee, and queue the `payout.created` webhook. The company can never overspend, and a crash here loses nothing.
2. **Ask the rail** (layer 7). The answer decides what happens next:

| Rail says | Meaning | Payout becomes | Money | Webhook |
|---|---|---|---|---|
| `Settled` | arrived | `settled` | stays out | `payout.settled` |
| `Accepted` | bank has it, final answer later | `processing` | held | later `payout.settled` / `payout.failed` |
| `Rejected` | bank definitely refused | `failed` | **returned** | `payout.failed` |
| `NotSent` | provably never left us | try the **next bank**; if none left: `failed`, money returned | returned | `payout.failed` |
| `Unavailable` | no clear answer (may or may not have happened) | `review` | **stays held** | `payout.review` |

3. **Retrying with the same `Idempotency-Key` never sends money twice** (it returns the same payout).

**Why `Unavailable` keeps the money held:** the payment may really have gone out. Giving the money back could pay the person twice. A human (operator, console Review tab) finds out what happened and chooses `confirm_settled` or `mark_failed`.

## Collections (`tenant/collections.rs`)
Money **in**: a UPI *collect request* to a payer's UPI address. Statuses: `pending`, `succeeded`, `failed`, `expired`. A background job (layer 8) expires requests nobody answered in time (every 60 seconds). A late payment is still credited.

## Fees (`tenant/fees.rs`)
`fee = fixed + (percent in basis points) of the amount`, rounded half up, raised to the `min` and capped at the `max`. Three modes per client:
| Mode | What happens |
|---|---|
| `none` | no fees |
| `deduct` | the fee is taken from the same account at once and credited to the platform's own fee account (visible in the ledger). If the payout then fails, the fee goes back. |
| `invoice` | nothing moves; every fee is recorded and totalled in the billing statement |

Each payout or collection is charged **once**, whatever retries happen (a database rule). Fee rails: `upi`, `imps`, `neft`, `rtgs` (payouts) and `collect` (money coming in).

## Controls (`tenant/controls.rs`)
A client's tools for its own customers and accounts: **freeze**, **unfreeze**, set **limits**, **close**, set a customer's **KYC** status. A freeze the **operator** applies cannot be undone by the client (`FrozenByOperator`). Closing needs a zero balance and nothing in flight (`AccountNotEmpty`).

## Routing (`tenant/routing.rs`, with `rails/router.rs`)
Pick the **cheapest healthy** bank that accepts the amount and rail. Move on to the next bank **only when that is provably safe**: that is, only on `NotSent`. A rejected payment would be rejected by any bank, and an unclear one may already have been sent. After repeated failures a bank is left alone for a while (a **circuit breaker**), shown as `circuit_open` in the operator console.

## Webhooks (`webhooks.rs`): why no event is ever lost
1. **The outbox:** the event row is written in the **same transaction** as the change. A change never happens without its event, and an event never exists for a change that rolled back.
2. **Delivery:** a background job delivers pending events, **signed**, and retries failures with growing delays (30 s, 1 min, 2 min, ... up to 6 hours) for up to **12 attempts**, then marks them `failed`. The company can always read what it missed with `GET /v1/events`.
3. **The signature:** `X-Bank-Signature: t=<unix seconds>,v1=<hex HMAC-SHA256 of "<t>.<raw body>">`, made with the company's webhook secret. A receiver should reject a `t` older than 5 minutes (replay protection). The secret is **derived** from the platform master key, never stored, and can be rotated.
4. **Not aimable at our own network:** only public `https` URLs are accepted; every address the name resolves to is checked **at delivery time**; redirects are never followed. A company cannot point our server at our internal network.
5. **Several workers are safe:** while one delivery is being attempted the event is leased for 60 seconds so others leave it alone.

## The types to know
**`src/tenant/collections.rs`**

- `struct NewCollection`
- `struct Collection`

**`src/tenant/controls.rs`**

- `struct TenantLimits`: Limits the operator sets for one client.
- `struct TenantSettings`: Everything the operator has set for a client, as the client sees it.

**`src/tenant/fees.rs`**

- `struct FeeRule`
- `struct FeeSchedule`
- `struct FeeQuote`
- `struct BillingLine`
- `struct TenantBilling`

**`src/tenant/mod.rs`**

- `enum Mode`
- `struct TenantContext`: Who is calling and in which world.
- `struct Tenant`
- `struct ApiKeyInfo`
- `struct Customer`
- `struct EventRecord`
- `struct Platform`

**`src/tenant/overview.rs`**

- `struct Overview`

**`src/tenant/payouts.rs`**

- `struct NewPayout`
- `struct Payout`

**`src/tenant/routing.rs`**

- `struct RailStatus`

**`src/webhooks.rs`**

- `struct Webhooks`


## Public functions
**`src/tenant/collections.rs`**

- `async fn create_collection(&self, ctx: &TenantContext, idempotency_key: &str, request: NewCollection) -> Result<Collection, BankError>`
- `async fn get_collection(&self, ctx: &TenantContext, id: Uuid) -> Result<Collection, BankError>`
- `async fn list_collections(&self, ctx: &TenantContext, limit: i64) -> Result<Vec<Collection>, BankError>`
- `async fn sandbox_resolve_collection(&self, ctx: &TenantContext, id: Uuid, success: bool) -> Result<Collection, BankError>`: Test mode only: the payer approves (or refuses) a pending request.
- `async fn mark_collection_succeeded(&self, id: Uuid, reference: Option<&str>) -> Result<(), BankError>`
- `async fn mark_collection_failed(&self, id: Uuid, reason: &str) -> Result<(), BankError>`
- `async fn expire_collections(&self, now: i64) -> Result<usize, BankError>`: Close requests nobody answered in time.

**`src/tenant/controls.rs`**

- `async fn tenant_settings(&self, tenant_id: Uuid) -> Result<TenantSettings, BankError>`
- `async fn freeze_account(&self, ctx: &TenantContext, id: Uuid, reason: &str) -> Result<Account, BankError>`
- `async fn unfreeze_account(&self, ctx: &TenantContext, id: Uuid) -> Result<Account, BankError>`
- `async fn set_limits(&self, ctx: &TenantContext, id: Uuid, per_txn: Option<Cents>, daily: Option<Cents>) -> Result<Account, BankError>`
- `async fn close_account(&self, ctx: &TenantContext, id: Uuid) -> Result<Account, BankError>`
- `async fn set_customer_limit(&self, ctx: &TenantContext, customer_id: Uuid, daily: Option<Cents>) -> Result<Customer, BankError>`: Set or clear one customer's daily cap across all their accounts (per currency).
- `async fn set_kyc_status(&self, ctx: &TenantContext, customer_id: Uuid, status: &str) -> Result<Customer, BankError>`: `unverified`, `pending`, `verified` or `rejected`.
- `async fn operator_set_frozen(&self, account_id: Uuid, frozen: bool, reason: Option<&str>) -> Result<Account, BankError>`: Freeze or unfreeze ANY account as the operator.
- `async fn set_tenant_limits(&self, tenant_id: Uuid, limits: TenantLimits) -> Result<(), BankError>`
- `async fn check_tenant_payout_limits(&self, conn: &mut sqlx::PgConnection, ctx: &TenantContext, amount: Cents, now: i64) -> Result<(), BankError>`: The client-wide limits, for payouts.

**`src/tenant/fees.rs`**

- `fn compute_fee(rule: &FeeRule, amount: Cents) -> Cents`: The fee for `amount` under `rule`.
- `async fn fee_schedule(&self, tenant_id: Uuid) -> Result<FeeSchedule, BankError>`
- `async fn set_fee_schedule(&self, tenant_id: Uuid, schedule: FeeSchedule) -> Result<(), BankError>`: Replace a client's whole fee schedule.
- `async fn quote_fee(&self, ctx: &TenantContext, rail: &str, amount: Cents) -> Result<FeeQuote, BankError>`: What a payment would cost this client.
- `async fn billing(&self, ctx: &TenantContext, from: i64, to: i64) -> Result<Vec<BillingLine>, BankError>`: The client's own statement for a period (in the mode of the key used).
- `async fn operator_billing(&self, from: i64, to: i64) -> Result<Vec<TenantBilling>, BankError>`: All clients' LIVE fees for a period: what to invoice.
- `async fn fee_for_in(conn: &mut PgConnection, tenant_id: Uuid, rail: &str, amount: Cents) -> Result<(Cents, String), BankError>`: (fee, mode) for this client, rail and amount.
- `async fn charge_fee_in(conn: &mut PgConnection, ctx: &TenantContext, kind: &str, item_id: Uuid, rail: &str, account_id: Uuid, currency_code: &str, base: Cents, fee: Cents, fee_mode: &str) -> Result<(), BankError>`: Charge the fee for one payout or collection.
- `async fn reverse_fee_in(conn: &mut PgConnection, kind: &str, item_id: Uuid) -> Result<(), BankError>`: Give the fee back (the payout failed).

**`src/tenant/mod.rs`**

- `fn as_str(&self) -> &'static str`
- `fn parse(text: &str) -> Option<Mode>`
- `fn livemode(&self) -> bool`
- `fn new(pool: PgPool, bank: Bank, master_key: Vec<u8>, rails: Arc<Rails>, allow_http_webhooks: bool) -> Platform`
- `fn master_key(&self) -> Arc<Vec<u8>>`
- `async fn create_tenant(&self, name: &str, webhook_url: Option<&str>) -> Result<Tenant, BankError>`
- `async fn list_tenants(&self) -> Result<Vec<Tenant>, BankError>`
- `async fn set_tenant_status(&self, id: Uuid, status: &str) -> Result<(), BankError>`
- `async fn set_webhook_url(&self, id: Uuid, url: Option<&str>) -> Result<(), BankError>`
- `async fn webhook_secret(&self, tenant_id: Uuid) -> Result<String, BankError>`: The tenant's webhook signing secret.
- `async fn rotate_webhook_secret(&self, tenant_id: Uuid) -> Result<String, BankError>`: Replace the signing secret.
- `async fn create_api_key(&self, tenant_id: Uuid, name: &str, mode: Mode) -> Result<(ApiKeyInfo, String), BankError>`: Returns the key's details AND the key itself.
- `async fn list_api_keys(&self, tenant_id: Uuid) -> Result<Vec<ApiKeyInfo>, BankError>`
- `async fn revoke_api_key(&self, tenant_id: Uuid, key_id: Uuid) -> Result<(), BankError>`
- `async fn authenticate(&self, key: &str, now: i64) -> Result<TenantContext, BankError>`: Turn an API key into "who and which mode".
- `async fn create_customer(&self, ctx: &TenantContext, external_ref: &str, name: &str) -> Result<Customer, BankError>`: Create a customer, or return the one that already has this `external_ref` (so a client can safely retry).
- `async fn find_customer(&self, ctx: &TenantContext, external_ref: &str) -> Result<Option<Customer>, BankError>`
- `async fn list_customers(&self, ctx: &TenantContext, limit: i64, before: Option<i64>) -> Result<Vec<Customer>, BankError>`: The client's customers, newest first.
- `async fn list_accounts(&self, ctx: &TenantContext, limit: i64, before: Option<i64>) -> Result<Vec<Account>, BankError>`: All of the client's accounts, newest first.
- `async fn get_customer(&self, ctx: &TenantContext, id: Uuid) -> Result<Customer, BankError>`
- `async fn create_account(&self, ctx: &TenantContext, customer_id: Uuid, currency: &str, label: Option<&str>) -> Result<Account, BankError>`
- `async fn list_customer_accounts(&self, ctx: &TenantContext, customer_id: Uuid) -> Result<Vec<Account>, BankError>`
- `async fn account_in_scope(&self, ctx: &TenantContext, id: Uuid) -> Result<Account, BankError>`: An account, but only one that belongs to THIS tenant in THIS mode.
- `async fn history(&self, ctx: &TenantContext, account_id: Uuid, limit: i64, before: Option<i64>) -> Result<HistoryPage, BankError>`
- `async fn transfer(&self, ctx: &TenantContext, from: Uuid, to: Uuid, amount: Cents, idempotency_key: Option<String>) -> Result<TransferReceipt, BankError>`: Move money between two accounts of the SAME tenant (and mode).
- `async fn sandbox_fund(&self, ctx: &TenantContext, account_id: Uuid, amount: Cents) -> Result<(), BankError>`: Test mode only: put pretend money into an account.
- `async fn events(&self, ctx: &TenantContext, limit: i64, before: Option<i64>) -> Result<Vec<EventRecord>, BankError>`: The tenant's events, newest first.
- `async fn handle_rail_callback(&self, rail_name: &str, headers: &HeaderMap, body: &[u8]) -> Result<(), BankError>`: A bank's callback.
- `async fn apply_rail_event(&self, event: RailEvent) -> Result<(), BankError>`: Apply a rail message to the payout or collection it is about.
- `fn check_idempotency_key(key: &str) -> Result<(), BankError>`: 1 to 128 characters.

**`src/tenant/overview.rs`**

- `async fn overview(&self) -> Result<Overview, BankError>`

**`src/tenant/payouts.rs`**

- `async fn create_payout(&self, ctx: &TenantContext, idempotency_key: &str, request: NewPayout) -> Result<Payout, BankError>`
- `async fn get_payout(&self, ctx: &TenantContext, id: Uuid) -> Result<Payout, BankError>`
- `async fn list_payouts(&self, ctx: &TenantContext, limit: i64) -> Result<Vec<Payout>, BankError>`
- `async fn sandbox_settle_payout(&self, ctx: &TenantContext, id: Uuid, success: bool) -> Result<Payout, BankError>`: Test mode only: finish a payout that is `processing` (what a bank callback does in real life).
- `async fn review_payouts(&self) -> Result<Vec<ReviewItem>, BankError>`: Payouts whose outcome is unclear: the money is held until someone decides.
- `async fn resolve_payout_review(&self, id: Uuid, action: &str) -> Result<(), BankError>`: `confirm_settled`: check with the bank that it was sent, then say so.
- `async fn mark_payout_settled(&self, id: Uuid, reference: Option<&str>) -> Result<(), BankError>`
- `async fn mark_payout_failed(&self, id: Uuid, reason: &str) -> Result<(), BankError>`

**`src/tenant/routing.rs`**

- `async fn route(&self, mode: Mode, kind: RailKind, amount: Cents) -> Result<Vec<Arc<dyn Rail>>, BankError>`: The banks to try for this payment, best first.
- `async fn payout_via(&self, banks: &[Arc<dyn Rail>], request: &PayoutRequest) -> (Result<RailAck, RailError>, Option<&'static str>)`: Send a payout, failing over ONLY after `NotSent`.
- `async fn collection_via(&self, banks: &[Arc<dyn Rail>], request: &CollectionRequest) -> (Result<RailAck, RailError>, Option<&'static str>)`: The same, for a collect request.
- `async fn rail_status(&self) -> Result<Vec<RailStatus>, BankError>`
- `async fn set_route_rule(&self, kind: RailKind, adapter: &str, rule: RouteRule) -> Result<(), BankError>`: Create or change how one bank is used for one rail.

**`src/webhooks.rs`**

- `fn webhook_secret(master_key: &[u8], tenant_id: Uuid, version: i32) -> String`: The signing secret for one tenant.
- `fn signature_header(secret: &str, timestamp: i64, body: &[u8]) -> String`: The value of the `X-Bank-Signature` header.
- `fn verify_signature_header(secret: &str, header: &str, body: &[u8], now: i64) -> bool`: What a client does on receipt: check the signature and that the message is fresh.
- `fn is_public_ip(ip: IpAddr) -> bool`: True for addresses on the public internet.
- `fn validate_url(url: &str, allow_http: bool) -> Result<(), BankError>`: Is this an address we are willing to send webhooks to?
- `async fn emit(conn: &mut PgConnection, tenant_id: Uuid, livemode: bool, event_type: &str, object: serde_json::Value) -> Result<Uuid, BankError>`: Queue an event for a tenant.
- `fn backoff_secs(attempts: i32) -> i64`: How long to wait before the next try, after `attempts` failures so far.
- `fn new(pool: PgPool, master_key: Arc<Vec<u8>>, allow_http: bool) -> Result<Webhooks, BankError>`: `allow_http` is for development only: it permits http and private addresses.
- `async fn dispatch_due(&self, now: i64) -> Result<usize, BankError>`: Deliver every event that is due.


## Everything that can go wrong in this layer
| Failure | What the person reads | HTTP | Raised how often, in which files |
|---|---|---:|---|
| `ItemNotFound` | item not found | 404 | 27: `collections.rs`, `controls.rs`, `fees.rs`, `mod.rs`, `payouts.rs`, `routing.rs`, `tests.rs` |
| `InvalidRequest` | invalid request body | 400 | 15: `controls.rs`, `fees.rs`, `mod.rs`, `routing.rs`, `tests.rs` |
| `LimitExceeded` | this would exceed a limit on the account or the client | 422 | 11: `controls.rs`, `tests.rs` |
| `AccountNotFound` | account not found | 404 | 10: `mod.rs`, `payouts.rs`, `tests.rs` |
| `InvalidRail` | this rail is not valid for this amount or currency | 400 | 6: `collections.rs`, `tests.rs` |
| `InvalidAction` | this action is not allowed for this item | 400 | 6: `controls.rs`, `mod.rs`, `payouts.rs`, `tests.rs` |
| `InvalidWebhookUrl` | webhook URL must be a public https address | 400 | 6: `tests.rs`, `webhooks.rs` |
| `IdempotencyConflict` | this idempotency key was already used for a different request | 409 | 5: `collections.rs`, `payouts.rs`, `tests.rs` |
| `SandboxOnly` | this action exists only in test mode | 403 | 5: `collections.rs`, `mod.rs`, `payouts.rs`, `tests.rs` |
| `AccountClosed` | this account is closed | 409 | 5: `tests.rs` |
| `InvalidDestination` | invalid destination for this rail | 400 | 4: `collections.rs`, `tests.rs` |
| `InvalidAmount` | amount must be greater than zero | 400 | 4: `controls.rs`, `tests.rs` |
| `Unauthenticated` | login required | 401 | 4: `mod.rs`, `tests.rs` |
| `Internal` | internal error | 500 | 4: `mod.rs`, `payouts.rs`, `webhooks.rs` |
| `AccountFrozen` | this account is frozen: money can come in but not go out | 403 | 4: `tests.rs` |
| `IdempotencyKeyRequired` | an Idempotency-Key header (1 to 128 characters) is required | 400 | 3: `mod.rs`, `tests.rs` |
| `RailNotConfigured` | no live connection to this rail is configured | 503 | 3: `routing.rs`, `tests.rs` |
| `TenantSuspended` | this client account is suspended | 403 | 2: `mod.rs`, `tests.rs` |
| `BadSignature` | invalid signature | 401 | 2: `mod.rs`, `tests.rs` |
| `AlreadyResolved` | this item was already resolved | 409 | 2: `payouts.rs`, `tests.rs` |
| `RailUnavailable` | every bank connection for this rail is down right now; nothing was sent | 503 | 2: `routing.rs`, `tests.rs` |
| `InsufficientFunds` | insufficient funds | 422 | 2: `tests.rs` |
| `AccountNotEmpty` | an account can only be closed with a zero balance and no payments in flight | 409 | 2: `tests.rs` |
| `InvalidCredentials` | wrong email or password | 401 | 1: `tests.rs` |
| `FrozenByOperator` | the operator froze this account; only the operator can unfreeze it | 403 | 1: `tests.rs` |
| `KycRequired` | identity verification is required to send this amount | 403 | 1: `tests.rs` |

## Database tables
| Table | Queries | Files |
|---|---:|---|
| `payouts` | 22 | `controls.rs`, `overview.rs`, `payouts.rs`, `tests.rs` |
| `tenants` | 18 | `controls.rs`, `fees.rs`, `mod.rs`, `overview.rs`, `webhooks.rs` |
| `collections` | 15 | `collections.rs`, `overview.rs` |
| `webhook_events` | 13 | `mod.rs`, `overview.rs`, `tests.rs`, `webhooks.rs` |
| `users` | 11 | `controls.rs`, `fees.rs`, `mod.rs`, `tests.rs` |
| `accounts` | 6 | `fees.rs`, `mod.rs`, `overview.rs`, `tests.rs` |
| `api_keys` | 6 | `mod.rs`, `tests.rs` |
| `tenant_fees` | 4 | `fees.rs` |
| `fee_ledger` | 4 | `fees.rs` |
| `rail_routes` | 2 | `routing.rs` |

What each table holds: [the database guide](../06-database-guide.md).

## Tests: the promises this layer keeps
These are the most readable list of promises in the whole backend. Each runs against a real PostgreSQL database.
**`src/tenant/fees.rs`** (3)

- Fees are fixed plus a percentage rounded half up
- Minimum and maximum apply after the sum
- Huge amounts do not overflow

**`src/tenant/tests.rs`** (55)

- Api keys work until revoked and are stored only as hashes
- A suspended client is locked out until reactivated
- One client can never touch anothers accounts
- Test mode and live mode are separate worlds and test money is sandbox only
- Customers are created once per reference and can never log in
- Transfers between a clients own accounts work and are announced
- A payout the bank settles at once
- A payout the bank refuses gives the money back
- A pending payout finishes later and finishing twice changes nothing
- A processing payout that then fails is reversed exactly once
- A payout with no answer keeps the money held for review
- An operator can settle or fail a payout that is in review
- Bank account payouts use imps neft and rtgs
- Bad payouts are refused before any money moves
- Retrying a payout never sends money twice
- Simultaneous retries of one payout send it once
- Live mode with no bank connected refuses and moves nothing
- A collection the payer approves credits the account
- A pending collection credits once when approved and never when declined
- Unanswered requests expire and a late payment still credits
- Collections need a rupee account and a valid payer
- Live mode works through a registered bank adapter and its callbacks
- Events are listed for catching up and skipped when there is no webhook url
- Webhooks are delivered signed and verifiable
- A failing receiver is retried with growing delays then given up on
- Rotating the secret invalidates the old one
- Webhook urls are checked when they are set
- A frozen account takes money in but sends nothing out
- What the operator froze the client cannot unfreeze
- Per payment and daily limits hold and reversals free the allowance
- Simultaneous payouts cannot slip past a daily limit
- A customer cap covers all their accounts in the same currency only
- A customer cap can be cleared and must be positive
- One client cannot set another clients customer cap
- Simultaneous payouts from different accounts cannot slip past a customer cap
- Customers without kyc get the clients low cap and verification lifts it
- Rejecting kyc freezes every account of the customer
- Client wide payout limits apply across all its accounts
- A per client rate cap reaches the request context
- Closing needs a zero balance and nothing in flight and a closed account takes no money
- A client can list its customers and accounts and only its own
- Deduct mode takes the fee with the payout and gives it back if the payout fails
- The account must cover the payout and its fee
- Invoice mode moves no money but totals fees for billing
- Deduct mode on collections never charges more than arrived
- Fee schedules are validated and replace the old one
- When the first bank was never reached the next one is used
- An unclear answer never triggers a second bank because it could pay twice
- A refusal stops the search because another bank would refuse too
- When no bank could be reached the payout fails and the money returns
- The cheapest bank is chosen and the operator can tune the routes
- A bank that keeps failing is skipped for a while
- Collections fail over the same way
- The simulator can play a bank that is down
- The operator overview counts what is going on

**`src/webhooks.rs`** (5)

- Secrets are stable distinct and rotatable
- Signatures check body secret and age
- Only public addresses count as public
- Webhook urls must be public https
- Retries back off up to six hours


## How to change it
- **A new payout rail:** add the rail to `RailKind` and its limits (layer 7), a fee key in `RAIL_KEYS`, and tests for each of the five rail answers above.
- **A new webhook event:** call `webhooks::emit(&mut tx, tenant_id, live, "type.name", json!(object))` **inside the same transaction** as the change. Never after the commit.
- **A new per-client setting:** a column on `tenants` in a **new migration**, a field in `TenantSettings`, the operator endpoint in `api_v1.rs`, and the control in `ui/operator.js`.

## Common mistakes
- Emitting a webhook after the commit: a crash in between loses the event.
- Filtering by `tenant_id` but forgetting `mode`: test data would leak into live.
- Retrying a payout that is in `review` ("it probably failed"). It might have been sent. Only an operator decides.

**Previous:** [Layer 5](b5-money-in.md) | **Next:** [Layer 7: Rails](b7-rails.md)
