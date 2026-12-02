# Database guide: the filing cabinets

*Generated on 2026-12-02 by `tools/db_doc.py` from `bank-platform/migrations/`. Run it again after a new migration.*

The bank keeps everything in **PostgreSQL**. Think of each **table** as a filing cabinet drawer, each **row** as one card in it,
and each **column** as one line written on every card. A **migration** is a numbered, one-way change to the drawers, applied in order.

Why this matters: many safety rules live **in the database itself**. For example it refuses a negative balance and refuses to edit
the ledger, so even a bug in the code cannot break those rules.

## All 28 tables at a glance

| Table | What it is for | Made in | Columns |
|---|---|---|---:|
| `users` | Customers and their login sessions | `0001_init.sql` | 4 |
| `auth_sessions` | Customers and their login sessions | `0001_init.sql` | 4 |
| `accounts` | Accounts | `0001_init.sql` | 7 |
| `chain_head` | Hash chain of every transaction | `0001_init.sql` | 3 |
| `blocks` | Hash chain of every transaction | `0001_init.sql` | 10 |
| `exchange_rates` | Exchange rates (units of currency per 1 USD, in millionths) | `0001_init.sql` | 2 |
| `transfers` | Transfers remembered by idempotency key | `0001_init.sql` | 7 |
| `payment_sessions` | UPI payment sessions | `0001_init.sql` | 9 |
| `card_payments` | Card payments (credit and debit). Card numbers are NEVER stored here: the customer enters them on the payment provider's own checkout. | `0002_card_payments.sql` | 10 |
| `refunds` | Refunds: money going back to the customer's card. | `0003_refunds_disputes_fees.sql` | 8 |
| `disputes` | Disputes (chargebacks): the cardholder's bank takes the money back. | `0003_refunds_disputes_fees.sql` | 7 |
| `receivables` | Receivables: money a customer owes the bank (lost dispute, refund on spent money) | `0004_operations.sql` | 10 |
| `unmatched_confirmations` | UPI: late payments are credited and flagged; unmatched money is never lost | `0004_operations.sql` | 9 |
| `settlement_lines` | Settlement reports imported from the provider | `0004_operations.sql` | 10 |
| `admin_audit` | Everything an administrator does, append-only | `0004_operations.sql` | 6 |
| `chain_anchors` | Chain anchors: head hashes recorded over time, to be published outside the bank | `0004_operations.sql` | 4 |
| `tenants` | The platform: client companies ("tenants") that integrate through an API | `0005_platform.sql` | 6 |
| `api_keys` | The platform: client companies ("tenants") that integrate through an API | `0005_platform.sql` | 9 |
| `payouts` | Payouts: money leaving through a rail (UPI, IMPS, NEFT, RTGS) | `0005_platform.sql` | 14 |
| `collections` | Collections: money coming in through a rail (UPI collect request) | `0005_platform.sql` | 15 |
| `webhook_events` | Webhook outbox: events to deliver to the client, written in the SAME transaction as the change | `0005_platform.sql` | 12 |
| `tenant_fees` | Per-client limits, rate cap and pricing | `0006_controls_fees_routing.sql` | 6 |
| `fee_ledger` | Per-client limits, rate cap and pricing | `0006_controls_fees_routing.sql` | 14 |
| `rail_routes` | Routing across several banks | `0006_controls_fees_routing.sql` | 8 |
| `recovery_codes` | One-time recovery codes for a lost phone: stored hashed, each works once. | `0007_two_factor_mpin.sql` | 3 |
| `mfa_challenges` | A password was right but a code is still needed: a 5-minute challenge with a try limit. | `0007_two_factor_mpin.sql` | 4 |
| `password_resets` | Forgot-password: one emailed 6-digit code per person, valid for 10 minutes, five tries. Only a hash of the code is stored. Asking again replaces the old code. | `0008_password_reset.sql` | 5 |
| `operators` | Named bank staff with limited roles. Each operator has their OWN token (shown once, stored only as a SHA-256 hash), so the audit log can say WHO did something, and one person can be switched off without changing everyone's token. The ADMIN_TOKEN from the environment still works and counts as the "admin" role (the owner / break-glass key). | `0010_operators.sql` | 6 |

## How the tables connect

Each line means **one row on the left is pointed at by many rows on the right**. For example one `users` row has many `accounts`. The label is the column that holds the pointer.

