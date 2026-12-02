# 10. Architecture in pictures (Mermaid diagrams)

Every diagram below is a [Mermaid](https://mermaid.js.org) diagram written as text. **GitHub draws it for you** when you open this page.
Each one comes with a plain-words caption. The table diagram (how the database tables connect) is in the [database guide](06-database-guide.md), made from the migrations so it never goes stale.

> **Three versions of every picture.** (1) the **PNG image** shown below, which displays everywhere; (2) the **Mermaid source** folded under each image, which GitHub also draws; (3) a **LaTeX (TikZ) version** for papers and print: [`latex/architecture.pdf`](../latex/architecture.pdf) with its source in [`latex/`](../latex/). The LaTeX book has one more picture, the table relationships (see the [database guide](06-database-guide.md) for the same picture as Mermaid).

Contents: 1 System context, 2 Deployment, 3 Request pipeline, 4 A transfer, 5 Sign-in with two-factor, 6 A payout through a rail, 7 Payout life cycle, 8 Webhook outbox, 9 Test and live worlds, 10 The hash chain, 11 Background jobs, 12 Inside the Flutter app.

---

## 1. System context: who talks to what
![1. System context: who talks to what](../diagrams/10-architecture-diagrams-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  Cust["Customer<br/>(phone, tablet, computer, web)"]
  Dev["Company developer<br/>(their own server)"]
  Staff["Bank staff<br/>(office or VPN)"]
  App["bank-app<br/>Flutter"]
  SDK["bank-sdks<br/>Python / JS / Dart"]
  Cons["Web consoles<br/>/dashboard and /portal"]
  API["bank-platform<br/>Rust service"]
  DB[("PostgreSQL")]
  Rails["Rails<br/>UPI / IMPS / NEFT / RTGS"]
  Banks["Partner banks<br/>(none connected yet)"]
  Cards["Card provider<br/>(checkout and webhooks)"]
  Cust --> App
  Dev --> SDK
  Staff --> Cons
  App -->|"HTTPS + JSON"| API
  SDK -->|"HTTPS + JSON, API key"| API
  Cons -->|"HTTPS + JSON, token or key"| API
  API --> DB
  API --> Rails
  Rails -.->|"only a simulator today"| Banks
  Cards -->|"signed webhooks"| API
  API -->|"signed webhooks"| Dev
```

</details>
**In words:** three kinds of people reach the same Rust service. Only the service decides anything about money and only it talks to the database. It calls banks through "rails"; today a pretend bank answers. The service also calls company servers back with **signed webhooks**.

---

## 2. Deployment: what runs on the server (`docker-compose.yml`)
![2. Deployment: what runs on the server (docker-compose.yml)](../diagrams/10-architecture-diagrams-02.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Internet["Internet"] --> Caddy["caddy<br/>HTTPS front door, auto certificate,<br/>hides admin paths from outsiders"]
  Caddy --> App["app<br/>the Rust service"]
  App --> DB[("db<br/>PostgreSQL")]
  subgraph ops ["Optional: docker compose --profile ops"]
    Prom["prometheus<br/>collects metrics"]
    Alert["alertmanager<br/>sends alerts"]
    Graf["grafana<br/>dashboards"]
    Back["backup<br/>regular database backups"]
  end
  Prom -->|"scrapes /metrics"| App
  Prom --> Alert
  Graf --> Prom
  Back --> DB
```

</details>
**In words:** `caddy` is the only thing the internet can touch. It answers `/admin/*`, `/dashboard`, `/metrics` and the ledger paths **only** for your office or VPN addresses; everyone else gets a plain 404. Secrets reach the containers as Docker secrets, not environment text.

---

## 3. The request pipeline: what happens to every request
![3. The request pipeline: what happens to every request](../diagrams/10-architecture-diagrams-03.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  R["Request arrives"] --> C1["CORS<br/>is this website allowed?"]
  C1 --> C2["Observe<br/>count it for metrics"]
  C2 --> C3["Rate limit<br/>too many per minute?"]
  C3 --> C4["Body limit<br/>bigger than 1 MB? refuse"]
  C4 --> H["Handler<br/>who is calling? one rule, one answer"]
  H --> S["Safety headers<br/>added to the reply"]
  S --> Resp["Response"]
  H -.->|"a BankError"| E["errors.rs<br/>status + a sentence"]
  E --> S
```

</details>
**In words:** these wrappers live in `routes/middleware.rs` and `routes/mod.rs`. Every endpoint gets them without repeating code. Failures become a status code and a plain sentence in one place (`errors.rs`).

---

## 4. A transfer, step by step
![4. A transfer, step by step](../diagrams/10-architecture-diagrams-04.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant App as Customer app
  participant R as routes/accounts.rs
  participant Sec as auth.rs and security.rs
  participant Bank as bank.rs (the cashier)
  participant Ctl as controls.rs
  participant DB as PostgreSQL
  App->>R: POST /transfers (amount, key, MPIN)
  R->>Sec: who is this? is the MPIN right?
  Sec-->>R: yes (or a named failure)
  R->>Bank: transfer(user, from, to, amount, key)
  Bank->>DB: BEGIN (one all-or-nothing transaction)
  Bank->>DB: seen this key before?
  DB-->>Bank: no
  Bank->>DB: lock both accounts, in a fixed order
  Bank->>Ctl: frozen? limit? KYC cap? enough money?
  Ctl-->>Bank: allowed
  Bank->>DB: change both balances, write ledger blocks, save the receipt
  Bank->>DB: COMMIT
  Bank-->>R: receipt
  R-->>App: 200 and JSON
  Note over App,DB: A failure at any step rolls everything back. Nothing changes.
```

</details>
**In words:** the same key twice returns the *first* receipt (step 5 finds it), so a retry never moves money twice.

---

## 5. Sign-in with two-factor
![5. Sign-in with two-factor](../diagrams/10-architecture-diagrams-05.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant App as Customer app
  participant R as routes/auth.rs
  participant A as auth.rs
  participant S as security.rs
  participant DB as PostgreSQL
  App->>R: POST /auth/login (email, password)
  R->>A: login_step
  A->>DB: find the person, check the Argon2 password hash
  A->>DB: is two-factor on?
  alt two-factor is off
    A->>DB: create a session (only its fingerprint is stored)
    A-->>App: session token
  else two-factor is on
    A->>DB: create a 5-minute challenge ticket
    A-->>App: mfa_required and a ticket (no session yet)
    App->>R: POST /auth/login/2fa (ticket, 6-digit code)
    R->>S: login_two_factor
    S->>DB: code valid for this 30-second step, and newer than the last one used?
    alt code is right
      S->>DB: delete the ticket, create a session
      S-->>App: session token
    else wrong (5 times kills the ticket)
      S-->>App: wrong or expired code
    end
  end
```

</details>
**In words:** a right password alone never gives a session when two-factor is on. Each code works **once** (the database remembers the last accepted step), and a recovery code works instead of a code, once.

---

## 6. A payout through a rail
![6. A payout through a rail](../diagrams/10-architecture-diagrams-06.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Co as Company server
  participant API as tenant/payouts.rs
  participant DB as PostgreSQL
  participant Rail as Rail adapter (or the simulator)
  participant Hook as webhooks.rs
  Co->>API: POST /v1/payouts (Idempotency-Key)
  API->>DB: BEGIN. take the money out, save payout as pending, queue payout.created, COMMIT
  API->>Rail: submit_payout
  alt Settled
    Rail-->>API: settled and a reference
    API->>DB: status settled, queue payout.settled
  else Accepted
    Rail-->>API: accepted
    API->>DB: status processing
    Rail-->>API: later: callback (signature checked)
    API->>DB: settled or failed
  else Rejected
    Rail-->>API: refused
    API->>DB: give the money back, status failed, queue payout.failed
  else Unavailable (no clear answer)
    Rail-->>API: no answer
    API->>DB: keep the money held, status review, queue payout.review
  end
  Hook->>Co: signed webhook (retried until answered)
```

</details>
**In words:** money is taken **first**, so a company can never overspend. If the bank gives no clear answer the money stays held, because giving it back might mean paying twice.

---

## 7. Payout life cycle
![7. Payout life cycle](../diagrams/10-architecture-diagrams-07.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
stateDiagram-v2
  [*] --> pending: money held, request saved
  pending --> settled: rail says it arrived
  pending --> processing: rail accepted, answer later
  pending --> failed: rail refused (money returns)
  pending --> review: no clear answer (money stays held)
  processing --> settled: callback or sandbox settle
  processing --> failed: callback or sandbox fail
  review --> settled: staff confirm it went through
  review --> failed: staff confirm it did not (money returns)
  settled --> [*]
  failed --> [*]
```

</details>
**In words:** only these five states exist (the database refuses any other). **Review** is the only state a human must resolve.

---

## 8. The webhook outbox: why no event is ever lost
![8. The webhook outbox: why no event is ever lost](../diagrams/10-architecture-diagrams-08.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  Change["A change happens<br/>(a payout settles)"] --> Tx["Same database transaction"]
  Tx --> Row1["update the payout row"]
  Tx --> Row2["insert a webhook_events row<br/>status pending"]
  Row2 --> Worker["worker.rs<br/>every 5 seconds"]
  Worker --> Send["POST to the company with X-Bank-Signature"]
  Send -->|"2xx"| Done["delivered"]
  Send -->|"no answer or error"| Retry["retry later with growing delay"]
  Retry --> Worker
  Retry -->|"gave up after many tries"| Failed["failed (the company can read it with GET /v1/events)"]
```

</details>
**In words:** the event is written in the **same** transaction as the change, so either both exist or neither does. If the server stops before sending, the queued row is still there and gets sent later.

---

## 9. Test world and live world
![9. Test world and live world](../diagrams/10-architecture-diagrams-09.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  KT["Test key bk_test_..."] --> Scope1["scoped to: this company AND test mode"]
  KL["Live key bk_live_..."] --> Scope2["scoped to: this company AND live mode"]
  Scope1 --> Sim["Rails: the simulator<br/>fake money, answers on demand"]
  Scope2 --> Live["Rails: real bank adapters<br/>none registered yet, so live refuses and moves nothing"]
  Scope1 -. "never visible to" .- Scope2
```

</details>
**In words:** every lookup is limited to (company, mode). A test customer cannot be seen with a live key, and test money exists only in the sandbox, so a mistake in testing cannot touch real money.

---

## 10. The hash chain (the tamper-evident ledger)
![10. The hash chain (the tamper-evident ledger)](../diagrams/10-architecture-diagrams-10.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  G["Block 0<br/>genesis"] --> B1["Block 1<br/>hash of (prev + data)"]
  B1 --> B2["Block 2<br/>hash of (prev + data)"]
  B2 --> B3["Block 3<br/>..."]
  B3 -.->|"every hour"| An["Anchor: head hash recorded"]
  An -.->|"copied OUTSIDE the bank"| Pub["Public copy<br/>auditors, partners"]
```

</details>
**In words:** every transaction becomes a block that contains the fingerprint of the block before it. Change an old block and every later fingerprint stops matching. The database also refuses to edit or delete blocks. Anchors let outsiders keep fingerprints, so even someone with full database access cannot rewrite history unnoticed.

---

## 11. Background jobs (`worker.rs`)
![11. Background jobs (worker.rs)](../diagrams/10-architecture-diagrams-11.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  W["Worker (always running)"]
  W -->|"every 5 s"| J1["deliver queued webhooks"]
  W -->|"every 60 s"| J2["close UPI collect requests nobody answered"]
  W -->|"every hour (setting)"| J3["record an anchor and verify the whole chain"]
  W -->|"only if AUTO_RECOVERY=true"| J4["collect owed money from balances"]
  J3 -->|"broken chain"| Red["/ready turns red, metric bank_chain_valid = 0, error logged"]
```

</details>

---

## 12. Inside the Flutter app
![12. Inside the Flutter app](../diagrams/10-architecture-diagrams-12.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Main["main.dart<br/>sign-in, Home, or lock screen?"]
  Main --> Login["login_screen"]
  Main --> Lock["security/lock_screen"]
  Main --> Shell["home_shell<br/>menu + pages"]
  Shell --> Home["dashboard_page"]
  Shell --> Send["send_money_page"]
  Shell --> Add["add_money_page"]
  Shell --> Set["settings_page + SecurityCard"]
  Home --> State
  Send --> State
  Add --> State
  Set --> State
  Login --> State
  Lock --> State
  State["AppState<br/>(provider: tells screens to redraw)"] --> Api["BankApi<br/>HTTP calls, errors to sentences"]
  Api --> Server["bank-platform"]
  State --> Store["secure storage<br/>session token"]
  Theme["Aurora theme<br/>light and dark"] --- Shell
```

</details>
**In words:** screens never call the server directly. They go through `AppState`, which calls `BankApi`. The session token lives in secure storage, and the lock screen sits in front of everything when an MPIN is set.

---

## 13. Forgot password
![13. Forgot password](../diagrams/10-architecture-diagrams-13.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant App as Customer app
  participant R as routes/auth.rs
  participant Rs as reset.rs
  participant DB as PostgreSQL
  participant N as notify.rs
  participant G as Message gateway (NOTIFY_URL)
  App->>R: POST /auth/password-reset/request (email)
  R->>Rs: request_password_reset
  Rs->>DB: find the person, save a hash of a fresh 6-digit code (replaces the old one)
  Rs-->>R: the code, or nothing (unknown email, or asked within 60 s)
  R->>N: send the code
  N->>G: POST channel, to, subject, text
  R-->>App: 202 (the same answer either way)
  App->>R: POST /auth/password-reset/confirm (email, code, new password)
  R->>Rs: confirm_password_reset
  Rs->>DB: check code (10 minutes, 5 tries), then ONE transaction
  Rs->>DB: new password hash, delete the code, end all sessions
  R-->>App: 204. Sign in again. Two-factor and MPIN are unchanged.
```

</details>
**In words:** the same answer whether or not the email exists, a code that dies after 10 minutes or 5 wrong tries, and a successful reset signs the person out everywhere.

---

## Not drawn here (on purpose)
- Every endpoint: the [API cheat sheet](09-api-cheatsheet.md).
- Every table and how they connect: the [database guide](06-database-guide.md).
- Real bank connections: none exist yet, so there is nothing real to draw behind the dotted line in diagram 1.
