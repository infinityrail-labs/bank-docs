# Layer 3: Banking rules, the cashier (`bank.rs`, `controls.rs`, `currency.rs`, `models.rs`, `errors.rs`)

*Backend, layer 3 of 8. Generated numbers were measured on 2026-12-02.*

## In one sentence
The cashier layer is where **money actually changes**: every deposit, withdrawal and transfer is done here, in locked, **all-or-nothing** steps, with **no HTTP** anywhere in sight.

## An everyday picture
A cashier behind glass. Before touching your money they (1) check the request makes sense, (2) check whether they already handled this exact slip, (3) lock the two accounts so nobody else can touch them, (4) check the rules (is it frozen? over the limit? enough money?), (5) convert currency if needed, (6) move the money, write it in the ledger, and stamp a receipt. If anything is wrong at any point, they tear up the whole slip: **nothing** has changed.

## Ramu, Somu and Hari
Hari is the cashier. When Ramu sends Rs 1,500 to Somu, Hari locks both accounts, checks the rules, moves the money, writes it in the ledger and keeps a receipt, all on one page. If anything is wrong, he tears up the whole page. If Ramu taps Send twice, Hari recognises the same slip and gives back the old receipt.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 2.*

## Where it sits
![Where it sits](../../diagrams/layer-b3-rules-01.png)

<details><summary>Diagram source (Mermaid)</summary>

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

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 5 |
| Lines in total | 1,578 |
| Lines of real code | 1,304 |
| Lines of comments (explanations) | 157 |
| Functions | 46 |
| Functions that wait (`async`) | 28 |
| Decisions: `if` | 39 |
| Decisions: `match` blocks, with their branches | 7, 113 branches |
| Loops (`for` + `while` + `loop`) | 6 |
| Hidden loops (`.map`, `.filter`, ...) | 13 |
| Types you can create | 7 |
| Database questions (`sqlx::query`) | 36 |
| Automated tests | 25 |
| Deepest `{ }` nesting in any file | 5 |
| Longest functions | `transfer` (112 lines); `fmt` (68 lines); `check_outflow_in` (50 lines) |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `src/bank.rs` | 988 | 32 | 27 | 6 | 21 | The rules of the bank, stored in PostgreSQL. No HTTP in here. |
| `src/controls.rs` | 105 | 3 | 6 | 0 | 0 | Who may send money out, and how much. Enforced inside the same database transaction that |
| `src/currency.rs` | 130 | 5 | 5 | 0 | 4 | World currencies and exchange-rate math. No floating point anywhere. |
| `src/errors.rs` | 220 | 4 | 1 | 0 | 0 | Every failure the bank can report, and the HTTP status it maps to. |
| `src/models.rs` | 135 | 2 | 0 | 0 | 0 | The data the bank stores. No logic here. |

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
**`src/bank.rs`**

- `struct Bank`
- `struct HistoryPage`: One page of an account statement.

**`src/errors.rs`**

- `enum BankError`

**`src/models.rs`**

- `struct Account`
- `enum TransactionKind`
- `struct Transaction`: One line of the statement.
- `struct TransferReceipt`: What a transfer returns (and what we remember for repeated requests).


## Public functions
**`src/bank.rs`**

