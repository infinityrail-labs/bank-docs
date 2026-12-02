# Layer 2: The HTTP reception desk (`routes/`, `api_v1.rs`, `ui.rs`)

*Backend, layer 2 of 8. Generated numbers were measured on 2026-12-02.*

## In one sentence
This layer **speaks HTTP**: it reads a request, finds out **who is calling**, hands the job to exactly **one rule** in a lower layer, and writes the reply.

## An everyday picture
The reception desk of a bank. The receptionist does **not** move money. They check your ID, take your form, give it to the right clerk, and hand you back the clerk's answer. If the clerk says no, the receptionist reads the reason out in plain words.

## Ramu, Somu and Hari
When Ramu taps Send, the first person he meets is the receptionist. She checks who he is, passes his slip to the right clerk, and reads the clerk's answer back in plain words. When Somu's shop computer calls the bank it meets the same reception desk, showing a key instead of a pass.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 1 and 2.*

## Where it sits
![Where it sits](../../diagrams/layer-b2-http-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Net["Browser / app / SDK / bank"] --> MW["middleware: CORS, metrics, rate limit, headers"]
  MW --> Who{"Who is calling?"}
  Who -->|"customer token"| AU["AuthUser"]
  Who -->|"operator token"| AD["admin()"]
  Who -->|"client API key"| TA["TenantAuth"]
  Who -->|"signature from a bank"| SG["signature check"]
  AU --> H["handler: one rule, one answer"]
  AD --> H
  TA --> H
  SG --> H
  H --> Rules["Layers 3 to 8"]
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 12 |
| Lines in total | 2,241 |
| Lines of real code | 1,803 |
| Lines of comments (explanations) | 193 |
| Functions | 130 |
| Functions that wait (`async`) | 109 |
| Decisions: `if` | 24 |
| Decisions: `match` blocks, with their branches | 6, 17 branches |
| Loops (`for` + `while` + `loop`) | 0 |
| Hidden loops (`.map`, `.filter`, ...) | 8 |
| Types you can create | 44 |
| Database questions (`sqlx::query`) | 0 |
| Automated tests | 8 |
| Deepest `{ }` nesting in any file | 4 |
| Longest functions | `routes` (45 lines); `cors` (35 lines); `confirm_payment` (31 lines) |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `src/api_v1.rs` | 772 | 56 | 0 | 0 | 0 | The client-facing API (`/v1`) and the operator endpoints that create clients. |
| `src/routes/accounts.rs` | 174 | 11 | 0 | 0 | 0 | Customer accounts and money: open, list, withdraw, transfer, statements, exchange rates. |
| `src/routes/admin.rs` | 258 | 16 | 5 | 0 | 0 | Operator-only endpoints: refunds, review queue, receivables, disputes, settlements, audit log. |
| `src/routes/auth.rs` | 184 | 15 | 1 | 0 | 0 | Customer sign-in: register, log in (with an optional second step), two-factor, MPIN, sign out. |
| `src/routes/caller.rs` | 207 | 6 | 2 | 0 | 6 | Who is calling: customer login, operator token, and shortcuts for optional services. |
| `src/routes/cards.rs` | 54 | 4 | 0 | 0 | 0 | Card payments: create an order, read it, and the provider's signed webhook. |
| `src/routes/chain.rs` | 71 | 5 | 0 | 0 | 0 | The tamper-evident hash chain: read it, verify it, publish anchors. |
| `src/routes/health.rs` | 62 | 3 | 5 | 0 | 0 | Liveness, readiness and the Prometheus metrics page. |
| `src/routes/middleware.rs` | 162 | 6 | 10 | 0 | 1 | Layers around every request: security headers, request metrics, browser access (CORS), rate limits. |
| `src/routes/mod.rs` | 121 | 1 | 0 | 0 | 0 | The HTTP endpoints. Each handler: read the request, call the bank, return JSON. |
| `src/routes/upi.rs` | 99 | 5 | 1 | 0 | 0 | Adding money by UPI: payment sessions, the QR code, and the bank's signed confirmation. |
| `src/ui.rs` | 77 | 2 | 0 | 0 | 1 | The two web dashboards, served by the backend itself. |

## The five steps every handler takes
Open any handler and you will see the same shape. This is the real `transfer` handler in `routes/accounts.rs`:

```rust
async fn transfer(
    State(state): State<AppState>,        // the shared tools (the bank, auth, ...)
    user: AuthUser,                       // 2. WHO IS CALLING: this word alone makes sign-in required
    Json(body): Json<TransferBody>,       // 1. THE REQUEST: the JSON body, checked against a struct
) -> Result<Json<TransferReceipt>, BankError> {
    state.auth.require_mpin(user.id, body.mpin.as_deref(), now_secs()).await?;   // a rule from layer 4
    let receipt = state.bank.transfer(user.id, body.from, body.to, body.amount_minor, body.idempotency_key).await?;  // 3. ONE rule from layer 3
    Ok(Json(receipt))                     // 4. THE ANSWER as JSON
}                                         // 5. A failure is a `BankError`; `?` passes it up and errors.rs turns it into a status
```

1. **Read the request.** The type of each argument *is* the check: if `body` is not valid JSON of the right shape, the framework answers `400` before your code runs.
2. **Find out who is calling.** Not a function you call: a **type** you ask for. `AuthUser` means "a signed-in customer", `TenantAuth` means "a client company's API key". If the proof is missing or wrong, the handler never runs.
3. **Call one rule.** Handlers hold **no banking logic**. They call a function in layer 3, 4, 5 or 6.
4. **Wrap the answer** as JSON.
5. **Let failures flow.** Any `Err(BankError::...)` is turned into an HTTP status and one plain sentence in `errors.rs`.

## Who is calling? Four kinds of proof
| Kind | How a handler asks for it | Proof the caller sends | If it is wrong |
|---|---|---|---|
| Signed-in customer | `user: AuthUser` | `Authorization: Bearer <session token>` | `401` "login required" |
| Client company | `TenantAuth(ctx): TenantAuth` | `Authorization: Bearer bk_test_...` (or `bk_live_...`) | `401`; also counts against that key's own rate allowance (default 1,200 per minute) |
| Operator (staff) | `admin(&state, &headers, Need::Read\|Support\|Finance\|Admin).await?` | `Authorization: Bearer <ADMIN_TOKEN>` (the owner, always `admin`) or an operator's own `op_...` token | `401` (unknown or switched-off key), `403` (role too weak), or `503` if no admin token is configured at all |
| A bank or card provider | the handler checks a signature header over the **raw** body | an HMAC signature | `401` "invalid signature" |

Two details worth knowing:
- The operator token is compared with `constant_time_eq`, so nobody can guess it by timing how fast the comparison fails.
- `admin()` returns *who is acting* (a short, safe label of the token), which the handler gives to `audited(...)` **before** it does anything (see [layer 4](b4-security.md)).

## The wrappers around every request (`routes/middleware.rs`)
In the order a request meets them (the first listed is outermost):

| Order | Wrapper | What it does |
|---|---|---|
| 1 | **CORS** (`cors`) | A browser app may call the API from another web address **only** if that exact address is in `CORS_ALLOWED_ORIGINS`. Answers the browser's "may I?" question (a *preflight*). Anything unlisted gets no permission. |
| 2 | **Observe** (`observe`) | Starts a stopwatch, gives the request a random id (returned as `x-request-id`), counts it for metrics, and writes one log line: method, route, status, milliseconds. |
| 3 | **Rate limit** (`rate_limit`) | Counts requests per caller per minute. Over the limit: `429` plus a `Retry-After` header. |
| 4 | **Safety headers** (`security_headers`) | Adds `Cache-Control: no-store` and `X-Content-Type-Options: nosniff` to every reply, so money data is never cached. |
| 5 | **Body limit** | Anything over 1 MB is refused (settlement imports are the largest legitimate body). |

**Rate-limit buckets** (from `ratelimit.rs`, per caller address per minute):
| Path | Bucket | Allowed |
|---|---|---:|
| `/health`, `/ready` | none | unlimited |
| `/auth/login`, `/auth/register`, `/auth/password-reset/request`, `/auth/password-reset/confirm` | auth | 10 |
| `/card/webhook`, `/upi/confirmations`, `/rails/*` | webhook | 600 |
| `/v1/*` | tenant_ip (plus each key has its own allowance) | 6,000 |
| everything else | api | 120 |

*Honest note:* the newer two-factor and MPIN endpoints fall in the general `api` bucket (120 per minute), not the stricter 10 per minute of sign-in. Their own limits (five wrong codes kill a ticket, five wrong MPINs lock it) are enforced in layer 4.

**Which address is "the caller"?** The direct connection's address, unless `TRUST_PROXY=true`, in which case the **last** entry of `X-Forwarded-For` (the one our own proxy wrote; the proxy overwrites anything the client sent).

## The endpoints
Every endpoint, who may call it, and where its code is: [the API cheat sheet](../09-api-cheatsheet.md) (100 endpoints). Each file in `routes/` exposes `pub(super) fn routes() -> Router<AppState>` listing only its own endpoints; `routes/mod.rs` `router()` merges them.

## The types to know
**`src/api_v1.rs`**

- `struct TenantAuth`: A client's API key, checked.

**`src/routes/caller.rs`**

- `struct AuthUser`: A logged-in customer.

**`src/routes/chain.rs`**

- `struct LimitQuery`: `?limit=`: shared with the audit log in `admin.rs`.

**`src/routes/mod.rs`**

- `struct AppState`: Everything the handlers need.

**`src/routes/upi.rs`**

- `struct NewSessionBody`: An account and an amount: shared with card orders in `cards.rs`.


## Public functions
**`src/api_v1.rs`**

- `fn routes() -> Router<AppState>`

**`src/routes/accounts.rs`**

- `fn routes() -> Router<AppState>`: The endpoints of this area.

**`src/routes/admin.rs`**

- `fn routes() -> Router<AppState>`: The endpoints of this area.

**`src/routes/auth.rs`**

- `fn routes() -> Router<AppState>`: The endpoints of this area.

**`src/routes/caller.rs`**

- `fn bearer(headers: &HeaderMap) -> &str`: Pull the bearer token out of the Authorization header.
- `async fn admin(state: &AppState, headers: &HeaderMap, need: Need) -> Result<String, BankError>`: Only operators get through, and only if their role allows `need`.
- `async fn audited(state: &AppState, actor: &str, action: &str, target: &str, detail: serde_json::Value) -> Result<(), BankError>`: Write the audit entry BEFORE the action, so nothing an admin does can go unrecorded.
- `fn payments(state: &AppState) -> Result<&Payments, BankError>`
- `fn cards(state: &AppState) -> Result<&Cards, BankError>`

**`src/routes/cards.rs`**

- `fn routes() -> Router<AppState>`: The endpoints of this area.

**`src/routes/chain.rs`**

- `fn routes() -> Router<AppState>`: The endpoints of this area.

**`src/routes/health.rs`**

- `fn routes() -> Router<AppState>`: The endpoints of this area.

**`src/routes/middleware.rs`**

- `async fn security_headers(mut response: Response) -> Response`: Money data must never be cached or guessed as another content type.
- `async fn observe(State(state): State<AppState>, request: Request, next: Next) -> Response`: Gives every request an id, times it, counts it, and writes one log line.
- `fn origin_allowed(allowed: &[String], origin: &str) -> bool`: Is this browser origin on the allow-list?
- `async fn cors(State(state): State<AppState>, request: Request, next: Next) -> Response`: Lets approved browser apps call the API from their own address (CORS).
- `async fn rate_limit(State(state): State<AppState>, ConnectInfo(peer): ConnectInfo<SocketAddr>, request: Request, next: Next) -> Response`: Per-client request limits (see ratelimit.rs).

**`src/routes/mod.rs`**

- `fn router(state: AppState) -> Router`: Every endpoint, grouped by area (each area is its own file next to this one).

**`src/routes/upi.rs`**

- `fn routes() -> Router<AppState>`: The endpoints of this area.

**`src/ui.rs`**

- `fn routes() -> Router<AppState>`


## How failures become replies
A rule returns `Err(BankError::X)`. Layer 2 does **not** write error text. `errors.rs` (layer 3) maps each failure to one HTTP status and one sentence, so the app can show the sentence as it is. Failures raised from this layer's code, with what the person reads and the status:

| Failure | What the person reads | HTTP | Raised how often, in which files |
|---|---|---:|---|
| `InvalidRequest` | invalid request body | 400 | 3: `admin.rs`, `upi.rs` |
| `PlatformDisabled` | the client platform is not enabled on this server | 503 | 2: `admin.rs`, `api_v1.rs` |
| `RateLimited` | too many requests, slow down | 429 | 2: `api_v1.rs`, `middleware.rs` |
| `InvalidAction` | this action is not allowed for this item | 400 | 2: `api_v1.rs` |
| `Unauthorized` | missing or wrong admin token | 401 | 2: `admin.rs`, `caller.rs` |
| `ItemNotFound` | item not found | 404 | 1: `api_v1.rs` |
| `AdminDisabled` | admin endpoints are not enabled on this server | 503 | 1: `caller.rs` |
| `InsufficientRole` | your operator role is not allowed to do this | 403 | 1: `caller.rs` |
| `UpiNotConfigured` | UPI is not configured on this server | 503 | 1: `caller.rs` |
| `CardsNotConfigured` | card payments are not configured on this server | 503 | 1: `caller.rs` |
| `Internal` | internal error | 500 | 1: `health.rs` |
| `ConfirmationsDisabled` | payment confirmations are not enabled on this server | 503 | 1: `upi.rs` |
| `BadSignature` | invalid signature | 401 | 1: `upi.rs` |
| `SessionNotFound` | payment session not found | 404 | 1: `upi.rs` |
| `AmountMismatch` | amount does not match the payment session | 409 | 1: `upi.rs` |
| `DuplicateUtr` | this bank reference was already used | 409 | 1: `upi.rs` |
| `SessionNotPending` | payment session is not pending | 409 | 1: `upi.rs` |

## Database tables
Handlers never touch the database themselves except for a few lookups; the rules do. What this layer's code queries directly:

*This layer does not read or change database tables.*

## Tests
**`src/routes/caller.rs`** (6)

- The owner token can do everything and is named admin
- Each role opens only its own doors
- The audit name says who acted
- Unknown tokens and switched off operators are refused
- Operator tokens are stored only as hashes and never listed
- Without an owner token the admin area is off even for operators

**`src/routes/middleware.rs`** (1)

- Only exact listed origins are allowed

**`src/ui.rs`** (1)

- The pages use no inline styles scripts or html injection


The handlers are mostly exercised through the rules' tests and the SDK's live tests; the unit tests here cover the cross-origin rule (only exact listed origins are allowed) and the console pages' safety (no inline scripts).

## How to change it
- **Add an endpoint:** [recipe 1 in "How to change things"](../08-how-to-change-things.md): rule in layer 3, handler here, route in this file's `routes()`, test, and a line in `tools/api_list.py`.
- **Require sign-in:** add `user: AuthUser` to the handler's arguments. That is all.
- **Make it staff-only:** start with `let actor = admin(&state, &headers)?; audited(...).await?;`.
- **Add a wrapper for every request:** add a function in `routes/middleware.rs` and a `.layer(...)` in `routes/mod.rs`. Order matters: the last `.layer` added is the outermost.

## Common mistakes
- Putting banking logic in a handler. It belongs in layer 3 so it can be tested without HTTP.
- Returning a new kind of failure without adding it to `BankError` (the status and the sentence live there).
- Forgetting that a *signed* callback needs the **raw** body (parse it only after checking the signature).

**Previous:** [Layer 1](b1-startup.md) | **Next:** [Layer 3: Banking rules](b3-rules.md)
