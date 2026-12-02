# Layer 3: Banking rules, the cashier (`bank.rs`, `controls.rs`, `currency.rs`, `models.rs`, `errors.rs`)

*Backend, layer 3 of 8. Generated numbers were measured on {{DATE}}.*

## In one sentence
The cashier layer is where **money actually changes**: every deposit, withdrawal and transfer is done here, in locked, **all-or-nothing** steps, with **no HTTP** anywhere in sight.

## An everyday picture
A cashier behind glass. Before touching your money they (1) check the request makes sense, (2) check whether they already handled this exact slip, (3) lock the two accounts so nobody else can touch them, (4) check the rules (is it frozen? over the limit? enough money?), (5) convert currency if needed, (6) move the money, write it in the ledger, and stamp a receipt. If anything is wrong at any point, they tear up the whole slip: **nothing** has changed.

## Ramu, Somu and Hari
Hari is the cashier. When Ramu sends Rs 1,500 to Somu, Hari locks both accounts, checks the rules, moves the money, writes it in the ledger and keeps a receipt, all on one page. If anything is wrong, he tears up the whole page. If Ramu taps Send twice, Hari recognises the same slip and gives back the old receipt.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 2.*

## Where it sits
```mermaid
flowchart TB
  H["Layer 2 handler: transfer()"] --> T["bank.rs: transfer()"]
  T --> L["lock_accounts: lock both rows, in id order"]
  T --> C["controls.rs: frozen? limit? KYC? "]
  T --> X["currency.rs: convert if currencies differ"]
  T --> A["append(): write the transaction and the ledger block"]
  A --> CH["chain.rs: hash of the block"]
  T --> DB[("PostgreSQL: one transaction")]
```

## The numbers
{{STATS}}

## The files
{{FILES}}

## The six ideas this layer is built on
1. **Money is a whole number.** `Cents` is just `i64`: the smallest unit (paise, cents). `25000` paise is INR 250.00. No decimals anywhere, so no rounding errors.
2. **All or nothing.** A money function opens one database transaction (`pool.begin()`), does everything inside it, and only `commit()` makes it real. Leave early with an error and the changes vanish.
3. **Lock before you look.** `lock_accounts` reads the rows with `FOR UPDATE`, which makes every other transaction wait for these accounts, and always in **id order**, so two transfers can never end up waiting on each other forever (a *deadlock*).
4. **Check inside the same transaction.** Freeze, limits and the balance are checked **after** the lock, in the same transaction, so nothing can change between the check and the change.
5. **Retrying is safe.** A transfer carries an `idempotency_key`. The first run saves the receipt under that key; a second run with the same key returns the saved receipt and changes nothing.
6. **Every change is recorded in the ledger.** Moving money always goes through `append`, which also writes a block in the tamper-evident chain (layer 8).

## A transfer, line by line
`Bank::transfer` in `bank.rs` (about 110 lines; the numbered plain-words list above it matches the numbers below):

| Step | What the code does | Failure if it goes wrong |
|---|---|---|
| 1 | `check_amount(amount)`; `from == to`? | `InvalidAmount`, `SameAccount` |
| 2 | Take an advisory lock on `user|key` so a retry waits for the original; look in `transfers` for this key. Same key **and** same request: return the saved receipt. Same key but a different request: refuse. | `IdempotencyConflict` |
| 3 | `lock_accounts(&mut tx, &[from, to])` | `AccountNotFound` |
| 4 | The sender must be **yours** (`a.user_id == user_id`); `controls::check_outflow_in`; the receiver must not be closed; enough balance | `AccountNotFound`, `AccountFrozen`, `LimitExceeded`, `KycRequired`, `AccountClosed`, `InsufficientFunds` |
| 5 | Same currency: the receiver gets the same amount. Different: `rate_for` both, then `currency::convert` | `RateUnavailable`, `InvalidAmount`, `Overflow` |
| 6 | Set both balances, `append` two ledger entries (`TransferOut`, `TransferIn`), save the receipt under the key (when a key was given), `commit` | `Overflow` |