- `async fn new(pool: PgPool) -> Result<Bank, BankError>`: Connects the bank to the database and makes sure the chain has its first block.
- `fn open(pool: PgPool) -> Bank`: Wrap a pool WITHOUT touching the database (used by the read-only `verify` command).
- `fn pool(&self) -> &PgPool`
- `async fn ping(&self) -> Result<(), BankError>`
- `async fn open_account(&self, user_id: Uuid, owner: &str, currency_code: &str) -> Result<Account, BankError>`
- `async fn get_account_for(&self, user_id: Uuid, id: Uuid) -> Result<Account, BankError>`: An account, but only if it belongs to `user_id`.
- `async fn list_accounts(&self, user_id: Uuid) -> Result<Vec<Account>, BankError>`
- `async fn set_account_frozen(&self, id: Uuid, frozen: bool, reason: Option<&str>, by: &str) -> Result<Account, BankError>`: Freeze (money may come in, nothing may go out) or unfreeze.
- `async fn set_account_limits(&self, id: Uuid, per_txn: Option<Cents>, daily: Option<Cents>) -> Result<Account, BankError>`: Set (or clear, with None) the single-payment and 24-hour limits on outgoing money.
- `async fn close_account(&self, id: Uuid) -> Result<Account, BankError>`: Close an account for good.
- `async fn deposit(&self, id: Uuid, amount: Cents) -> Result<Transaction, BankError>`: Add money to an account.
- `async fn withdraw(&self, user_id: Uuid, id: Uuid, amount: Cents) -> Result<Transaction, BankError>`: Take money out of the customer's own account.
- `async fn transfer(&self, user_id: Uuid, from: Uuid, to: Uuid, amount: Cents, idempotency_key: Option<String>) -> Result<TransferReceipt, BankError>`: Move money from one of the customer's accounts to any account.
- `async fn history_page(&self, user_id: Uuid, id: Uuid, limit: i64, before: Option<i64>) -> Result<HistoryPage, BankError>`: The statement for one of the customer's accounts, newest first, one page at a time.
- `async fn set_rate(&self, code: &str, per_usd: &str) -> Result<(), BankError>`: Set how many units of `code` equal 1 USD, e.g.
- `async fn rates(&self) -> Result<BTreeMap<String, String>, BankError>`: All known rates, per 1 USD, as readable decimals.
- `async fn blocks_page(&self, after: i64, limit: i64) -> Result<Vec<Block>, BankError>`: Blocks after index `after` (use -1 for the start), oldest first, at most `limit`.
- `async fn verify_chain(&self) -> Result<ChainStatus, BankError>`: Re-check the whole chain, page by page, and every recorded anchor.
- `async fn record_anchor(&self) -> Result<Anchor, BankError>`: Record the current head hash.
- `async fn anchors(&self, limit: i64) -> Result<Vec<Anchor>, BankError>`: The most recent anchors, newest first.
- `async fn deposit_in(conn: &mut PgConnection, id: Uuid, amount: Cents) -> Result<Transaction, BankError>`: Deposit inside a transaction the caller controls (used by confirmed payments).
- `async fn credit_in(conn: &mut PgConnection, id: Uuid, amount: Cents, kind: TransactionKind) -> Result<Transaction, BankError>`: Add money to an account, recording it as `kind`, inside the caller's transaction.
- `async fn debit_in(conn: &mut PgConnection, id: Uuid, amount: Cents, kind: TransactionKind) -> Result<Transaction, BankError>`: Take money from an account (refund, chargeback hold), recorded as `kind`, inside the caller's transaction.
- `async fn lock_accounts(conn: &mut PgConnection, ids: &[Uuid]) -> Result<Vec<Account>, BankError>`: Lock these accounts and read them.
- `fn account_from_row(r: &PgRow) -> Result<Account, sqlx::Error>`
- `fn now_secs() -> u64`: Current time, seconds since 1970-01-01 UTC.

**`src/controls.rs`**

- `async fn outflow_last_day(conn: &mut PgConnection, account_id: uuid::Uuid, now: i64) -> Result<Cents, BankError>`: Total sent out of this account in the last 24 hours.
- `async fn outflow_last_day_for_customer(conn: &mut PgConnection, user_id: uuid::Uuid, currency: &str, now: i64) -> Result<Cents, BankError>`: Total sent out of ALL of this customer's accounts of one currency in the last 24 hours.
- `async fn check_outflow_in(conn: &mut PgConnection, account: &Account, amount: Cents, now: i64) -> Result<(), BankError>`: Can `amount` leave this account now?

**`src/currency.rs`**

- `fn validate(code: &str) -> Result<(String, u32), BankError>`: Clean up user input ("inr " -> "INR") and check we support it.
- `fn parse_rate(text: &str) -> Result<u64, BankError>`: "83.12" -> 83_120_000.
- `fn format_rate(micro: u64) -> String`: 83_120_000 -> "83.120000".
- `fn convert(amount: Cents, from_digits: u32, to_digits: u32, from_rate: u64, to_rate: u64) -> Result<Cents, BankError>`: Convert an amount between two currencies using their per-USD rates.

