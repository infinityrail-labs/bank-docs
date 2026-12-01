# Layer 7: Rails, the roads to other banks (`rails/`)

*Backend, layer 7 of 8. Generated numbers were measured on {{DATE}}.*

## In one sentence
A **rail** is a road money travels on between banks (**UPI, IMPS, NEFT, RTGS**). This layer defines **one small interface** every bank connection must follow, ships a **pretend bank** for testing, and **chooses** between banks.

## An everyday picture
The platform does not care *which* courier company carries a parcel, only that every courier answers the same few questions: "delivered", "accepted, will confirm later", "refused", "never picked up", or "no idea what happened". Each real bank connection is an **adapter** that translates one bank's own language into those answers. In test mode the only courier is a **simulator** that answers on demand.

## Ramu, Somu and Hari
A rail is the road from our bank to another bank. Hari does not care which courier carries the parcel, only that every courier answers with one of five honest answers: delivered, accepted, refused, never picked up, or no idea. In the play wing, a pretend bank answers on demand, so Somu can practise safely.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 5 and 8.*

## Where it sits
```mermaid
flowchart TB
  P["Layer 6: payouts and collections"] --> RT["rails/router.rs: pick a bank"]
  RT --> R1["Adapter: bank A (real, not built yet)"]
  RT --> R2["Adapter: bank B (real, not built yet)"]
  P -->|"test mode, always"| Sim["rails/simulator.rs: the pretend bank"]
  R1 -.->|"signed callback"| CB["POST /rails/:name/callback"]
```

## The numbers
{{STATS}}

## The files
{{FILES}}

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
{{TYPES}}

## Public functions
{{FUNCTIONS}}

## Everything that can go wrong in this layer
{{ERRORS}}

## Database tables
{{TABLES}}

## Tests: the promises this layer keeps
{{TESTS}}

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
