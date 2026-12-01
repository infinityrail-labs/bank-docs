# Layer 6: The platform for companies (`tenant/`, `webhooks.rs`)

*Backend, layer 6 of 8. Generated numbers were measured on {{DATE}}.*

## In one sentence
This layer lets **other companies** ("tenants" or "clients") use the bank through an API: their own keys, customers and accounts, **payouts** (money out), **collections** (money in), fees, limits, and **webhooks** that tell them what happened.

## An everyday picture
A bank that rents out banking to businesses. Each business gets its own **sealed office**: it can see and spend only its own customers' money. It gets keys to the office (API keys, one set for a play-money **test** wing, one for the real **live** wing). When it asks the bank to pay someone, the bank first **sets the money aside**, then asks the road to the other bank, and phones the business back with the result.

## Ramu, Somu and Hari
Somu's shop is a tenant. He has his own sealed office with a play-money wing (test) and a real-money wing (live). When his computer asks the bank to pay a customer, Hari sets the money aside first, asks the other bank, and phones Somu back with a sealed message that is never lost.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 5, 7 and 8.*

## Where it sits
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

## The numbers
{{STATS}}

## The files
{{FILES}}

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
{{TYPES}}

## Public functions
{{FUNCTIONS}}

## Everything that can go wrong in this layer
{{ERRORS}}

## Database tables
{{TABLES}}

## Tests: the promises this layer keeps
These are the most readable list of promises in the whole backend. Each runs against a real PostgreSQL database.
{{TESTS}}

## How to change it
- **A new payout rail:** add the rail to `RailKind` and its limits (layer 7), a fee key in `RAIL_KEYS`, and tests for each of the five rail answers above.
- **A new webhook event:** call `webhooks::emit(&mut tx, tenant_id, live, "type.name", json!(object))` **inside the same transaction** as the change. Never after the commit.
- **A new per-client setting:** a column on `tenants` in a **new migration**, a field in `TenantSettings`, the operator endpoint in `api_v1.rs`, and the control in `ui/operator.js`.

## Common mistakes
- Emitting a webhook after the commit: a crash in between loses the event.
- Filtering by `tenant_id` but forgetting `mode`: test data would leak into live.
- Retrying a payout that is in `review` ("it probably failed"). It might have been sent. Only an operator decides.

**Previous:** [Layer 5](b5-money-in.md) | **Next:** [Layer 7: Rails](b7-rails.md)