**`src/errors.rs`**

- `fn is_unique_violation(e: &sqlx::Error) -> bool`: True when a database error is "this unique value already exists".

**`src/models.rs`**

- `fn parse(text: &str) -> Option<TransactionKind>`
- `fn as_str(&self) -> &'static str`


## Everything that can go wrong in this layer
| Failure | What the person reads | HTTP | Raised how often, in which files |
|---|---|---:|---|
| `AccountNotFound` | account not found | 404 | 9: `bank.rs` |
| `InvalidRate` | rate must be a positive number with at most 6 decimals | 400 | 7: `bank.rs`, `currency.rs` |
| `AccountClosed` | this account is closed | 409 | 4: `bank.rs`, `controls.rs` |
| `InvalidAmount` | amount must be greater than zero | 400 | 3: `bank.rs` |
| `InsufficientFunds` | insufficient funds | 422 | 3: `bank.rs` |
| `Overflow` | amount too large | 400 | 3: `bank.rs`, `currency.rs` |
| `LimitExceeded` | this would exceed a limit on the account or the client | 422 | 3: `controls.rs` |
| `EmptyOwner` | owner name must not be empty | 400 | 1: `bank.rs` |
| `FrozenByOperator` | the operator froze this account; only the operator can unfreeze it | 403 | 1: `bank.rs` |
| `AccountNotEmpty` | an account can only be closed with a zero balance and no payments in flight | 409 | 1: `bank.rs` |
| `SameAccount` | cannot transfer to the same account | 400 | 1: `bank.rs` |
| `InvalidRequest` | invalid request body | 400 | 1: `bank.rs` |
| `IdempotencyConflict` | this idempotency key was already used for a different request | 409 | 1: `bank.rs` |
| `RateUnavailable` | no exchange rate set for this currency | 422 | 1: `bank.rs` |
| `AccountFrozen` | this account is frozen: money can come in but not go out | 403 | 1: `controls.rs` |
| `KycRequired` | identity verification is required to send this amount | 403 | 1: `controls.rs` |
| `UnsupportedCurrency` | unsupported currency code | 400 | 1: `currency.rs` |


## Database tables
| Table | Queries | Files |
|---|---:|---|
| `accounts` | 13 | `bank.rs`, `controls.rs` |
| `blocks` | 7 | `bank.rs`, `controls.rs` |
| `chain_head` | 4 | `bank.rs` |
| `exchange_rates` | 3 | `bank.rs` |
| `chain_anchors` | 3 | `bank.rs` |
| `transfers` | 2 | `bank.rs` |
| `users` | 2 | `controls.rs` |
| `payouts` | 1 | `bank.rs` |
| `tenants` | 1 | `controls.rs` |

What each table holds: [the database guide](../06-database-guide.md).

## Tests: the promises this layer keeps
These read like a list of promises. Each runs against a real PostgreSQL database.
**`src/bank.rs`** (21)

- Deposit and withdraw change balance
- Cannot overdraw
- Rejects zero and negative amounts
- Transfer moves money
- Failed transfer changes nothing
- Same idempotency key moves money only once
- Idempotency key reused for a different request is refused
- History lists transactions newest first
- Customers cannot touch each others accounts
- Accounts have their own currency
- Cross currency transfer converts usd to inr
- Cross currency without rate fails and changes nothing
- Dust amount that converts to zero is rejected
- Usd rate cannot be changed
- Chain is valid and grows with every transaction
- Database refuses to edit history
- Tampering by someone with full database access is still detected
- Many simultaneous withdrawals never overspend
- History is paged and the pages join up
- Anchors catch a chain that was rewritten with matching hashes
- The chain is read in pages

**`src/currency.rs`** (4)

- Validates and normalizes codes
- Parses rates
- Converts usd to inr
- Converts between different digit counts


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