![How the tables connect](../diagrams/06-database-guide-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
erDiagram
    users ||--o{ auth_sessions : "user_id"
    users ||--o{ accounts : "user_id"
    accounts ||--o{ blocks : "account_id"
    users ||--o{ transfers : "user_id"
    accounts ||--o{ payment_sessions : "account_id"
    users ||--o{ card_payments : "user_id"
    accounts ||--o{ card_payments : "account_id"
    card_payments ||--o{ refunds : "card_payment_id"
    card_payments ||--o{ disputes : "card_payment_id"
    accounts ||--o{ receivables : "account_id"
    tenants ||--o{ api_keys : "tenant_id"
    tenants ||--o{ payouts : "tenant_id"
    accounts ||--o{ payouts : "account_id"
    tenants ||--o{ collections : "tenant_id"
    accounts ||--o{ collections : "account_id"
    tenants ||--o{ webhook_events : "tenant_id"
    tenants ||--o{ tenant_fees : "tenant_id"
    tenants ||--o{ fee_ledger : "tenant_id"
    accounts ||--o{ fee_ledger : "account_id"
    users ||--o{ recovery_codes : "user_id"
    users ||--o{ mfa_challenges : "user_id"
    users ||--o{ password_resets : "user_id"
    tenants ||--o{ users : "tenant_id"
```

</details>

### Customers, accounts and the ledger

![Customers, accounts and the ledger](../diagrams/06-database-guide-02.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
erDiagram
    users {
        uuid id PK
        text email
        text password_hash
        bigint created_at
    }
    auth_sessions {
        text token_hash PK
        uuid user_id FK
        bigint created_at
        bigint expires_at
    }
    accounts {
        uuid id PK
        uuid user_id FK
        text owner
        text currency
        integer minor_unit_digits
        bigint balance_minor
        bigint created_at
    }
    blocks {
        bigint idx PK
        text prev_hash
        text hash
        uuid tx_id
        uuid account_id FK
        text kind
        text currency
        bigint amount_minor
        bigint balance_after_minor
    }
    chain_head {
        boolean singleton PK
        bigint next_index
        text head_hash
    }
    transfers {
        uuid user_id FK
        text idempotency_key
        uuid from_account
        uuid to_account
        bigint amount_minor
        jsonb receipt
        bigint created_at
    }
    exchange_rates {
        text code PK
        bigint per_usd_micro
    }
    chain_anchors {
        bigserial id PK
        bigint head_index
        text head_hash
        bigint created_at
    }
    recovery_codes {
        uuid user_id FK
        text code_hash
        bigint used_at
    }
    mfa_challenges {
        text token_hash PK
        uuid user_id FK
        bigint expires_at
        integer failures
    }
    users ||--o{ auth_sessions : "user_id"
    users ||--o{ accounts : "user_id"
    accounts ||--o{ blocks : "account_id"
    users ||--o{ transfers : "user_id"
    users ||--o{ recovery_codes : "user_id"
    users ||--o{ mfa_challenges : "user_id"
```

</details>

### Money in: UPI and cards

![Money in: UPI and cards](../diagrams/06-database-guide-03.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
erDiagram
    payment_sessions {
        uuid id PK
        uuid account_id FK
        bigint amount_minor
        text currency
        text status
        text upi_uri
        bigint created_at
        bigint expires_at
        text utr
    }
    unmatched_confirmations {
        uuid id PK
        uuid session_id
        text utr
        bigint amount_minor
        text reason
        text status
        uuid resolved_account
        bigint created_at
        bigint updated_at
    }
    card_payments {
        uuid id PK
        uuid user_id FK
        uuid account_id FK
        bigint amount_minor
        text currency
        text status
        text provider_order_id
        text provider_payment_id
        bigint created_at
    }
    refunds {
        uuid id PK
        uuid card_payment_id FK
        text provider_refund_id
        bigint amount_minor
        text status
        text origin
        bigint created_at
        bigint updated_at
    }
    disputes {
        uuid id PK
        uuid card_payment_id FK
        text provider_dispute_id
        bigint amount_minor
        text status
        bigint created_at
        bigint updated_at
    }
    receivables {
        uuid id PK
        uuid account_id FK
        bigint amount_minor
        bigint collected_minor
        text status
        text source
        text reason
        text note
        bigint created_at
    }
    settlement_lines {
        uuid id PK
        text settlement_id
        text provider_payment_id
        text kind
        bigint amount_minor
        bigint fee_minor
        bigint tax_minor
        text currency
        bigint settled_at
    }
    admin_audit {
        bigserial id PK
        bigint at
        text actor
        text action
        text target
        jsonb detail
    }
    card_payments ||--o{ refunds : "card_payment_id"
    card_payments ||--o{ disputes : "card_payment_id"
```

</details>

### The platform for companies

![The platform for companies](../diagrams/06-database-guide-04.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
erDiagram
    tenants {
        uuid id PK
        text name
        text status
        text webhook_url
        integer webhook_secret_version
        bigint created_at
    }
    api_keys {
        uuid id PK
        uuid tenant_id FK
        text name
        text mode
        text prefix
        text key_hash
        bigint created_at
        bigint revoked_at
        bigint last_used_at
    }
    payouts {
        uuid id PK
        uuid tenant_id FK
        text mode
        uuid account_id FK
        bigint amount_minor
        text currency
        text rail
        jsonb destination
        text status
    }
    collections {
        uuid id PK
        uuid tenant_id FK
        text mode
        uuid account_id FK
        bigint amount_minor
        text currency
        text rail
        jsonb payer
        text status
    }
    webhook_events {
        uuid id PK
        bigserial seq
        uuid tenant_id FK
        boolean livemode
        text event_type
        jsonb payload
        text status
        integer attempts
        bigint next_attempt_at
    }
    tenant_fees {
        uuid tenant_id FK
        text rail
        bigint fixed_minor
        integer bps
        bigint min_minor
        bigint max_minor
    }
    fee_ledger {
        uuid id PK
        uuid tenant_id FK
        text mode
        text kind
        uuid item_id
        uuid account_id FK
        text rail
        text currency
        bigint base_minor
    }
    rail_routes {
        text rail
        text adapter
        integer priority
        boolean enabled
        bigint min_minor
        bigint max_minor
        bigint cost_fixed_minor
        integer cost_bps
    }
    tenants ||--o{ api_keys : "tenant_id"
    tenants ||--o{ payouts : "tenant_id"
    tenants ||--o{ collections : "tenant_id"
    tenants ||--o{ webhook_events : "tenant_id"
    tenants ||--o{ tenant_fees : "tenant_id"
    tenants ||--o{ fee_ledger : "tenant_id"
```

</details>

## `0001_init.sql`

### `users`: Customers and their login sessions

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `email` | text | must be filled; no duplicates allowed |  |
| `password_hash` | text | must be filled | Argon2id, never the password itself |
| `created_at` | a whole number (large) | must be filled |  |

### `auth_sessions`: Customers and their login sessions

| Column | Holds | Rules | Note |
|---|---|---|---|
| `token_hash` | text | unique id of the row | SHA-256 of the token; the token itself is never stored |
| `user_id` | an id (a long unique code) | must be filled; points to a row in `users` |  |
| `created_at` | a whole number (large) | must be filled |  |
| `expires_at` | a whole number (large) | must be filled |  |

### `accounts`: Accounts

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `user_id` | an id (a long unique code) | must be filled; points to a row in `users` |  |
| `owner` | text | must be filled |  |
| `currency` | text | must be filled |  |
| `minor_unit_digits` | a whole number | must be filled |  |
| `balance_minor` | a whole number (large) | must be filled; database refuses unless `balance_minor >= 0`; starts as `0` | The database itself refuses an overdrawn account, even if code has a bug. |
| `created_at` | a whole number (large) | must be filled |  |

### `chain_head`: Hash chain of every transaction

| Column | Holds | Rules | Note |
|---|---|---|---|
| `singleton` | yes or no | unique id of the row; database refuses unless `singleton`; starts as `true` | exactly one row |
| `next_index` | a whole number (large) | must be filled |  |
| `head_hash` | text | must be filled |  |

### `blocks`: Hash chain of every transaction

| Column | Holds | Rules | Note |
|---|---|---|---|
| `idx` | a whole number (large) | unique id of the row |  |
| `prev_hash` | text | must be filled |  |
| `hash` | text | must be filled |  |
| `tx_id` | an id (a long unique code) | no duplicates allowed | NULL for the genesis block; filled for every transaction. |
| `account_id` | an id (a long unique code) | points to a row in `accounts` |  |
| `kind` | text |  |  |
| `currency` | text |  |  |
| `amount_minor` | a whole number (large) |  |  |
| `balance_after_minor` | a whole number (large) |  |  |
| `created_at` | a whole number (large) |  |  |

### `exchange_rates`: Exchange rates (units of currency per 1 USD, in millionths)

| Column | Holds | Rules | Note |
|---|---|---|---|
| `code` | text | unique id of the row |  |
| `per_usd_micro` | a whole number (large) | must be filled; database refuses unless `per_usd_micro > 0` |  |

### `transfers`: Transfers remembered by idempotency key

| Column | Holds | Rules | Note |
|---|---|---|---|
| `user_id` | an id (a long unique code) | must be filled; points to a row in `users` |  |
| `idempotency_key` | text | must be filled |  |
| `from_account` | an id (a long unique code) | must be filled |  |
| `to_account` | an id (a long unique code) | must be filled |  |
| `amount_minor` | a whole number (large) | must be filled |  |
| `receipt` | structured data (JSON) | must be filled |  |
| `created_at` | a whole number (large) | must be filled |  |

### `payment_sessions`: UPI payment sessions

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `account_id` | an id (a long unique code) | must be filled; points to a row in `accounts` |  |
| `amount_minor` | a whole number (large) | must be filled; database refuses unless `amount_minor > 0` |  |
| `currency` | text | must be filled |  |
| `status` | text | must be filled; database refuses unless `status IN ('pending', 'paid')` |  |
| `upi_uri` | text | must be filled |  |
| `created_at` | a whole number (large) | must be filled |  |
| `expires_at` | a whole number (large) | must be filled |  |
| `utr` | text | no duplicates allowed | a bank reference can pay only one session |

**Also in this file:** index `auth_sessions_user` on `auth_sessions`; index `accounts_user` on `accounts`; index `blocks_account` on `blocks`; trigger `blocks_append_only` (a rule the database runs by itself); `transfers`: `PRIMARY KEY (user_id, idempotency_key)`

## `0002_card_payments.sql`

### `card_payments`: Card payments (credit and debit). Card numbers are NEVER stored here: the customer enters them on the payment provider's own checkout.

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `user_id` | an id (a long unique code) | must be filled; points to a row in `users` |  |
| `account_id` | an id (a long unique code) | must be filled; points to a row in `accounts` |  |
| `amount_minor` | a whole number (large) | must be filled; database refuses unless `amount_minor > 0` |  |
| `currency` | text | must be filled |  |
| `status` | text | must be filled; database refuses unless `status IN ('created', 'captured', 'failed', 'review')` | created: waiting for the customer to pay captured: provider confirmed the money, account credited failed: we could not create the order at the provider review: provider reported something odd (wrong amount): NOT credited, a human must look |
| `provider_order_id` | text | no duplicates allowed |  |
| `provider_payment_id` | text | no duplicates allowed | one provider payment can credit only once |
| `created_at` | a whole number (large) | must be filled |  |
| `updated_at` | a whole number (large) | must be filled |  |

**Also in this file:** index `card_payments_user` on `card_payments`

## `0003_refunds_disputes_fees.sql`

### `refunds`: Refunds: money going back to the customer's card.

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `card_payment_id` | an id (a long unique code) | must be filled; points to a row in `card_payments` |  |
| `provider_refund_id` | text | no duplicates allowed |  |
| `amount_minor` | a whole number (large) | must be filled; database refuses unless `amount_minor > 0` |  |
| `status` | text | must be filled; database refuses unless `status IN ('pending', 'processed', 'failed', 'review')` | pending: account already debited, waiting for the provider to finish processed: provider confirmed failed: provider refused; the debit was reversed review: unclear outcome or not enough funds; a human must look |
| `origin` | text | must be filled; database refuses unless `origin IN ('admin', 'provider')` |  |
| `created_at` | a whole number (large) | must be filled |  |
| `updated_at` | a whole number (large) | must be filled |  |

### `disputes`: Disputes (chargebacks): the cardholder's bank takes the money back.

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `card_payment_id` | an id (a long unique code) | must be filled; points to a row in `card_payments` |  |
| `provider_dispute_id` | text | must be filled; no duplicates allowed |  |
| `amount_minor` | a whole number (large) | must be filled; database refuses unless `amount_minor > 0` |  |
| `status` | text | must be filled; database refuses unless `status IN ('open', 'won', 'lost', 'review')` | open: amount is held (debited) while the dispute is decided won: we won, the held amount was given back lost: we lost, the held amount stays debited for good review: could not hold the amount (customer already spent it); a human must look |
| `created_at` | a whole number (large) | must be filled |  |
| `updated_at` | a whole number (large) | must be filled |  |

**Added to existing tables**

| Table | New column | Holds | Rules |
|---|---|---|---|
| `card_payments` | `fee_minor` | a whole number (large) | must be filled; database refuses unless `fee_minor >= 0`; starts as `0` |
| `card_payments` | `tax_minor` | a whole number (large) | must be filled; database refuses unless `tax_minor >= 0`; starts as `0` |

**Also in this file:** index `refunds_payment` on `refunds`; index `disputes_payment` on `disputes`

## `0004_operations.sql`

### `receivables`: Receivables: money a customer owes the bank (lost dispute, refund on spent money)

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `account_id` | an id (a long unique code) | must be filled; points to a row in `accounts` |  |
| `amount_minor` | a whole number (large) | must be filled; database refuses unless `amount_minor > 0` |  |
| `collected_minor` | a whole number (large) | must be filled; starts as `0` |  |
| `status` | text | must be filled; database refuses unless `status IN ('open', 'collected', 'written_off')` |  |
| `source` | text | must be filled | 'dispute' or 'refund' or 'review' |
| `reason` | text | must be filled |  |
| `note` | text |  |  |
| `created_at` | a whole number (large) | must be filled |  |
| `updated_at` | a whole number (large) | must be filled |  |

### `unmatched_confirmations`: UPI: late payments are credited and flagged; unmatched money is never lost

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `session_id` | an id (a long unique code) |  | what the bank said it was for (may not exist) |
| `utr` | text | must be filled; no duplicates allowed |  |
| `amount_minor` | a whole number (large) | must be filled; database refuses unless `amount_minor > 0` |  |
| `reason` | text | must be filled |  |
| `status` | text | must be filled; database refuses unless `status IN ('open', 'credited', 'dismissed')` |  |
| `resolved_account` | an id (a long unique code) |  |  |
| `created_at` | a whole number (large) | must be filled |  |
| `updated_at` | a whole number (large) | must be filled |  |

### `settlement_lines`: Settlement reports imported from the provider

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `settlement_id` | text | must be filled |  |
| `provider_payment_id` | text | must be filled | for kind 'refund' this holds the provider refund id |
| `kind` | text | must be filled; database refuses unless `kind IN ('payment', 'refund')` |  |
| `amount_minor` | a whole number (large) | must be filled; database refuses unless `amount_minor >= 0` |  |
| `fee_minor` | a whole number (large) | must be filled; database refuses unless `fee_minor >= 0`; starts as `0` |  |
| `tax_minor` | a whole number (large) | must be filled; database refuses unless `tax_minor >= 0`; starts as `0` |  |
| `currency` | text | must be filled |  |
| `settled_at` | a whole number (large) |  |  |
| `imported_at` | a whole number (large) | must be filled |  |

### `admin_audit`: Everything an administrator does, append-only

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | bigserial | unique id of the row |  |
| `at` | a whole number (large) | must be filled |  |
| `actor` | text | must be filled |  |
| `action` | text | must be filled |  |
| `target` | text |  |  |
| `detail` | structured data (JSON) | must be filled; starts as `'{}'` |  |

### `chain_anchors`: Chain anchors: head hashes recorded over time, to be published outside the bank

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | bigserial | unique id of the row |  |
| `head_index` | a whole number (large) | must be filled |  |
| `head_hash` | text | must be filled |  |
| `created_at` | a whole number (large) | must be filled |  |

**Added to existing tables**

| Table | New column | Holds | Rules |
|---|---|---|---|
| `card_payments` | `reported_amount_minor` | a whole number (large) |  |
| `card_payments` | `reported_currency` | text |  |
| `card_payments` | `reported_payment_id` | text |  |
| `disputes` | `contest_summary` | text |  |
| `disputes` | `contested_at` | a whole number (large) |  |
| `payment_sessions` | `paid_late` | yes or no | must be filled; starts as `false` |

**Also in this file:** `receivables`: `CHECK (collected_minor >= 0 AND collected_minor <= amount_minor)`; index `receivables_open` on `receivables`; `settlement_lines`: `UNIQUE (settlement_id, provider_payment_id, kind)`; trigger `admin_audit_append_only` (a rule the database runs by itself); trigger `chain_anchors_append_only` (a rule the database runs by itself)

## `0005_platform.sql`

### `tenants`: The platform: client companies ("tenants") that integrate through an API

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `name` | text | must be filled |  |
| `status` | text | must be filled; database refuses unless `status IN ('active', 'suspended')` |  |
| `webhook_url` | text |  |  |
| `webhook_secret_version` | a whole number | must be filled; starts as `1` | The signing secret is derived from the platform master key + tenant id + this number, never stored. Bumping the number rotates the secret. |
| `created_at` | a whole number (large) | must be filled |  |

### `api_keys`: The platform: client companies ("tenants") that integrate through an API

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `tenant_id` | an id (a long unique code) | must be filled; points to a row in `tenants` |  |
| `name` | text | must be filled |  |
| `mode` | text | must be filled; database refuses unless `mode IN ('test', 'live')` |  |
| `prefix` | text | must be filled | first characters, to recognise a key; not secret |
| `key_hash` | text | must be filled; no duplicates allowed | SHA-256 of the key; the key itself is shown once |
| `created_at` | a whole number (large) | must be filled |  |
| `revoked_at` | a whole number (large) |  |  |
| `last_used_at` | a whole number (large) |  |  |

### `payouts`: Payouts: money leaving through a rail (UPI, IMPS, NEFT, RTGS)

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `tenant_id` | an id (a long unique code) | must be filled; points to a row in `tenants` |  |
| `mode` | text | must be filled; database refuses unless `mode IN ('test', 'live')` |  |
| `account_id` | an id (a long unique code) | must be filled; points to a row in `accounts` |  |
| `amount_minor` | a whole number (large) | must be filled; database refuses unless `amount_minor > 0` |  |
| `currency` | text | must be filled |  |
| `rail` | text | must be filled; database refuses unless `rail IN ('upi', 'imps', 'neft', 'rtgs')` |  |
| `destination` | structured data (JSON) | must be filled |  |
| `status` | text | must be filled; database refuses unless `status IN ('pending', 'processing', 'settled', 'failed', 'review')` | pending: debited, rail not asked yet / answer not stored processing: rail accepted it, waiting for the final result settled: money reached the beneficiary failed: rail refused it, money returned to the account review: unclear outcome, money stays held until a person decides |
| `rail_reference` | text |  |  |
| `failure_reason` | text |  |  |
| `idempotency_key` | text | must be filled |  |
| `created_at` | a whole number (large) | must be filled |  |
| `updated_at` | a whole number (large) | must be filled |  |

### `collections`: Collections: money coming in through a rail (UPI collect request)

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `tenant_id` | an id (a long unique code) | must be filled; points to a row in `tenants` |  |
| `mode` | text | must be filled; database refuses unless `mode IN ('test', 'live')` |  |
| `account_id` | an id (a long unique code) | must be filled; points to a row in `accounts` |  |
| `amount_minor` | a whole number (large) | must be filled; database refuses unless `amount_minor > 0` |  |
| `currency` | text | must be filled |  |
| `rail` | text | must be filled; database refuses unless `rail IN ('upi')` |  |
| `payer` | structured data (JSON) | must be filled |  |
| `status` | text | must be filled; database refuses unless `status IN ('pending', 'succeeded', 'failed', 'expired')` |  |
| `rail_reference` | text |  |  |
| `failure_reason` | text |  |  |
| `idempotency_key` | text | must be filled |  |
| `expires_at` | a whole number (large) | must be filled |  |
| `created_at` | a whole number (large) | must be filled |  |
| `updated_at` | a whole number (large) | must be filled |  |

### `webhook_events`: Webhook outbox: events to deliver to the client, written in the SAME transaction as the change

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `seq` | bigserial | must be filled; no duplicates allowed | Strict order of events, even within the same second. Clients page by this number. |
| `tenant_id` | an id (a long unique code) | must be filled; points to a row in `tenants` |  |
| `livemode` | yes or no | must be filled |  |
| `event_type` | text | must be filled |  |
| `payload` | structured data (JSON) | must be filled |  |
| `status` | text | must be filled; database refuses unless `status IN ('pending', 'delivered', 'failed', 'skipped')` | skipped: the client had no webhook URL (they can still read it from GET /v1/events) |
| `attempts` | a whole number | must be filled; starts as `0` |  |
| `next_attempt_at` | a whole number (large) | must be filled |  |
| `last_error` | text |  |  |
| `created_at` | a whole number (large) | must be filled |  |
| `delivered_at` | a whole number (large) |  |  |

**Added to existing tables**

| Table | New column | Holds | Rules |
|---|---|---|---|
| `users` | `tenant_id` | an id (a long unique code) | points to a row in `tenants` |
| `users` | `mode` | text |  |
| `users` | `external_ref` | text |  |
| `users` | `display_name` | text |  |

**Also in this file:** index `api_keys_tenant` on `api_keys`; index `users_tenant_ref` on `users`; `payouts`: `UNIQUE (tenant_id, mode, idempotency_key)`; index `payouts_account` on `payouts`; `collections`: `UNIQUE (tenant_id, mode, idempotency_key)`; index `collections_account` on `collections`; index `webhook_events_due` on `webhook_events`; index `webhook_events_tenant` on `webhook_events`

## `0006_controls_fees_routing.sql`

### `tenant_fees`: Per-client limits, rate cap and pricing

| Column | Holds | Rules | Note |
|---|---|---|---|
| `tenant_id` | an id (a long unique code) | must be filled; points to a row in `tenants` |  |
| `rail` | text | must be filled; database refuses unless `rail IN ('upi', 'imps', 'neft', 'rtgs', 'collect')` |  |
| `fixed_minor` | a whole number (large) | must be filled; database refuses unless `fixed_minor >= 0`; starts as `0` |  |
| `bps` | a whole number | must be filled; database refuses unless `bps BETWEEN 0 AND 10000`; starts as `0` | 100 bps = 1% |
| `min_minor` | a whole number (large) | must be filled; database refuses unless `min_minor >= 0`; starts as `0` |  |
| `max_minor` | a whole number (large) | database refuses unless `max_minor >= 0` |  |

### `fee_ledger`: Per-client limits, rate cap and pricing

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `tenant_id` | an id (a long unique code) | must be filled; points to a row in `tenants` |  |
| `mode` | text | must be filled; database refuses unless `mode IN ('test', 'live')` |  |
| `kind` | text | must be filled; database refuses unless `kind IN ('payout', 'collection')` |  |
| `item_id` | an id (a long unique code) | must be filled |  |
| `account_id` | an id (a long unique code) | must be filled; points to a row in `accounts` |  |
| `rail` | text | must be filled |  |
| `currency` | text | must be filled |  |
| `base_minor` | a whole number (large) | must be filled |  |
| `fee_minor` | a whole number (large) | must be filled; database refuses unless `fee_minor >= 0` |  |
| `charged_via` | text | must be filled; database refuses unless `charged_via IN ('deduct', 'invoice')` |  |
| `status` | text | must be filled; database refuses unless `status IN ('charged', 'reversed')` |  |
| `created_at` | a whole number (large) | must be filled |  |
| `updated_at` | a whole number (large) | must be filled |  |

### `rail_routes`: Routing across several banks

| Column | Holds | Rules | Note |
|---|---|---|---|
| `rail` | text | must be filled; database refuses unless `rail IN ('upi', 'imps', 'neft', 'rtgs')` |  |
| `adapter` | text | must be filled |  |
| `priority` | a whole number | must be filled; starts as `100` | lower is tried first, after cost |
| `enabled` | yes or no | must be filled; starts as `true` |  |
| `min_minor` | a whole number (large) | must be filled; starts as `0` |  |
| `max_minor` | a whole number (large) |  |  |
| `cost_fixed_minor` | a whole number (large) | must be filled; starts as `0` | what THIS bank charges us, to pick the cheapest |
| `cost_bps` | a whole number | must be filled; database refuses unless `cost_bps BETWEEN 0 AND 10000`; starts as `0` |  |

**Added to existing tables**

| Table | New column | Holds | Rules |
|---|---|---|---|
| `accounts` | `status` | text | must be filled; starts as `'active'` |
| `accounts` | `frozen_reason` | text |  |
| `accounts` | `frozen_by` | text |  |
| `accounts` | `per_txn_limit_minor` | a whole number (large) | database refuses unless `per_txn_limit_minor > 0` |
| `accounts` | `daily_limit_minor` | a whole number (large) | database refuses unless `daily_limit_minor > 0` |
| `users` | `kyc_status` | text | must be filled; starts as `'unverified'` |
| `tenants` | `max_payout_minor` | a whole number (large) | database refuses unless `max_payout_minor > 0` |
| `tenants` | `daily_payout_limit_minor` | a whole number (large) | database refuses unless `daily_payout_limit_minor > 0` |
| `tenants` | `unverified_daily_limit_minor` | a whole number (large) | database refuses unless `unverified_daily_limit_minor >= 0` |
| `tenants` | `api_rate_limit_per_min` | a whole number | database refuses unless `api_rate_limit_per_min > 0` |
| `tenants` | `fee_mode` | text | must be filled; starts as `'none'` |
| `payouts` | `fee_minor` | a whole number (large) | must be filled; starts as `0` |
| `payouts` | `adapter` | text |  |
| `collections` | `fee_minor` | a whole number (large) | must be filled; starts as `0` |
| `collections` | `adapter` | text |  |

**Also in this file:** index `blocks_account_time` on `blocks`; `tenant_fees`: `PRIMARY KEY (tenant_id, rail)`; `fee_ledger`: `UNIQUE (kind, item_id)`; index `fee_ledger_tenant_time` on `fee_ledger`; `rail_routes`: `PRIMARY KEY (rail, adapter)`

## `0007_two_factor_mpin.sql`

### `recovery_codes`: One-time recovery codes for a lost phone: stored hashed, each works once.

| Column | Holds | Rules | Note |
|---|---|---|---|
| `user_id` | an id (a long unique code) | must be filled; points to a row in `users` |  |
| `code_hash` | text | must be filled |  |
| `used_at` | a whole number (large) |  |  |

### `mfa_challenges`: A password was right but a code is still needed: a 5-minute challenge with a try limit.

| Column | Holds | Rules | Note |
|---|---|---|---|
| `token_hash` | text | unique id of the row |  |
| `user_id` | an id (a long unique code) | must be filled; points to a row in `users` |  |
| `expires_at` | a whole number (large) | must be filled |  |
| `failures` | a whole number | must be filled; starts as `0` |  |

**Added to existing tables**

| Table | New column | Holds | Rules |
|---|---|---|---|
| `users` | `totp_secret` | text |  |
| `users` | `totp_enabled` | yes or no | must be filled; starts as `false` |
| `users` | `totp_last_step` | a whole number (large) | must be filled; starts as `0` |
| `users` | `mpin_hash` | text |  |
| `users` | `mpin_failures` | a whole number | must be filled; starts as `0` |
| `users` | `mpin_locked_until` | a whole number (large) | must be filled; starts as `0` |

**Also in this file:** `recovery_codes`: `PRIMARY KEY (user_id, code_hash)`; index `mfa_challenges_user` on `mfa_challenges`

## `0008_password_reset.sql`

### `password_resets`: Forgot-password: one emailed 6-digit code per person, valid for 10 minutes, five tries. Only a hash of the code is stored. Asking again replaces the old code.

| Column | Holds | Rules | Note |
|---|---|---|---|
| `user_id` | an id (a long unique code) | unique id of the row; points to a row in `users` |  |
| `code_hash` | text | must be filled |  |
| `requested_at` | a whole number (large) | must be filled |  |
| `expires_at` | a whole number (large) | must be filled |  |
| `failures` | a whole number | must be filled; starts as `0` |  |

## `0009_customer_limit.sql`

**Added to existing tables**

| Table | New column | Holds | Rules |
|---|---|---|---|
| `users` | `daily_limit_minor` | a whole number (large) | database refuses unless `daily_limit_minor IS NULL OR daily_limit_minor > 0` |

## `0010_operators.sql`

### `operators`: Named bank staff with limited roles. Each operator has their OWN token (shown once, stored only as a SHA-256 hash), so the audit log can say WHO did something, and one person can be switched off without changing everyone's token. The ADMIN_TOKEN from the environment still works and counts as the "admin" role (the owner / break-glass key).

| Column | Holds | Rules | Note |
|---|---|---|---|
| `id` | an id (a long unique code) | unique id of the row |  |
| `name` | text | must be filled; database refuses unless `name ~ '^[A-Za-z0-9 ._-]{1,40}$'` |  |
| `role` | text | must be filled; database refuses unless `role IN ('viewer', 'support', 'finance', 'admin')` |  |
| `token_hash` | text | must be filled; no duplicates allowed |  |
| `created_at` | a whole number (large) | must be filled |  |
| `disabled_at` | a whole number (large) |  |  |

