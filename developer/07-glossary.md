# 7. Glossary: banking words and programming words, A to Z

## Banking words
| Word | Plain meaning |
|---|---|
| **Account** | A record of how much money a person or company holds, in one currency. |
| **Anchor** | A copy of the ledger's fingerprint kept *outside* the bank, so history cannot be rewritten unnoticed. |
| **Audit log** | A permanent diary of everything staff did, written before they did it. |
| **Balance** | The money in an account right now, as a whole number of the smallest unit. |
| **Chargeback / dispute** | A cardholder's bank takes money back and the bank may contest it. |
| **Collection** | Money coming **in**: asking someone to pay (a UPI collect request). |
| **Customer** | A person with a login (the app), or one of a client company's own users (no login here). |
| **FX / exchange rate** | How many units of one currency equal one unit of another. Stored in whole numbers (millionths). |
| **IMPS / NEFT / RTGS / UPI** | Indian ways to move money between banks: instant (IMPS, UPI), batch (NEFT), large and fast (RTGS). |
| **KYC** | "Know your customer": proof of identity. Unverified customers may be limited. |
| **Ledger** | The book of every money movement, in order. Here it is also a **hash chain**. |
| **Live / test mode** | Test = fake money and a pretend bank. Live = real money (not available until a licensed partner bank is connected). Two separate worlds. |
| **MPIN** | A 6-digit PIN that protects payments and the app lock. |
| **Operator** | The bank's own staff using the operator console. |
| **Payout** | Money going **out** to someone through a rail. |
| **Rail** | A road money travels on between banks: UPI, IMPS, NEFT, RTGS. |
| **Receivable** | Money a customer owes the bank (for example a lost chargeback). |
| **Reconciliation** | Checking that the provider's report and our own records agree. |
| **Refund** | Sending money back to a customer's card. |
| **Review item** | Something the system is unsure about, waiting for a person to decide. |
| **Settled** | The money reached its destination. |
| **Tenant / client** | A company that uses the bank through the API. |
| **VPA** | A UPI address like `asha@okbank`. |

## Programming words
| Word | Plain meaning |
|---|---|
| **API** | The menu of requests a program accepts. Each item is an *endpoint* like `POST /transfers`. |
| **Async / await** | "This may take a while (database, network); wait without freezing everything." |
| **Argon2** | A deliberately slow way to scramble passwords so a stolen database is useless. |
| **Bearer token** | A secret string sent in the `Authorization` header to prove who you are. |
| **Branch (code)** | One of the outcomes of an `if` or `match`. |
| **Circuit breaker** | After a bank fails several times, stop trying it for a while so one broken bank cannot slow everything. |
| **CORS** | The browser rule about which websites may call the API. Only listed addresses are allowed. |
| **CSP** | A header that tells the browser which scripts may run. Ours allows only our own files. |
| **Enum** | A type that is *one of* a fixed set of choices (for example the ways a payout can end). |
| **Handler** | The function that answers one endpoint. |
| **Hash** | A fingerprint of some data: the same data gives the same fingerprint, any change gives a completely different one. |
| **Hash chain** | Each block contains the previous block's hash. Change an old block and every later hash stops matching. |
| **HMAC / signature** | A hash made with a shared secret, proving a message is genuine and unchanged. |
| **Idempotency key** | A unique label on a request. The same label twice means "same request": do it once, return the same answer. |
| **Index (database)** | A shortcut for finding rows fast. |
| **Migration** | A numbered, one-way change to the database's tables. |
| **Minor unit** | The smallest piece of a currency: paise for rupees, cents for dollars. `25000` paise = INR 250.00. |
| **Outbox** | Write the "tell the client" event in the same database transaction as the change, then deliver it later. Nothing is lost if the server stops in between. |
| **Provider** | A company we use for a service, such as a card payment provider. |
| **Rate limit** | A cap on requests per minute. |
| **Rust: `Result`, `?`** | `Result` is "worked or failed with a reason". `?` means "if it failed, stop and pass the failure up". |
| **Sandbox** | The pretend world used for testing. |
| **Struct / class** | A record with named fields. |
| **TOTP** | The 6-digit code that changes every 30 seconds, made from a shared secret and the time. |
| **Trait** | "Anything that can do these jobs." The `Rail` trait is what every bank connection must provide. |
| **Transaction (database)** | A group of changes that all happen or none do. |
| **Webhook** | We call the client's web address to tell them something happened. We sign the call. |
| **Widget** | A piece of a Flutter screen. |
