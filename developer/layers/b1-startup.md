# Layer 1: Start-up (`main.rs`)

*Backend, layer 1 of 8. Generated numbers were measured on 2026-12-02.*

## In one sentence
The start-up layer turns **settings** into a **running server**, and **refuses to start** if anything important is wrong.

## An everyday picture
Opening a bank branch in the morning: unlock the doors (listen on a port), check the vault is intact (verify the ledger), switch on the lights you were told to (optional features like UPI and cards), and put staff at their posts (background jobs). If the vault is damaged, the branch does **not** open.

## Ramu, Somu and Hari
Every morning Hari opens the branch. Before he unlocks the door he checks the vault: if even one page of the ledger has been tampered with, he does not open at all. Ramu never sees this, but it is the reason he can trust the app with his money.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 9 and 10.*

## Where it sits
![Where it sits](../../diagrams/layer-b1-startup-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Env["Settings: environment variables<br/>or secret files"] --> Main["main.rs"]
  Main --> DB[("PostgreSQL: connect + apply migrations")]
  Main --> Verify["Verify the ledger (hash chain)"]
  Main --> Build["Build the tools: Bank, Auth, Payments, Cards, Platform"]
  Main --> Worker["Start background jobs"]
  Main --> Serve["Listen and serve (layer 2 takes over)"]
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 1 |
| Lines in total | 373 |
| Lines of real code | 273 |
| Lines of comments (explanations) | 70 |
| Functions | 11 |
| Functions that wait (`async`) | 5 |
| Decisions: `if` | 9 |
| Decisions: `match` blocks, with their branches | 7, 19 branches |
| Loops (`for` + `while` + `loop`) | 0 |
| Hidden loops (`.map`, `.filter`, ...) | 14 |
| Types you can create | 0 |
| Database questions (`sqlx::query`) | 2 |
| Automated tests | 0 |
| Deepest `{ }` nesting in any file | 4 |
| Longest functions | `main` (147 lines); `shutdown_signal` (22 lines); `rotate_secrets_command` (17 lines) |

## The file
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `src/main.rs` | 373 | 11 | 9 | 0 | 0 | Entry point. Reads settings from environment variables, connects to |

## What happens, in order
This is the whole job of `main()`, step by step (the function is about 130 lines long; the longest in the backend and worth reading once, top to bottom):

1. **Special commands.** `bank_backend verify` runs a read-only integrity check of the ledger and exits (used by the restore drill). `bank_backend healthcheck` exits 0 if the local server answers (used by Docker). Anything else unknown stops with a message.
2. **Logging.** Plain text, or JSON if `LOG_FORMAT=json` (for log collectors).
3. **Connect to PostgreSQL** with at most 10 connections and two safety timeouts set on **every** connection:
   ```rust
   sqlx::query("SET statement_timeout = '15s'")                 // a runaway query cannot hold locks forever
   sqlx::query("SET idle_in_transaction_session_timeout = '30s'") // a forgotten transaction cannot either
   ```
4. **Apply the migrations** (`sqlx::migrate!().run(&pool)`): the numbered SQL files in `migrations/` run in order, exactly once each.
5. **Build the core tools:** `Bank` (the cashier), `Auth` (sign-in), `Metrics`.
6. **Verify the ledger.** If the hash chain fails its own check the program **refuses to start**, unless `ALLOW_INVALID_CHAIN=true` (for forensic work only, never production).
7. **Optional features, each only if configured:** UPI (`UPI_VPA`), cards (three Razorpay settings together), the client platform (`PLATFORM_MASTER_KEY`, which also turns on webhook delivery).
8. **Start the background jobs** (`worker::spawn`, layer 8).
9. **Assemble `AppState`:** one object holding all of the above, shared by every request handler.
10. **Listen** on `BIND:PORT` and serve until asked to stop. A stop signal (Ctrl-C, or SIGTERM from Docker) lets requests in flight finish first (*graceful shutdown*).

## The settings
| Setting | Meaning | Default |
|---|---|---|
| `DATABASE_URL` | PostgreSQL address | **required** |
| `BIND`, `PORT` | where to listen | `127.0.0.1`, `8080` |
| `LOG_FORMAT` | `json` for log collectors | text |
| `ADMIN_TOKEN` | operator token (32+ chars) | admin endpoints **off** |
| `CONFIRMATION_SECRET` | shared secret for UPI confirmations (32+ chars) | confirmations **off** |
| `PLATFORM_MASTER_KEY` | turns on the client API and derives webhook secrets (32+ chars) | client platform **off** |
| `UPI_VPA`, `UPI_NAME` | merchant UPI address and name | UPI **off** |
| `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET` | card payments (all three) | cards **off** |
| `CORS_ALLOWED_ORIGINS` | websites allowed to call the API from a browser | none |
| `TRUST_PROXY` | read the client address from `X-Forwarded-For` (only behind your own proxy) | off |
| `ANCHOR_INTERVAL_SECS` | how often to anchor and re-verify the ledger | `3600` |
| `AUTO_RECOVERY`, `RECOVERY_INTERVAL_SECS` | collect owed money automatically | off, `300` |
| `SECRET_ENCRYPTION_KEY_PREVIOUS` | older key(s), comma-separated, kept only to unlock during a rotation | none |
| `SECRET_ENCRYPTION_KEY` | 64 hex characters: locks two-factor secrets in the database | stored as plain text (the server warns) |
| `NOTIFY_URL`, `NOTIFY_TOKEN` | where password-reset messages are POSTed (your email/SMS gateway) and its bearer token | messages are only written to the server log (development only; the server warns) |
| `ALLOW_HTTP_WEBHOOKS` | **development only**: allow http and private addresses | off |
| `ALLOW_INVALID_CHAIN` | start despite a failed ledger check | off |

**Any secret can live in a file instead:** set `NAME_FILE=/run/secrets/name` (Docker and Kubernetes secrets) and it never sits in the environment.

## Safety choices you will see here
- **Weak secrets are refused.** `secret()` stops the program if a secret is shorter than 32 characters.
- **Optional means off.** A feature that is not configured simply does not exist (its endpoints answer "not configured"), rather than running half-configured.
- **Fail early, loudly.** Bad configuration calls `fail(...)`, which prints a clear sentence and exits with code 1, before the server accepts a single request.

## What can go wrong
Start-up failures are printed as one sentence and the program exits; they never reach customers. Typical ones: `DATABASE_URL is required`, `could not connect to the database`, `database migration failed`, `the ledger failed verification; refusing to start`, `... must be at least 32 characters`.
*This layer does not raise named failures itself.*

## Database tables
*This layer does not read or change database tables.*

## Tests
*The tests that cover this layer live in other files (see the neighbouring layers).*

Start-up is exercised indirectly: every other test builds the same objects. The Docker health check (`healthcheck`) and the restore drill (`verify`) cover the two special commands.

## How to change it
**Add a setting:** read it with `env("NAME")` (or `secret("NAME")` for a secret, `flag(...)` for yes/no, `seconds(...)` for a time), put it into `AppState` (`routes/mod.rs`) if handlers need it, and document it in the header comment of `main.rs` and in the table above.
**Add a feature that is optional:** follow the UPI pattern: build the object only if its setting exists, store `Option<...>` in `AppState`, and make its handlers answer "not configured" when it is `None`.

## Common mistakes
- Putting a secret directly in `docker-compose.yml`. Use Docker secrets (`NAME_FILE`).
- Setting `ALLOW_HTTP_WEBHOOKS` outside development: it lets webhooks go to private addresses.
- Forgetting that `main()` runs the migrations: a bad migration stops the whole server from starting (which is the safe behaviour).

**Next:** [Layer 2: HTTP reception desk](b2-http.md)
