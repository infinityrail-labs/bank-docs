# Layer 7: Rails, the roads to other banks (`rails/`)

*Backend, layer 7 of 8. Generated numbers were measured on 2026-12-01.*

## In one sentence
A **rail** is a road money travels on between banks (**UPI, IMPS, NEFT, RTGS**). This layer defines **one small interface** every bank connection must follow, ships a **pretend bank** for testing, and **chooses** between banks.

## An everyday picture
The platform does not care *which* courier company carries a parcel, only that every courier answers the same few questions: "delivered", "accepted, will confirm later", "refused", "never picked up", or "no idea what happened". Each real bank connection is an **adapter** that translates one bank's own language into those answers. In test mode the only courier is a **simulator** that answers on demand.

## Ramu, Somu and Hari
A rail is the road from our bank to another bank. Hari does not care which courier carries the parcel, only that every courier answers with one of five honest answers: delivered, accepted, refused, never picked up, or no idea. In the play wing, a pretend bank answers on demand, so Somu can practise safely.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 5 and 8.*

## Where it sits
![Where it sits](../../diagrams/layer-b7-rails-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  P["Layer 6: payouts and collections"] --> RT["rails/router.rs: pick a bank"]
  RT --> R1["Adapter: bank A (real, not built yet)"]
  RT --> R2["Adapter: bank B (real, not built yet)"]
  P -->|"test mode, always"| Sim["rails/simulator.rs: the pretend bank"]
  R1 -.->|"signed callback"| CB["POST /rails/:name/callback"]
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 3 |
| Lines in total | 625 |
| Lines of real code | 470 |
| Lines of comments (explanations) | 79 |
| Functions | 30 |
| Functions that wait (`async`) | 4 |
| Decisions: `if` | 8 |
| Decisions: `match` blocks, with their branches | 6, 23 branches |
| Loops (`for` + `while` + `loop`) | 0 |
| Hidden loops (`.map`, `.filter`, ...) | 6 |
| Types you can create | 14 |
| Database questions (`sqlx::query`) | 0 |
| Automated tests | 12 |
| Deepest `{ }` nesting in any file | 4 |
| Longest functions | `validate_payout` (34 lines); `order` (16 lines); `behaviour_for_account` (13 lines) |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `src/rails/mod.rs` | 279 | 12 | 3 | 0 | 5 | Rails: the roads money travels on outside this system (UPI, IMPS, NEFT, RTGS). |
| `src/rails/router.rs` | 199 | 9 | 1 | 0 | 4 | Choosing between several banks for the same rail. |
| `src/rails/simulator.rs` | 147 | 9 | 4 | 0 | 3 | A pretend bank, used for ALL test-mode traffic. |

## The interface every bank must provide
```rust
pub trait Rail: Send + Sync {
    fn name(&self) -> &'static str;                                                    // used in the callback address
    async fn submit_payout(&self, request: &PayoutRequest) -> Result<RailAck, RailError>;
    async fn request_collection(&self, request: &CollectionRequest) -> Result<RailAck, RailError>;
    fn parse_callback(&self, headers: &HeaderMap, body: &[u8]) -> Result<RailEvent, RailError>;
}
```
A **trait** means "anything that can do these jobs". The platform talks only to the trait, so adding a bank never changes the platform's code.

## The five honest answers
| Answer | Written as | Meaning | What the platform does |
|---|---|---|---|
| Delivered | `Ok(RailAck::Settled { reference })` | The money arrived. | Mark `settled`. |
| Accepted | `Ok(RailAck::Accepted { reference })` | The bank has it; the final answer comes later by **callback**. | Mark `processing`. |
| Refused | `Err(RailError::Rejected(reason))` | The bank definitely refused (say, the beneficiary does not exist). Another bank would refuse too. | Return the money, `failed`. **No failover.** |
| Never sent | `Err(RailError::NotSent(reason))` | The request **provably never left us** (could not connect, or the adapter's own circuit breaker is open). | Safe to try the **next bank**. Say this **only when certain**. |
| No idea | `Err(RailError::Unavailable(reason))` | No clear answer. The payment may or may not have happened. | Money stays held, `review`. **Never guess.** |

Later, a real bank's **callback** arrives as a `RailEvent`: `PayoutSettled`, `PayoutFailed`, `CollectionSucceeded` or `CollectionFailed`. `parse_callback` must **prove** the message is genuine (check the bank's signature) or refuse it.

## Validation and limits (`rails/mod.rs`)
`validate_payout` refuses a payout **before** any money moves:
- **Rupees only.** These rails move INR.
- **Amount range** per rail (in paise): UPI Rs 1 to Rs 1,00,000; IMPS Rs 1 to Rs 5,00,000; NEFT Rs 1 to Rs 10 crore; RTGS from Rs 2,00,000 up to Rs 10 crore. Your bank agreement may set tighter ones.
- **Destination shape:** UPI needs a valid UPI address (`name@handle`). IMPS, NEFT and RTGS need an account number (9 to 18 digits), an **IFSC** (4 capital letters, a zero, then 6 letters or digits) and a beneficiary name (not empty, at most 100 characters).
- A wrong kind of destination for the rail gives `InvalidDestination`; a wrong amount or currency gives `InvalidRail`.

## Test mode and live mode (`Rails`)
`Rails::new()` starts with **only the simulator**. **Test mode always uses it.** **Live mode has no rails until real adapters are registered** (`register_live(kind, adapter)`), so nothing can pretend to move real money. Today **no real bank is connected**, so live requests are refused and move nothing.

## The pretend bank (`rails/simulator.rs`)
It never talks to anything. The **destination** decides the answer, so a developer can trigger every outcome without setup:

| UPI address ends with | Account number starts with | Answer |
|---|---|---|
| `@fail` | `000` | refused |
| `@pending` | `111` | accepted; stays `processing` until you settle it with the sandbox endpoints |
| `@timeout` | `999` | no answer (the unclear case) |
| `@down` | `888` | could not be reached, nothing sent (safe to try another bank) |
| anything else | anything else | succeeds at once |

## Choosing a bank (`rails/router.rs`)
For one rail with several banks, in this order of preference:
1. the bank that costs **us** least for this amount (`fixed + percent` of the amount),
2. then the lower `priority` number,
3. then the name (so the order never changes).

A bank is **skipped** when it is disabled, when the amount is outside its range, or when its **circuit is open**: after **3 failures in a row** it is left alone for **30 seconds**, instead of making every payment wait on a dead bank. Rules are stored in the `rail_routes` table and edited in the operator console's **Banks** tab (`PUT /admin/rails/routes`).

## The types to know
**`src/rails/mod.rs`**

- `enum RailKind`
- `enum Destination`: Where a payout goes.
- `struct PayoutRequest`
- `struct CollectionRequest`
- `enum RailAck`: The rail's immediate answer.
- `enum RailError`
- `enum RailEvent`: A message from the rail about something that was in flight.
- `trait Rail`
- `struct Rails`: Which adapter handles which rail, per mode.

**`src/rails/router.rs`**

- `struct RouteRule`: How one bank is used for one rail.
- `struct Router`

**`src/rails/simulator.rs`**

- `struct Simulator`


## Public functions
**`src/rails/mod.rs`**

- `fn as_str(&self) -> &'static str`
- `fn limits(&self) -> (Cents, Cents)`: (smallest, largest) amount in paise.
- `fn validate_payout(rail: RailKind, amount: Cents, currency: &str, destination: &Destination) -> Result<(), BankError>`: Check that a payout is sensible for its rail BEFORE any money moves.
- `fn new() -> Rails`: Starts with only the simulator.
- `fn register_live(&mut self, kind: RailKind, adapter: Arc<dyn Rail>)`: Connect a bank to a rail.
- `fn sandbox(&self) -> Arc<dyn Rail>`
- `fn live_adapters(&self, kind: RailKind) -> Vec<Arc<dyn Rail>>`: Every live bank connected to this rail (empty if none).
- `fn live_by_name(&self, name: &str) -> Option<Arc<dyn Rail>>`: A registered live adapter, found by name (for inbound callbacks).

**`src/rails/router.rs`**

- `fn new() -> Router`
- `fn is_open(&self, name: &str, now: u64) -> bool`
- `fn record_success(&self, name: &str)`
- `fn record_failure(&self, name: &str, now: u64)`: The bank did not answer properly (could not be reached, or gave no clear answer).
- `fn order(&self, adapters: &[Arc<dyn Rail>], rules: &HashMap<String, RouteRule>, amount: Cents, now: u64) -> Vec<Arc<dyn Rail>>`: The banks to try, in order, for a payment of `amount`.

**`src/rails/simulator.rs`**

- `fn new() -> Simulator`


## Everything that can go wrong in this layer
| Failure | What the person reads | HTTP | Raised how often, in which files |
|---|---|---:|---|
| `InvalidDestination` | invalid destination for this rail | 400 | 3: `mod.rs` |
| `InvalidRail` | this rail is not valid for this amount or currency | 400 | 2: `mod.rs` |

## Database tables
*This layer does not read or change database tables.*

## Tests: the promises this layer keeps
**`src/rails/mod.rs`** (5)

- Upi needs a vpa and a sane amount
- Bank rails need a valid account and ifsc
- Each rail has its own limits
- Destinations deserialize from plain json
- Test mode uses the simulator and live mode has nothing until registered

**`src/rails/router.rs`** (4)

- The cheapest bank goes first then priority then name
- Percentage costs change the order with the amount
- Disabled banks and amounts outside the range are skipped
- A bank that keeps failing is left alone for a while

**`src/rails/simulator.rs`** (3)

- Magic vpas choose the outcome
- Magic account numbers choose the outcome
- Collections follow the payer vpa


The deeper rail behaviour (failover only after `NotSent`, `review` after `Unavailable`, the simulator's `@down`) is proven in `tenant/tests.rs` (layer 6).

## How to connect a real bank
1. Create `src/rails/<bankname>.rs` and implement `Rail`.
2. Map the bank's answers to the five honest answers above. **When in doubt, `Unavailable`.** `NotSent` only when you are certain nothing left.
3. In `parse_callback`, verify the bank's signature first.
4. Register it where `Rails` is built: `rails.register_live(RailKind::Upi, Arc::new(MyBank::new()))`. The callback address `POST /rails/<name>/callback` already exists.
5. Test it with a fake bank server (see how `tenant/tests.rs` does it).
6. A **licensed partner bank agreement** is needed before real use; see `docs/RAILS.md`.

## Common mistakes
- Returning `NotSent` after a timeout. A timeout means "maybe it was sent": that is `Unavailable`.
- Returning `Rejected` for a temporary error. The platform will return the customer's money and never retry.
- Forgetting to verify the callback's signature: anyone could then tell the platform a payout settled.

**Previous:** [Layer 6](b6-platform.md) | **Next:** [Layer 8: Integrity and upkeep](b8-integrity.md)