Someone else's account looks exactly like a missing one (`AccountNotFound`), so nobody can learn which ids exist.

## `controls.rs`: who may send money out
`check_outflow_in` runs these checks, in this order, inside the caller's transaction:
1. Status: `active` may send; `frozen` gives `AccountFrozen`; anything else `AccountClosed`.
2. Per-payment limit: `amount > per_txn_limit` gives `LimitExceeded`.
3. Per-day limit: money already sent in the last 24 hours (`outflow_last_day` adds up withdrawals, transfers out and payouts in the ledger table `blocks`, and subtracts payouts that were reversed) plus this amount over `daily_limit` gives `LimitExceeded`.
4. KYC cap: if the customer belongs to a client company whose cap for **unverified** customers is set, and the customer is not verified, then sent-today plus this amount over the cap gives `KycRequired`.

## `currency.rs`: conversion with whole numbers
Rates are stored as **millionths of a currency unit per 1 USD** (INR 83.12 is `83_120_000`). `convert` multiplies first, divides last, in 128-bit integers so it cannot overflow, and rounds half up:
```rust
let numerator = amount as i128 * to_rate as i128 * 10i128.pow(to_digits);
let denominator = from_rate as i128 * 10i128.pow(from_digits);
let rounded = (numerator + denominator / 2) / denominator;
```
*Worked example:* USD 10.00 is `1000` cents (rate `1_000_000`, 2 digits) into INR (rate `83_120_000`, 2 digits): `1000 * 83_120_000 * 100 / (1_000_000 * 100) = 83_120` paise, which is INR 831.20. Currencies with no minor unit (JPY, 0 digits) and three (KWD) work the same way through the `digits` arguments.

## `models.rs` and `errors.rs`
- `models.rs` holds records only (`Account`, `Transaction`, `TransferReceipt`, the list of `TransactionKind`s such as `Deposit`, `Withdrawal`, `TransferIn`, `Refund`, `Chargeback`...). No logic. `user_id` is marked `#[serde(skip)]`: it is **never** sent in an API reply.
- `errors.rs` is the single list of **every** way the bank can fail (`BankError`), each with the sentence a person reads and an HTTP status. A new failure is added here and nowhere else.

## The types to know
{{TYPES}}

## Public functions
{{FUNCTIONS}}

## Everything that can go wrong in this layer
{{ERRORS}}


## Database tables
{{TABLES}}

## Tests: the promises this layer keeps
These read like a list of promises. Each runs against a real PostgreSQL database.
{{TESTS}}

## How to change it
- **A new kind of money movement** (say, a fee): add a `TransactionKind` in `models.rs`; write a function shaped like `credit_in` / `debit_in` (lock, check, set balance, `append`); wrap it in a transaction in the caller; add a test; add the kind to the SDK/consoles if people should see it.
- **A per-customer cap** (`users.daily_limit_minor`, set with `PUT /v1/customers/{id}/limits`): after the account's own limits, `check_outflow_in` locks the customer's row (always accounts first, then the customer, so there is one lock order and no deadlock) and adds up everything the customer sent out of ALL their accounts of the SAME currency in 24 hours (`outflow_last_day_for_customer`). Over the cap gives `LimitExceeded`. Transfers between the customer's own accounts count too, so shuffling money cannot sneak under the cap. A race test sends six payouts from three accounts at once and only two fit.
- **A new limit:** add the check to `controls::check_outflow_in`, add its failure to `BankError`, test the failure **and** the boundary (exactly at the limit is allowed).
- **A new currency:** `currency.rs` knows the world's currencies and digits; add a rate with `PUT /rates/:code` (operator).

## Common mistakes
- Doing a check **before** taking the lock. Another request could change the balance in between.
- Locking accounts in the order they were given instead of id order. That brings deadlocks back.
- Using a decimal type for money. Never: use `Cents`.
- Writing to `accounts.balance_minor` directly instead of going through `append`. The ledger would no longer match the balances (the database refuses a negative balance, but not a missing ledger entry).

**Previous:** [Layer 2](b2-http.md) | **Next:** [Layer 4: Security and records](b4-security.md)
