# 1. The big picture

## The pieces
![The pieces](../diagrams/01-big-picture-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  subgraph People
    C[Customer]:::p
    Co[Company developer]:::p
    Op[Bank staff]:::p
  end
  C --> App[bank-app<br/>Flutter app]
  Co --> SDK[bank-sdks<br/>Python / JS / Dart]
  Op --> Con[Web consoles<br/>in bank-platform/ui]
  App -->|HTTPS + JSON| API
  SDK -->|HTTPS + JSON| API
  Con -->|HTTPS + JSON| API
  API[bank-platform<br/>Rust service] --> DB[(PostgreSQL)]
  API --> Rails[Rails<br/>UPI / IMPS / NEFT / RTGS]
  Rails --> Banks[Partner banks<br/>none connected yet]
  classDef p fill:#eef,stroke:#88a;
```

</details>
- **bank-platform** is the only place that decides anything about money.
- **bank-app**, the SDKs and the consoles only *ask* it and *show* its answers.
- The **database** keeps every record. Many safety rules live there too.
- **Rails** are the roads to real banks. Today only a **simulator** (a pretend bank) is connected.

## The layers inside the backend
A request enters at the top and goes down only as far as it needs to. The answer comes back up the same way.

![The layers inside the backend](../diagrams/01-big-picture-02.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  L1["1 Start-up (main.rs): reads settings, connects to the database, starts everything"]
  L2["2 HTTP reception desk (routes/, api_v1.rs): reads the request, checks who is calling, calls a rule, writes the reply"]
  L3["3 Banking rules (bank.rs, controls.rs, currency.rs): the cashier. Moves money in locked, all-or-nothing steps"]
  L4["4 Security and records (auth.rs, security.rs, ratelimit.rs, audit.rs)"]
  L5["5 Money in (payments.rs, upi.rs, cards.rs, receivables.rs, review.rs)"]
  L6["6 Platform for companies (tenant/, webhooks.rs): API keys, payouts, collections, fees, limits"]
  L7["7 Rails (rails/): the roads to banks, and a pretend bank for testing"]
  L8["8 Integrity and upkeep (chain.rs, worker.rs, metrics.rs): tamper-evident ledger, background jobs, monitoring"]
  DB[(PostgreSQL + migrations/)]
  L1 --> L2 --> L3 --> DB
  L2 --> L4
  L2 --> L5 --> L3
  L2 --> L6 --> L7
  L6 --> L3
  L3 --> L8
  L8 --> DB
```

</details>
How many files, lines, functions and decisions sit in each layer: [the code map, section 3](02-code-map.md).

## One request, step by step: "send 1,500 rupees"
1. **App** (`send_money_page.dart`): the person taps Send. The app creates a **unique key** for this attempt and sends `POST /transfers`.
2. **Layer 2** (`routes/middleware.rs`): adds safety headers, counts the request, applies the rate limit.
3. **Layer 2** (`routes/accounts.rs` `transfer`): *who is calling?* The session token is checked (layer 4). *Is an MPIN required?* If so it is checked (`security.rs`).
4. **Layer 3** (`bank.rs` `transfer`): the cashier starts one **database transaction**:
   1. check the amount makes sense and the two accounts differ,
   2. have we seen this key before? (then return the old receipt, change nothing),
   3. lock both accounts in a fixed order,
   4. check ownership, freezes, limits (`controls.rs`) and the balance,
   5. convert currency if the two accounts differ (`currency.rs`),
   6. change both balances and write the **ledger blocks** (`chain.rs`).
   If anything fails, the whole transaction is thrown away: **nothing changes**.
5. **Layer 2** turns the result (or the failure from `errors.rs`) into JSON and an HTTP status.
6. **App**: shows "Sent", or the bank's own explanation.

## The six rules the code never breaks
| # | Rule | Where you can see it |
|---|---|---|
| 1 | **Money is a whole number** of the smallest unit (paise, cents). Never a decimal, because computers make tiny rounding mistakes with decimals. | `currency.rs`, every `amount_minor` |
| 2 | **All or nothing.** A money change is one database transaction. | `bank.rs`, `tenant/payouts.rs` |
| 3 | **Retrying is safe.** The same key twice means the same result once. | `transfers` table, `Idempotency-Key` |
| 4 | **Check first, record first.** Staff actions are written to the audit log *before* they happen. | `audit.rs`, `routes/admin.rs` |
| 5 | **Test and live are separate worlds.** Test mode can never touch real money. | `tenant/mod.rs`, `rails/mod.rs` |
| 6 | **Nobody trusts the client.** The app, the SDKs and the consoles only ask; the server checks everything again. | all of `routes/` |

A seventh idea runs through the database: **history cannot be edited.** The ledger table refuses updates and deletes, and each block holds the fingerprint of the one before it (see `chain.rs`).

## How the three code bases are built
| | Language | Style |
|---|---|---|
| Backend | Rust | Strict types. The compiler forces every failure and every case to be handled. |
| Customer app | Dart / Flutter | One code base for Android, iOS, web, Windows, macOS, Linux. |
| Consoles | Plain JavaScript | No libraries. Text only, never HTML from the server. |

Numbers for all three: [the code map](02-code-map.md).
