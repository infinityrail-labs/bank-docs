# Layer 9: The database (`migrations/`, PostgreSQL)

*The foundation under the backend. Generated numbers were measured on 2026-12-02.*

## In one sentence
PostgreSQL **keeps every record**, and many of the bank's safety rules are enforced **by the database itself**, so even a bug in the code cannot break them.

## An everyday picture
A set of filing cabinets with **rules built into the drawers**: a drawer that physically will not accept a negative balance, will not let anyone pull out or alter a ledger page, and will not accept the same bank reference twice. The staff (the code) work faster knowing the cabinets protect them from mistakes.

## Ramu, Somu and Hari
The filing cabinets have rules built into the drawers: one will not take a negative balance, another will not let anyone change a ledger page, another will not take the same bank reference twice. Hari works faster because the cabinets protect him from his own slips.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 9.*

## The numbers
| Migration | Tables | Indexes | Rules (`CHECK`) | Links (`REFERENCES`) | `UNIQUE` | Triggers | Lines |
|---|---:|---:|---:|---:|---:|---:|---:|
| `0001_init.sql` | 8 | 3 | 5 | 5 | 3 | 1 | 94 |
| `0002_card_payments.sql` | 1 | 1 | 2 | 2 | 2 | 0 | 20 |
| `0003_refunds_disputes_fees.sql` | 2 | 2 | 7 | 2 | 2 | 0 | 39 |
| `0004_operations.sql` | 5 | 1 | 10 | 1 | 2 | 2 | 89 |
| `0005_platform.sql` | 5 | 6 | 13 | 7 | 5 | 0 | 105 |
| `0006_controls_fees_routing.sql` | 3 | 2 | 22 | 3 | 1 | 0 | 69 |
| `0007_two_factor_mpin.sql` | 2 | 1 | 0 | 2 | 0 | 0 | 26 |
| `0008_password_reset.sql` | 1 | 0 | 0 | 1 | 0 | 0 | 10 |
| `0009_customer_limit.sql` | 0 | 0 | 1 | 0 | 0 | 0 | 4 |
| `0010_operators.sql` | 1 | 0 | 2 | 0 | 1 | 0 | 12 |
| **Total** | **28** | **16** | **62** | **23** | **16** | **3** | **468** |

The same numbers in words: **26 tables**, each created by a numbered **migration**. Every table and column is explained in [the database guide](../06-database-guide.md), and the connections between tables are drawn there too.

## How migrations work
- A **migration** is a numbered SQL file (`0001_init.sql`, `0002_...`). `main.rs` applies them in order at start-up (`sqlx::migrate!().run(&pool)`), **each exactly once**, and records which ones ran.
- **Never edit an old migration.** A database that already ran it would not run it again, so editing it only makes new and old databases differ. To change something, add the next number.
- Every test builds a **fresh database from all migrations**, so a broken migration fails the tests immediately.

## Rules the database enforces by itself
| Rule | How | Where it matters |
|---|---|---|
| **No negative balance** | `CHECK (balance_minor >= 0)` on `accounts` | even a coding bug cannot overdraw an account |
| **History cannot be edited** | triggers refuse `UPDATE`/`DELETE` on `blocks` (the ledger) and `admin_audit` | tamper evidence; the audit log is permanent |
| **No double credit** | `UNIQUE` on the bank reference (UTR) and on provider payment ids | a replayed payment cannot credit twice |
| **Retry-safe requests** | `UNIQUE (tenant_id, mode, idempotency_key)` on `payouts` and `collections`; the `transfers` table remembers keys | the same key twice is one operation |
| **Only valid states** | `CHECK (status IN (...))`, for example payouts: `pending`, `processing`, `settled`, `failed`, `review` | a typo in code cannot invent a new state |
| **One chain head** | a single-row table (`singleton boolean PRIMARY KEY CHECK (singleton)`) | exactly one "latest block" can exist |
| **Charge a fee once** | a unique rule on `fee_ledger` | retries cannot double-charge |
| **Links must be real** | `REFERENCES` (foreign keys), for example every `accounts.user_id` points at a real `users` row | no orphaned records |

## Patterns to recognise in the SQL
| Pattern | Plain meaning |
|---|---|
| `FOR UPDATE` | "lock these rows until my transaction ends" (so nobody else changes them meanwhile) |
| `pg_advisory_xact_lock(hash(key))` | "lock a *name* instead of a row": makes two requests with the same idempotency key wait for each other |
| `SET statement_timeout = '15s'` | a runaway query cannot hold locks forever (set on every connection in `main.rs`) |
| Money columns are `bigint` | whole numbers of the smallest unit: no decimals |
| Times are `bigint` unix seconds | one simple format; conversion happens at the edges |

## Backups and the restore drill
`scripts/backup.sh` writes a compressed dump, a `.head` file (the ledger's last block number and hash at that instant) and a checksum. `scripts/restore_drill.sh` proves a backup is good: it restores into a scratch database, runs the bank's own integrity check, checks the last block matches the `.head` file, and drops the scratch database. A backup you have never restored is a hope, not a backup: run the drill weekly. Details: [operations](o1-operations.md).

## Tests
The 195 backend tests run against a **real PostgreSQL** database (each test gets its own temporary database through `#[sqlx::test]`), not a pretend one. That is how the rules above are proven to hold.

## How to change it
1. Add `migrations/000N_what_it_does.sql`. Comment above each table and beside each column (the guide is built from the comments).
2. Prefer rules the database enforces (`NOT NULL`, `CHECK`, `REFERENCES`, `UNIQUE`) over rules only the code remembers.
3. Never change a column type of a big table casually; think about the lock it takes.
4. Run `cargo test`, then regenerate [the database guide](../06-database-guide.md).

## Common mistakes
- Editing an old migration.
- Adding a rule only in Rust and not in the database: the next developer can bypass it.
- Forgetting an index on a column you search by. Slow queries hold locks longer.

**Previous:** [Layer 8](b8-integrity.md) | **Next:** [Operations](o1-operations.md)
