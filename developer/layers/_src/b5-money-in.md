# Layer 5: Money in, from UPI and cards (`payments.rs`, `upi.rs`, `cards.rs` + `cards/`, `receivables.rs`, `review.rs`)

*Backend, layer 5 of 8. Generated numbers were measured on {{DATE}}.*

## In one sentence
This layer brings money **into** a customer's account from **UPI** and **cards**, and handles everything that goes wrong afterwards: late payments, refunds, chargebacks, debts, and things only a person can decide.

## An everyday picture
The mailroom for incoming money. A payment slip arrives from a bank or a card company. The mailroom checks the **seal** (the signature), checks it matches an order (the amount, the reference), credits the account **once**, and files it. Anything odd (wrong amount, unknown order, arrived late) is never thrown away: it goes into a "needs a person" tray.

## Ramu, Somu and Hari
Ramu adds Rs 500 by UPI. The other bank sends a sealed message; the mailroom checks the seal and the amount, credits Ramu once, and files it. A message that arrives late, or matches nothing, goes into Hari's "needs a person" tray instead of being thrown away.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 3.*

## Where it sits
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

## The numbers
{{STATS}}

## The files
{{FILES}}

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
{{TYPES}}

## Public functions
{{FUNCTIONS}}

## Everything that can go wrong in this layer
{{ERRORS}}

## Database tables
{{TABLES}}

## Tests: the promises this layer keeps
{{TESTS}}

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
