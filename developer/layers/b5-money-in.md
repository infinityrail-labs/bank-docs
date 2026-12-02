# Layer 5: Money in, from UPI and cards (`payments.rs`, `upi.rs`, `cards.rs` + `cards/`, `receivables.rs`, `review.rs`)

*Backend, layer 5 of 8. Generated numbers were measured on 2026-12-02.*

## In one sentence
This layer brings money **into** a customer's account from **UPI** and **cards**, and handles everything that goes wrong afterwards: late payments, refunds, chargebacks, debts, and things only a person can decide.

## An everyday picture
The mailroom for incoming money. A payment slip arrives from a bank or a card company. The mailroom checks the **seal** (the signature), checks it matches an order (the amount, the reference), credits the account **once**, and files it. Anything odd (wrong amount, unknown order, arrived late) is never thrown away: it goes into a "needs a person" tray.

## Ramu, Somu and Hari
Ramu adds Rs 500 by UPI. The other bank sends a sealed message; the mailroom checks the seal and the amount, credits Ramu once, and files it. A message that arrives late, or matches nothing, goes into Hari's "needs a person" tray instead of being thrown away.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 3.*

## Where it sits
![Where it sits](../../diagrams/layer-b5-money-in-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  U["Customer: 'add Rs 500'"] --> S["upi.rs + payments.rs: make a payment session, link and QR"]
  S --> Pay["Customer pays in any UPI app"]
  Pay --> Bank["The bank sends a SIGNED confirmation"]
  Bank --> C["payments.rs confirm(): checks, then credits (layer 3)"]
  C -->|"cannot match"| Un["unmatched_confirmations: a person decides"]
  Card["Card provider webhook (signed)"] --> Cw["cards.rs handle_webhook()"]
  Cw --> Cr["credit once"]
  Cw -->|"mismatch"| Rv["review.rs: a person decides"]
  Cr --> Later["refunds.rs, disputes.rs, settlement.rs, receivables.rs"]
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 11 |
| Lines in total | 3,038 |
| Lines of real code | 2,535 |
| Lines of comments (explanations) | 256 |
| Functions | 50 |
| Functions that wait (`async`) | 36 |
| Decisions: `if` | 57 |
| Decisions: `match` blocks, with their branches | 28, 89 branches |
| Loops (`for` + `while` + `loop`) | 11 |
| Hidden loops (`.map`, `.filter`, ...) | 11 |
| Types you can create | 24 |
| Database questions (`sqlx::query`) | 58 |
| Automated tests | 66 |
| Deepest `{ }` nesting in any file | 6 |
| Longest functions | `discrepancies` (114 lines); `apply_dispute_event` (96 lines); `refund` (80 lines) |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `src/cards/disputes.rs` | 346 | 5 | 6 | 0 | 10 | Disputes (chargebacks): the cardholder's bank asks for the money back. |
| `src/cards/refunds.rs` | 472 | 7 | 10 | 0 | 11 | Refunds: sending money back to the customer's card. |
| `src/cards/report.rs` | 162 | 2 | 0 | 4 | 2 | Numbers for the finance team: what was captured, what the provider charged, |
| `src/cards/resolve.rs` | 242 | 4 | 6 | 0 | 5 | How an administrator settles a review item. Every action here is meant to be |
| `src/cards/settlement.rs` | 282 | 2 | 9 | 5 | 3 | Settlement reconciliation: does the provider's own report agree with our records? |
| `src/cards/test_support.rs` | 138 | 0 | 0 | 0 | 0 | Helpers shared by the card tests (not part of the real server). |
| `src/cards.rs` | 553 | 7 | 8 | 0 | 15 | Credit and debit card payments, the safe way. |
| `src/payments.rs` | 465 | 9 | 12 | 1 | 12 | UPI payment sessions, stored in PostgreSQL. |
| `src/receivables.rs` | 205 | 6 | 4 | 0 | 2 | Receivables: money a customer owes the bank. |
| `src/review.rs` | 31 | 0 | 0 | 0 | 0 | Things a person must look at, in one shape, whatever part of the bank they came from. |
| `src/upi.rs` | 142 | 8 | 2 | 1 | 6 | UPI helpers: payment links, QR codes and signed-message checks. |

## UPI: adding money (`upi.rs`, `payments.rs`)
**The flow**
1. The customer asks for a **session**: "collect 500.00 INR into my account" (`POST /upi/sessions`). Only INR accounts can use UPI.
2. The server answers with a `upi://pay?...` link and a **QR code** (drawn as SVG by `upi.rs`). Any UPI app opens the link or scans the QR.
3. The customer pays. The bank (or a licensed provider) calls `POST /upi/confirmations` with a **signed** message that includes the bank's reference number (the **UTR**, 12 digits).
4. Only a valid signed confirmation credits the account.

**The safety rules in `confirm`**, all inside **one** database transaction:
| Rule | What the code does | Outcome if broken |
|---|---|---|
| A UTR is 12 digits | checked first | `InvalidUtr` |
| The session is locked | `SELECT ... FOR UPDATE`, so two confirmations cannot run at once | - |
| The same confirmation twice | if already `paid` with the same UTR: answer the same and change nothing | harmless |
| The session must still be pending | else | `SessionNotPending` |
| The amount must match **exactly** | else | `AmountMismatch` |
| Each UTR is used once | looked up first, and the database also enforces it with a UNIQUE index (a race loses cleanly) | `DuplicateUtr` |
| Credit and mark paid **together** | `deposit_in` then `UPDATE payment_sessions SET status = 'paid'`, then commit | all or nothing |

**A payment that arrives late is still credited.** The session lasts 5 minutes, but if the bank's confirmation arrives after that, the customer really paid, so it is credited and flagged `paid_late`.

**Nothing is lost in limbo.** A *validly signed* confirmation that cannot be matched (wrong amount, unknown session, reference already used) is saved in `unmatched_confirmations`. An operator later **credits** it to an account or **dismisses** it, with a reason (Layer 2 `routes/admin.rs`, the Review tab).

**`upi.rs` helpers:** `validate_vpa` (a UPI address `name@handle` with safe characters only), building the link, the QR code, formatting rupees, and `constant_time_eq` for comparing signatures (so timing reveals nothing).

## Cards: adding money (`cards.rs`)
**Rule one: card numbers never reach this server.** The customer types the card on the payment provider's own checkout (so the bank stays out of PCI-DSS scope, and Indian rules forbid merchants storing card numbers). We never see card numbers, expiry dates or CVVs.

**The flow**
1. `create_order`: we ask the provider for an order of this amount; the app opens the provider's checkout with that order id.
2. The customer pays.
3. The provider calls our webhook with a **signed** message (HMAC-SHA256 over the raw body). **Only that message credits the account.** The app's own "payment done" callback is never trusted.

**Safety rules in `handle_webhook`**: valid signature; amount and currency must match the order exactly (else it is **flagged for review**, not credited); one order credits at most once; one provider payment id is accepted at most once; the same webhook delivered again (providers retry) is harmless.

## Cards: after the payment (`cards/`)
| File | Job | The idea to remember |
|---|---|---|
| `refunds.rs` | Money going **back** to the customer's card | **Debit first, ask second.** The customer's account is debited in one transaction (so they cannot spend it meanwhile), then the provider is asked. Provider says no: put the money back. Provider unreachable: **keep it held and send to review**, because putting it back could pay the customer twice. |
| `disputes.rs` | **Chargebacks**: the cardholder's bank takes the money back | The disputed amount is held; if the bank wins, it stays; if we win it is released. |
| `report.rs` | Numbers for finance and the list of items a person must look at | What was captured, what the provider charged, totals per currency. |
| `resolve.rs` | How an operator settles a review item | Every action is audited (layer 4). |
| `settlement.rs` | **Reconciliation** | Compare the provider's own settlement report with our records and list the discrepancies. |

## Debts (`receivables.rs`) and the review list (`review.rs`)
- A **receivable** is money a customer owes the bank: it appears when the bank already paid out money it can no longer take from the balance (a **lost chargeback**, or a refund made in the provider's dashboard on money the customer already spent). We immediately collect what the balance has; the rest stays `open`. An operator can **collect now**, **write it off** (with a reason), or the optional automatic recovery collects it (off by default: taking money from customers automatically is a policy decision for the bank and its lawyers).
- **`ReviewItem`** is one shape for "a person must look at this", whatever part of the bank it came from: `payment`, `refund`, `dispute` or `upi_confirmation`, with a plain-words reason. The operator console's **Review** tab shows exactly these.

## The types to know
**`src/cards/refunds.rs`**

- `struct Refund`

**`src/cards/report.rs`**

- `struct CurrencyReport`: Totals for one currency, in minor units.
- `struct CardReport`

**`src/cards/settlement.rs`**

- `struct SettlementLine`: One line of the provider's settlement report.
- `struct ImportResult`
- `struct Discrepancy`

**`src/cards.rs`**

- `struct CardConfig`: Settings for the card provider (Razorpay-compatible).
- `struct CardOrder`
- `enum WebhookOutcome`
- `struct Cards`

**`src/payments.rs`**

- `enum SessionStatus`
- `struct PaymentSession`
- `struct Payments`

**`src/receivables.rs`**

- `struct Receivable`

**`src/review.rs`**

- `struct ReviewItem`: One payment, refund, dispute or bank confirmation that a person must resolve.
- `struct Resolution`: What an administrator decides about a review item.


## Public functions
**`src/cards/disputes.rs`**

- `async fn apply_dispute_event(&self, event: &str, d: &DisputeEntity) -> Result<WebhookOutcome, BankError>`: A `payment.dispute.*` event from the provider's webhook.
- `async fn contest_dispute(&self, provider_dispute_id: &str, summary: &str, submit: bool) -> Result<(), BankError>`: Send our evidence to the provider to contest an open dispute.
- `async fn hold(conn: &mut sqlx::PgConnection, account_id: Uuid, amount: Cents) -> Result<bool, BankError>`: Try to take the disputed amount from the account.
- `async fn set_status(conn: &mut sqlx::PgConnection, id: Uuid, status: &str) -> Result<(), BankError>`

**`src/cards/refunds.rs`**

- `async fn refund(&self, card_payment_id: Uuid, amount: Option<Cents>) -> Result<Refund, BankError>`: Admin action: refund a captured payment, fully (amount = None) or partly.
- `async fn apply_refund_event(&self, event: &str, e: &RefundEntity) -> Result<WebhookOutcome, BankError>`: A refund event from the provider's webhook.
- `async fn set_refund_status(conn: &mut PgConnection, id: Uuid, status: &str, provider_refund_id: Option<&str>) -> Result<(), BankError>`
- `async fn reverse_refund_in(conn: &mut PgConnection, refund_id: Uuid) -> Result<bool, BankError>`: Put a failed refund's money back on the account.

**`src/cards/report.rs`**

- `async fn report(&self) -> Result<CardReport, BankError>`
- `async fn review_items(&self) -> Result<Vec<ReviewItem>, BankError>`: Everything stuck in `review`, oldest first.

**`src/cards/resolve.rs`**

- `async fn resolve_review(&self, kind: &str, id: Uuid, action: &str) -> Result<(), BankError>`: `kind` is "payment", "refund" or "dispute".

**`src/cards/settlement.rs`**

- `async fn import_settlement(&self, lines: &[SettlementLine]) -> Result<ImportResult, BankError>`
- `async fn discrepancies(&self, unsettled_after_secs: i64) -> Result<Vec<Discrepancy>, BankError>`: Everything that does not agree.

**`src/cards.rs`**

- `fn new(pool: PgPool, bank: Bank, config: CardConfig) -> Result<Cards, BankError>`
- `async fn create_order(&self, user_id: Uuid, account_id: Uuid, amount: Cents) -> Result<CardOrder, BankError>`: Start a card payment into one of the customer's own accounts.
- `async fn get_order(&self, user_id: Uuid, id: Uuid) -> Result<CardOrder, BankError>`: One of the customer's own card orders.
- `async fn handle_webhook(&self, body: &[u8], signature: &str) -> Result<WebhookOutcome, BankError>`: The provider's webhook.

**`src/payments.rs`**

- `fn new(pool: PgPool, bank: Bank, vpa: &str, merchant_name: &str) -> Result<Self, BankError>`
- `async fn create(&self, user_id: Uuid, account_id: Uuid, amount: Cents, now: u64) -> Result<PaymentSession, BankError>`: Start a payment into one of the customer's own INR accounts.
- `async fn get(&self, id: Uuid, now: u64) -> Result<PaymentSession, BankError>`
- `async fn confirm(&self, id: Uuid, utr: &str, amount: Cents, now: u64) -> Result<PaymentSession, BankError>`: Called when a TRUSTED, signature-checked confirmation arrives.
- `async fn record_unmatched(&self, session_id: Uuid, utr: &str, amount: Cents, reason: &str) -> Result<(), BankError>`: Save a signed confirmation we could not match to a session, so the money is never lost.
- `async fn unmatched_items(&self) -> Result<Vec<ReviewItem>, BankError>`: Confirmations waiting for a person.
- `async fn resolve_unmatched(&self, id: Uuid, action: &str, account_id: Option<Uuid>) -> Result<(), BankError>`: `credit` needs the INR account that should receive the money; `dismiss` just closes it.

**`src/receivables.rs`**

- `async fn create_and_sweep(conn: &mut PgConnection, account_id: Uuid, amount: Cents, source: &str, reason: &str) -> Result<Uuid, BankError>`: Record that the customer owes `amount`, then collect whatever their balance allows right now.
- `async fn collect_in(conn: &mut PgConnection, id: Uuid) -> Result<Cents, BankError>`: Collect as much of one receivable as the account's balance allows.
- `async fn receivables(&self, only_open: bool) -> Result<Vec<Receivable>, BankError>`
- `async fn collect_receivable(&self, id: Uuid) -> Result<Receivable, BankError>`: Collect what the customer's balance allows, now.
- `async fn write_off_receivable(&self, id: Uuid, note: &str) -> Result<Receivable, BankError>`: Give up on the rest of a receivable (the bank takes the loss).

**`src/upi.rs`**

- `fn validate_vpa(vpa: &str) -> Result<(), BankError>`: A UPI address looks like `name@handle`.
- `fn format_amount(paise: Cents) -> String`: 49950 paise -> "499.50".
- `fn build_uri(vpa: &str, name: &str, amount_paise: Cents, note: &str, reference: &str) -> String`: Build the `upi://pay` link.
- `fn qr_svg(data: &str) -> Result<String, BankError>`: Render any text (such as a UPI link) as an SVG QR code.
- `fn sign(secret: &[u8], body: &[u8]) -> String`: Hex HMAC-SHA256 of `body`.
- `fn verify_signature(secret: &[u8], body: &[u8], signature_hex: &str) -> bool`: Check a signature in constant time (no timing leak about how much matched).
- `fn constant_time_eq(a: &[u8], b: &[u8]) -> bool`: Compare two secrets without leaking how many leading bytes matched.


## Everything that can go wrong in this layer
| Failure | What the person reads | HTTP | Raised how often, in which files |
|---|---|---:|---|
| `InvalidRequest` | invalid request body | 400 | 11: `cards.rs`, `disputes.rs`, `receivables.rs`, `refunds.rs`, `settlement.rs` |
| `InvalidAction` | this action is not allowed for this item | 400 | 8: `payments.rs`, `resolve.rs` |
| `ItemNotFound` | item not found | 404 | 7: `disputes.rs`, `payments.rs`, `receivables.rs`, `resolve.rs` |
| `AlreadyResolved` | this item was already resolved | 409 | 7: `disputes.rs`, `payments.rs`, `receivables.rs`, `resolve.rs` |
| `ProviderError` | the card payment provider is unavailable or refused the request | 502 | 7: `cards.rs`, `disputes.rs`, `refunds.rs` |
| `OrderNotFound` | card payment order not found | 404 | 5: `cards.rs`, `disputes.rs`, `refunds.rs` |
| `InsufficientFunds` | insufficient funds | 422 | 4: `disputes.rs`, `refunds.rs`, `resolve.rs` |
| `InvalidAmount` | amount must be greater than zero | 400 | 4: `cards.rs`, `payments.rs`, `refunds.rs` |
| `DuplicateUtr` | this bank reference was already used | 409 | 4: `cards.rs`, `payments.rs`, `resolve.rs` |
| `UpiRequiresInr` | UPI payments need an INR account | 400 | 2: `payments.rs` |
| `SessionNotFound` | payment session not found | 404 | 2: `payments.rs` |
| `InvalidVpa` | invalid UPI address | 400 | 2: `upi.rs` |
| `NotRefundable` | this payment cannot be refunded | 409 | 1: `refunds.rs` |
| `Internal` | internal error | 500 | 1: `cards.rs` |
| `BadSignature` | invalid signature | 401 | 1: `cards.rs` |
| `InvalidUtr` | invalid bank reference number (UTR must be 12 digits) | 400 | 1: `payments.rs` |
| `SessionNotPending` | payment session is not pending | 409 | 1: `payments.rs` |
| `AmountMismatch` | amount does not match the payment session | 409 | 1: `payments.rs` |
| `AccountNotFound` | account not found | 404 | 1: `payments.rs` |
| `QrFailed` | could not create the QR code | 400 | 1: `upi.rs` |

## Database tables
| Table | Queries | Files |
|---|---:|---|
| `card_payments` | 24 | `cards.rs`, `disputes.rs`, `refunds.rs`, `report.rs`, `resolve.rs`, `settlement.rs` |
| `refunds` | 12 | `refunds.rs`, `report.rs`, `resolve.rs`, `settlement.rs` |
| `disputes` | 8 | `disputes.rs`, `report.rs`, `resolve.rs` |
| `receivables` | 8 | `receivables.rs` |
| `payment_sessions` | 5 | `payments.rs` |
| `unmatched_confirmations` | 5 | `payments.rs` |
| `settlement_lines` | 4 | `settlement.rs` |
| `accounts` | 2 | `payments.rs`, `receivables.rs` |

What each table holds: [the database guide](../06-database-guide.md).

## Tests: the promises this layer keeps
**`src/cards/disputes.rs`** (10)

- Opening a dispute holds the money
- Winning gives the money back exactly once
- Losing keeps the money taken
- Dispute when the money is already spent goes to review then becomes a receivable
- A lost dispute with no earlier hold and no money still creates a receivable
- Evidence can be sent for an open dispute only
- Winning a review dispute gives back nothing extra
- Events arriving out of order are handled
- Closed events and unknown payments
- Simultaneous deliveries hold only once

**`src/cards/refunds.rs`** (11)

- Full refund debits first then the provider confirms
- Partial refunds cannot add up to more than the payment
- Only a captured payment can be refunded
- Refund is refused when the customer already spent the money
- Provider saying no puts the money back
- Unclear provider answer keeps the money held for review
- Refund failed webhook puts the money back once
- Refund started in the provider dashboard is debited
- Dashboard refund on spent money collects what is left and records the debt
- Dashboard refund larger than the payment goes to review
- Simultaneous refund requests cannot refund more than was paid

**`src/cards/report.rs`** (2)

- Report adds up payments refunds and disputes
- Empty report is empty

**`src/cards/resolve.rs`** (5)

- Crediting a mismatched payment credits what the provider really took
- Rejecting a mismatched payment credits nothing
- A currency mismatch cannot be credited
- Unclear refund can be confirmed or marked failed
- A review dispute can be held later or dismissed

**`src/cards/settlement.rs`** (3)

- A matching report has no discrepancies
- Every kind of disagreement is reported
- Bad reports are refused whole

**`src/cards.rs`** (15)

- Order is created at the provider with the right amount
- Provider failure is reported and nothing is credited
- Bad amounts and foreign accounts are refused
- Customers cannot read each others orders
- Captured webhook credits the account
- Provider fees are recorded but the customer gets the full amount
- Retried webhook credits only once
- Simultaneous deliveries credit only once
- Forged webhook is rejected
- Wrong amount is flagged for review and not credited
- Wrong currency is flagged for review
- Unknown order is an error so the provider retries
- Failed payment event changes nothing and a retry can still succeed
- Garbage body with a valid signature is rejected
- One provider payment cannot credit two orders

**`src/payments.rs`** (12)

- Confirmed payment credits the account
- Wrong amount is rejected and credits nothing
- Same confirmation twice credits once
- One utr cannot pay two sessions
- Simultaneous confirmations with one utr credit once
- Paid session cannot be paid again with another utr
- A late payment is still credited and flagged
- Unmatched confirmations are kept and can be credited or dismissed
- Bad utr is rejected
- Only inr accounts can use upi
- Customers can only collect into their own accounts
- Rejects a bad merchant vpa

**`src/receivables.rs`** (2)

- Takes what the balance has and the rest later
- A resolved receivable cannot be collected or written off again

**`src/upi.rs`** (6)

- Accepts and rejects vpas
- Formats rupees
- Builds a clean link
- Makes an svg qr
- Compares secrets
- Signatures verify only for the right secret and body


## How to change it
- **Add a payment method:** follow the card pattern: an `orders` table row, a signed webhook handler that credits **once**, review for any mismatch, a test for "the same message twice".
- **Change what counts as "matching":** it lives in `confirm` (UPI) and `handle_webhook` (cards). Anything that does not match must go to the review list, never silently dropped and never credited.
- **Add a review action:** `cards/resolve.rs` (and `payments.rs` `resolve_unmatched` for UPI) plus the action name in `routes/admin.rs` and the console's list in `ui/operator.js`.

## Common mistakes
- Trusting the app's "payment succeeded". Only the signed message from the bank or provider counts.
- Crediting before checking the amount.
- Dropping an unmatched payment. Real money arrived; always keep it for a person.
- Putting money back after an unclear refund answer. It might have been sent.

**Previous:** [Layer 4](b4-security.md) | **Next:** [Layer 6: Platform for companies](b6-platform.md)
