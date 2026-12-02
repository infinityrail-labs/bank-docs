# Layer 8: Integrity and upkeep (`chain.rs`, `worker.rs`, `metrics.rs`)

*Backend, layer 8 of 8. Generated numbers were measured on 2026-12-02.*

## In one sentence
This layer keeps the bank **honest** (a tamper-evident ledger that shows if history was edited), **running** (background jobs), and **observable** (numbers that monitoring tools can watch).

## An everyday picture
A ledger book where every page is **stamped with a fingerprint of the page before it**: tear out or change a page and every later stamp stops matching. Plus a night-shift crew that does the chores on a timer (send messages, tidy up, re-check the book), and a dashboard on the wall with dials.

## Ramu, Somu and Hari
Every ledger page carries the fingerprint of the page before it. If Hari tried to change an old page, every later fingerprint would stop matching, and the night crew's hourly check would ring the alarm. A copy of the newest fingerprint is kept outside the bank.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 9 and 10.*

## Where it sits
![Where it sits](../../diagrams/layer-b8-integrity-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  B["Layer 3: every money change calls append()"] --> CH["chain.rs: build a block with the previous hash"]
  CH --> DB[("blocks (append-only)")]
  W["worker.rs: timers"] --> V["verify the whole chain"]
  W --> An["record an anchor (head hash)"]
  W --> WH["deliver webhooks"]
  V --> M["metrics.rs: bank_chain_valid"]
  M --> Prom["Prometheus / Grafana / Alertmanager"]
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 3 |
| Lines in total | 469 |
| Lines of real code | 377 |
| Lines of comments (explanations) | 42 |
| Functions | 17 |
| Functions that wait (`async`) | 2 |
| Decisions: `if` | 13 |
| Decisions: `match` blocks, with their branches | 6, 18 branches |
| Loops (`for` + `while` + `loop`) | 8 |
| Hidden loops (`.map`, `.filter`, ...) | 0 |
| Types you can create | 7 |
| Database questions (`sqlx::query`) | 0 |
| Automated tests | 8 |
| Deepest `{ }` nesting in any file | 8 |
| Longest functions | `spawn` (32 lines); `render` (27 lines); `anchor_and_verify` (25 lines) |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `src/chain.rs` | 188 | 7 | 3 | 1 | 4 | A tamper-evident ledger: a hash chain ("blockchain") of every transaction. |
| `src/metrics.rs` | 134 | 7 | 1 | 5 | 2 | Numbers for monitoring, in the Prometheus text format (`GET /metrics`, admin token). |
| `src/worker.rs` | 147 | 3 | 9 | 2 | 2 | Background jobs that run while the server is up: |

## The hash chain (`chain.rs`)
- Every transaction becomes a **block**: `{index, prev_hash, transaction, hash}`.
- The block's **hash** is the SHA-256 of `index | prev_hash | the transaction's fields` (id, account, kind, currency, amount, balance after, time). Block 0 is the **genesis** block whose "previous hash" is 64 zeros.
- **Change any old transaction** and its hash changes, so the next block's `prev_hash` no longer matches, and so on to the end. `verify` walks the chain and reports **exactly where** the history was altered.
- **Second guard:** the database itself refuses `UPDATE` and `DELETE` on `blocks` (a trigger), so editing needs someone to remove the trigger first.
- **Honest scope:** this is a **private, single-writer** chain run by the bank itself. It gives **tamper evidence**, not a distributed network and not a cryptocurrency.
- **Anchors:** an *anchor* is the head hash at one moment. Copies kept **outside** the bank (`scripts/publish_anchors.py`) mean even someone with full database access cannot rewrite history without the outside copies disagreeing. `GET /chain/anchors` is **public on purpose** so auditors and partners can keep copies.

`Bank::verify_chain` reads the chain in pages of 5,000 blocks and feeds a `Verifier`, so verifying a huge ledger does not need it all in memory.

## The background jobs (`worker.rs`)
One task runs several timers; every tick does one chore:
| Timer | Chore |
|---|---|
| every **5 seconds** | deliver queued webhooks to client companies (`webhooks.rs`) |
| every **60 seconds** | close UPI collect requests nobody answered in time |
| every `ANCHOR_INTERVAL_SECS` (default **1 hour**) | record an anchor and **re-verify the whole chain**. A failure turns `/ready` red, sets `bank_chain_valid` to 0 and logs at ERROR level. |
| every `RECOVERY_INTERVAL_SECS` (default 5 minutes), **only if** `AUTO_RECOVERY=true` | collect owed money from customer balances. Off by default: a policy decision for the bank and its lawyers. |

## Monitoring (`metrics.rs`)
`GET /metrics` (operator token) answers in the **Prometheus** text format:
- `bank_http_requests_total{route,status}`: how many requests, per route and status.
- `bank_events_total{event}`: named events (for example `card_webhook_credited`).
- `bank_chain_valid`: **1** if the ledger last verified, **0** if not. **Alert on 0.**
- gauges added by the route (open review items, open receivables, queued and failed webhooks, frozen accounts, suspended clients).

The `ops/` folder (see [operations](o1-operations.md)) holds the alert rules, the Prometheus and Alertmanager settings and Grafana dashboards that read these.

## The types to know
**`src/chain.rs`**

- `struct Block`
- `struct ChainStatus`
- `struct Anchor`: A head hash recorded at a moment in time.
- `struct Verifier`: Checks blocks one at a time, so a huge chain can be verified page by page without holding it all in memory.

**`src/metrics.rs`**

- `struct Metrics`

**`src/worker.rs`**

- `struct WorkerConfig`


## Public functions
**`src/chain.rs`**

- `fn genesis() -> Block`
- `fn build_block(index: u64, prev_hash: &str, transaction: Option<Transaction>) -> Block`: Make the block at `index` that follows a block whose hash is `prev_hash`.
- `fn new() -> Verifier`
- `fn feed(&mut self, block: &Block)`: Feed the next block, in order.
- `fn finish(self) -> ChainStatus`
- `fn verify(chain: &[Block]) -> ChainStatus`: Re-check a whole chain held in memory.

**`src/metrics.rs`**

- `fn new() -> Metrics`
- `fn request(&self, route: &str, status: u16)`
- `fn latency(&self, seconds: f64)`: Record how long one request took.
- `fn event(&self, name: &str)`: Count something that happened, e.g.
- `fn set_chain_ok(&self, ok: bool)`
- `fn chain_ok(&self) -> bool`
- `fn render(&self, gauges: &[(&str, f64)]) -> String`: `gauges` are values read from the database at scrape time.

**`src/worker.rs`**

- `fn spawn(bank: Bank, metrics: Arc<Metrics>, config: WorkerConfig)`
- `async fn anchor_and_verify(bank: &Bank, metrics: &Metrics) -> bool`: Record an anchor, then verify everything.
- `async fn recover_all(bank: &Bank)`: Collect every open receivable as far as customer balances allow.


## Everything that can go wrong in this layer
*This layer does not raise named failures itself.*

## Database tables
*This layer does not read or change database tables.*

## Tests: the promises this layer keeps
**`src/chain.rs`** (4)

- Untouched chain is valid
- Editing an old amount is detected
- Deleting a block is detected
- Rewriting a block and its hash still breaks the next link

**`src/metrics.rs`** (2)

- Latency is a cumulative histogram
- Renders counters and gauges

**`src/worker.rs`** (2)

- A healthy chain passes and an altered one raises the alarm
- Recovery collects what customers can pay


## How to change it
- **A new background chore:** add a timer and a branch in `worker.rs`'s `select!` loop, keep the chore **short and safe to repeat** (the server may restart at any time), and document it in the table above.
- **A new metric:** call `state.metrics.event("name")` where it happens (counter), or add a gauge in `routes/health.rs` `metrics_text`. Add an alert in `ops/alerts.yml` if it matters.
- **Change what is hashed:** **don't**, unless you are starting a new ledger: every existing block would stop verifying. If you must, add a version marker and keep the old rule for old blocks.

## Common mistakes
- Treating the chain as a backup. It proves history was not edited; it does not restore it. Backups and the restore drill do that (`scripts/`).
- Anchoring only inside the bank. Anchors must be **copied outside** to mean anything.
- Making a chore slow or non-repeatable: the worker must be safe to restart mid-chore.

**Previous:** [Layer 7](b7-rails.md) | **Next:** [Layer 9: The database](b9-database.md)
