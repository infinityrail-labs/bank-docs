# Layer 4: Security and records (`auth.rs`, `security.rs`, `reset.rs`, `notify.rs`, `ratelimit.rs`, `audit.rs`)

*Backend, layer 4 of 8. Generated numbers were measured on 2026-12-02.*

## In one sentence
This layer decides **who you are** (passwords, sessions, one-time codes, the MPIN), **slows down guessers** (limits and lockouts), and keeps a **permanent record** of what staff do.

## An everyday picture
The security guard and the logbook. The guard checks your ID (password), may ask for a second proof (a code from your phone), and for big payments asks for your secret PIN (the MPIN). If Ramu forgets his password, the guard emails him a short-lived code. If someone keeps guessing, the guard stops letting them try. Every staff action is written in a logbook **before** the staff member acts, in ink: the logbook cannot be edited.

## Ramu, Somu and Hari
The guard asks Ramu for his password, then (if Ramu turned it on) for a 6-digit code from his phone, and for his secret PIN before a payment. If someone keeps guessing, the guard stops letting them try. Hari's every action is written in a logbook that nobody can edit, before he acts.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 1, 4, 6 and 11.*

## Where it sits
![Where it sits](../../diagrams/layer-b4-security-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  H["Layer 2 handlers"] --> A["auth.rs: register, login, sessions"]
  H --> S["security.rs: two-factor, recovery codes, MPIN"]
  H --> RS["reset.rs: forgot-password codes"]
  H --> N["notify.rs: sends the email or SMS"]
  H --> R["ratelimit.rs: requests per minute"]
  H --> AU["audit.rs: staff actions, written first"]
  A --> DB[("users, auth_sessions")]
  S --> DB2[("users, recovery_codes, mfa_challenges")]
  RS --> DB4[("password_resets")]
  AU --> DB3[("admin_audit (append-only)")]
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 6 |
| Lines in total | 1,698 |
| Lines of real code | 1,397 |
| Lines of comments (explanations) | 134 |
| Functions | 56 |
| Functions that wait (`async`) | 26 |
| Decisions: `if` | 39 |
| Decisions: `match` blocks, with their branches | 12, 30 branches |
| Loops (`for` + `while` + `loop`) | 6 |
| Hidden loops (`.map`, `.filter`, ...) | 18 |
| Types you can create | 9 |
| Database questions (`sqlx::query`) | 49 |
| Automated tests | 36 |
| Deepest `{ }` nesting in any file | 5 |
| Longest functions | `confirm_password_reset` (53 lines); `verify_mpin` (34 lines); `login_step` (33 lines) |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `src/audit.rs` | 95 | 3 | 0 | 1 | 2 | The audit log: a permanent record of everything an administrator does. |
| `src/auth.rs` | 393 | 19 | 7 | 0 | 11 | Customer login: register, log in, check a token, log out. |
| `src/notify.rs` | 54 | 3 | 2 | 0 | 0 | Sending a message to a person (an email or an SMS) without this program knowing which company delivers it. |
| `src/ratelimit.rs` | 103 | 3 | 5 | 0 | 4 | A simple per-client request limiter: "at most N requests per minute per bucket". |
| `src/reset.rs` | 214 | 4 | 4 | 0 | 5 | Forgot-password, in plain words. |
| `src/security.rs` | 839 | 24 | 21 | 5 | 14 | Extra sign-in and payment safety for customers: two-factor codes and the MPIN. |

## Passwords and sessions (`auth.rs`)
- **Passwords** are never stored. Only an **Argon2id** hash is (a deliberately slow scramble: guessing billions per second is impossible even for someone who steals the database). Length rule: 12 to 128 characters (`WeakPassword` otherwise).
- **Sessions:** logging in creates a random 256-bit token (from the operating system's random source). The server stores only its **SHA-256 fingerprint**, so a stolen database cannot be used to log in. A session lasts 12 hours (`SESSION_SECS`).
- **Guessing is slowed down:** 5 wrong passwords for one email within 15 minutes locks that email for the rest of the window (`TooManyAttempts`, even for the right password).
- **No user enumeration:** an unknown email still runs a full password check against a dummy hash, so it takes as long as a wrong password. Nobody can tell "no such email" from "wrong password" by timing, and both answer the same words: "wrong email or password".
- Password hashing is slow on purpose, so it runs in `spawn_blocking`, off the main thread, to keep the server responsive.

`login_step` has the exact order of events (the plain-words list above it matches the code):
1. Locked out? Refuse.
2. Look the person up; verify the password (or the dummy hash).
3. Wrong: count the failure, answer `InvalidCredentials`.
4. Right and two-factor **on**: create a 5-minute challenge and answer "a code is needed" (**no session yet**).
5. Right and two-factor **off**: create the session.

## Two-factor and the MPIN (`security.rs`)
| Feature | How it works | Limits |
|---|---|---|
| **Two-factor (TOTP, RFC 6238)** | A secret (20 random bytes, shown as base32 and as an `otpauth://` link) goes into an authenticator app. The code is the first 6 digits of an HMAC-SHA1 of the current 30-second step. The server accepts the previous, current or next step (clock drift). | Each step's code works **once**: the database remembers `totp_last_step`. The pending ticket lives 5 minutes and dies after 5 wrong codes. |
| **Recovery codes** | Ten random codes, shown once, stored only as SHA-256 hashes; each works once instead of a code. | Cleared when two-factor is turned off. |
| **MPIN** | 6 digits, stored as an Argon2id hash. Obvious ones (`123456`, `000000`, `121212`, ascending or descending runs) are refused. Required for transfers and withdrawals once set. | 5 wrong tries lock it for 30 minutes. The count and the lock time are in the **database**, so restarting the server does not reset them. |
| **Sign out everywhere** | Deletes every session of the customer. | - |

*How the code is checked* (in `check_second_factor`): a TOTP match must also be **newer** than the last accepted step (`UPDATE ... WHERE totp_last_step < $2` must change exactly one row), otherwise it is refused. A recovery code works only if marking it used (`UPDATE ... WHERE used_at IS NULL`) changes exactly one row. That "exactly one row" trick is what makes each code single-use even if two requests arrive at the same instant.

## Forgot password (`reset.rs`, `notify.rs`)
| Step | What happens | Limits |
|---|---|---|
| **Ask** (`request_password_reset`) | Ramu sends his email. If an account exists, a random **6-digit code** is made and only its SHA-256 hash (mixed with his user id) is saved in `password_resets`. The code is handed to `notify.rs`, which sends it to the message gateway. | One row per person: asking again **replaces** the code. Asking again within **60 seconds** is quietly ignored (no email flood). |
| **Always the same answer** | The endpoint answers `202 Accepted` whether or not the email has an account, so nobody can use it to find out who is a customer. | Part of the `auth` rate-limit bucket: 10 per minute per address. |
| **Confirm** (`confirm_password_reset`) | Ramu sends email, code and a new password (12 to 128 characters, checked **first**, so a weak password does not spend the code). A matching, unexpired code changes the password hash. | Code lives **10 minutes**. **5 wrong tries** burn it; even the right code then fails. |
| **After a success** | In one database transaction: new password saved, the reset row deleted, **every session ended**, any pending two-factor challenge deleted. | Two-factor and the MPIN are **untouched**: a reset can never switch off a second lock. |

`notify.rs` is the only place that talks to the outside world for messages. With `NOTIFY_URL` set it POSTs `{"channel","to","subject","text"}` (and an optional bearer token) and treats any 2xx as sent; failures are logged, never shown to the caller. With no `NOTIFY_URL` it writes the message, **including the code**, to the server log: fine on a laptop, never in production (the server warns at start-up).

**Honest limits** (also in `docs/CUSTOMER_SECURITY.md`): a 6-digit PIN is weak on its own; the lockout is what protects it. A 6-digit reset code is guessable in principle, which is why it dies after 5 tries and 10 minutes. TOTP secrets are locked with AES-256-GCM only when `SECRET_ENCRYPTION_KEY` is set (`secretbox.rs`; plain text otherwise), with an application-held key (rotatable, but not hardware-protected). No real email or SMS company is connected: you must provide the gateway behind `NOTIFY_URL`. SMS codes and biometric unlock are **not built**.

## Locking secrets in the database (`secretbox.rs`)
Two-factor secrets are small and valuable: whoever has one can make the person's codes. With `SECRET_ENCRYPTION_KEY` set, each secret is locked with **AES-256-GCM** before it is saved: a fresh random nonce every time, and the user's id mixed in so a locked secret copied into another person's row refuses to open. Stored text looks like `enc1:...` (the `1` lets the method change later). Old plain secrets still work and are locked the next time they are used, so turning the key on locks nobody out. **Rotation:** the stored text is `enc2:<key id>:...`, where the id (a fingerprint of the key) says which key locked it. Put the new key in `SECRET_ENCRYPTION_KEY` and keep the old one in `SECRET_ENCRYPTION_KEY_PREVIOUS`: old secrets still open and are re-locked on use, and `bank_backend rotate-secrets` re-locks the rest and says how many it could not open. Only when that says `failed: 0` may the old key go. If a locked secret cannot be opened (no key, wrong key, damaged), the answer is an **internal error**, never a guess. **Keep the key away from the database backups.** A leaked key plus a leaked database makes the secrets readable, and a lost key means people set two-factor up again.

## Rate limiting (`ratelimit.rs`)
A tiny in-memory counter: for each (caller, bucket) it counts requests in the current 60-second window and answers "wait N seconds" when the limit is reached. Memory is bounded (at most 50,000 tracked pairs; old ones are dropped). It is **per server process**: if you run several copies behind a load balancer, limit at the proxy as well. The buckets and numbers are in [layer 2](b2-http.md).

## The audit log (`audit.rs`)
Three rules, all visible in the code:
1. **Written before the action.** `audited(...)` is called first; if writing the entry fails, the action does not happen.
2. **Append-only.** The `admin_audit` table refuses `UPDATE` and `DELETE` (a database trigger), so history cannot be edited.
3. **No secrets, and a name.** For the owner's `ADMIN_TOKEN` the "who" is `admin:` plus the first 8 hex characters of the token's SHA-256 (enough to tell tokens apart after a rotation, useless to an attacker). For a named operator it is `operator:<name>:<first 8 of their id>`, so the log says WHO acted.

## Operators and roles (`operators.rs`, `routes/caller.rs`)
Hari used to share one key to the whole back office. Now each clerk can have their own key (`op_` + 64 hex characters, shown once, stored only as a SHA-256 hash) and one of four roles:

| Role | May |
|---|---|
| `viewer` | look: overview, review queue, audit log, ledger check, clients, rails, metrics |
| `support` | viewer, plus freeze and unfreeze accounts |
| `finance` | viewer, plus money decisions: card refunds, review resolutions, receivables, disputes, settlements |
| `admin` | everything: clients and keys, deposits, exchange rates, rails routes, and managing operators |

`admin(&state, &headers, Need::X).await?` is the one gate every admin endpoint goes through (35 of them, each classified). The owner `ADMIN_TOKEN` always counts as `admin`. A real operator token with too weak a role gets **403**; an unknown or switched-off token gets **401**. Switching an operator off (`POST /admin/operators/{id}/disable`) works on their very next request. **Honest limits:** no two-person approval (one `finance` operator can approve a refund alone), and operator tokens are long-lived bearer tokens without a second factor.

## The types to know
**`src/audit.rs`**

- `struct AuditEntry`

**`src/auth.rs`**

- `struct User`
- `enum LoginOutcome`: What a correct password leads to: a session, or (when two-factor is on) a short-lived challenge.
- `struct LoginResult`
- `struct Auth`

**`src/notify.rs`**

- `struct Notifier`

**`src/ratelimit.rs`**

- `struct RateLimiter`

**`src/security.rs`**

- `struct TwoFactorSetup`
- `struct SecurityStatus`


## Public functions
**`src/audit.rs`**

- `fn actor_for(token: &str) -> String`: Who is acting.
- `async fn record(pool: &PgPool, actor: &str, action: &str, target: &str, detail: serde_json::Value) -> Result<(), BankError>`
- `async fn recent(pool: &PgPool, limit: i64) -> Result<Vec<AuditEntry>, BankError>`: The newest entries first.

**`src/auth.rs`**

- `fn new(pool: PgPool) -> Result<Auth, BankError>`
- `fn with_secret_box(mut self, secrets: crate::secretbox::SecretBox) -> Auth`: Turn on locking of two-factor secrets (see `secretbox.rs`).
- `async fn register(&self, email: &str, password: &str, now: u64) -> Result<User, BankError>`
- `async fn login(&self, email: &str, password: &str, now: u64) -> Result<LoginResult, BankError>`: Password login for people without two-factor.
- `async fn login_step(&self, email: &str, password: &str, now: u64) -> Result<LoginOutcome, BankError>`: Check the password.
- `async fn start_session(&self, user_id: Uuid, now: u64) -> Result<LoginResult, BankError>`
- `async fn logout_all(&self, user_id: Uuid) -> Result<(), BankError>`: Sign out everywhere: every session of this person ends.
- `async fn authenticate(&self, token: &str, now: u64) -> Result<Uuid, BankError>`: Who does this token belong to?
- `async fn logout(&self, token: &str) -> Result<(), BankError>`
- `async fn user(&self, id: Uuid) -> Result<User, BankError>`
- `fn clear_failures(&self, email: &str)`
- `fn normalize_email(email: &str) -> Result<String, BankError>`
- `fn hash_password(password: &str) -> Result<String, BankError>`
- `fn verify_password(password: &str, hash: &str) -> bool`
- `fn new_token() -> String`: 256 random bits from the operating system, as hex.
- `fn token_hash(token: &str) -> String`

**`src/notify.rs`**

- `fn new(url: Option<String>, token: Option<String>) -> Notifier`
- `fn is_configured(&self) -> bool`: True when messages really leave the server.
- `async fn send(&self, channel: &str, to: &str, subject: &str, text: &str)`: Send one message.

**`src/ratelimit.rs`**

- `fn new() -> RateLimiter`
- `fn check(&self, client: &str, bucket: &'static str, max: u32, now: u64) -> Result<(), u64>`: Count one request.
- `fn bucket_for(path: &str) -> Option<(&'static str, u32)>`: Which bucket a path belongs to, and how many requests per minute it allows.

**`src/reset.rs`**

- `async fn request_password_reset(&self, email: &str, now: u64) -> Result<Option<(String, String)>, BankError>`: Start a reset.
- `async fn confirm_password_reset(&self, email: &str, code: &str, new_password: &str, now: u64) -> Result<(), BankError>`: Finish a reset with the emailed code and a new password.

**`src/security.rs`**

- `fn base32_encode(bytes: &[u8]) -> String`
- `fn base32_decode(text: &str) -> Option<Vec<u8>>`
- `fn totp_code(secret: &[u8], step: u64, digits: u32) -> String`: The code for one 30-second step.
- `fn match_step(secret: &[u8], code: &str, now: u64) -> Option<u64>`: Which step (if any) a typed code matches, allowing one step either side for clock drift.
- `fn mpin_is_acceptable(mpin: &str) -> bool`: 6 digits, and not an easy guess.
- `async fn security_status(&self, user_id: Uuid) -> Result<SecurityStatus, BankError>`
- `async fn rotate_two_factor_secrets(&self) -> Result<(u64, u64, u64), BankError>`: Re-lock EVERY two-factor secret with the current key (used by `bank_backend rotate-secrets`).
- `async fn two_factor_setup(&self, user_id: Uuid) -> Result<TwoFactorSetup, BankError>`: Step 1: make a secret.
- `async fn two_factor_enable(&self, user_id: Uuid, code: &str, now: u64) -> Result<Vec<String>, BankError>`: Step 2: prove the app works by typing a code.
- `async fn two_factor_disable(&self, user_id: Uuid, password: &str, code: &str, now: u64) -> Result<(), BankError>`: Turning it off needs the password AND a current code (or a recovery code).
- `async fn start_challenge(&self, user_id: Uuid, now: u64) -> Result<LoginOutcome, BankError>`
- `async fn login_two_factor(&self, mfa_token: &str, code: &str, now: u64) -> Result<LoginResult, BankError>`: Finish a sign-in that needed a code.
- `async fn set_mpin(&self, user_id: Uuid, password: &str, mpin: &str) -> Result<(), BankError>`: Set or change the MPIN.
- `async fn verify_mpin(&self, user_id: Uuid, mpin: &str, now: u64) -> Result<(), BankError>`: Check an MPIN, counting wrong tries.
- `async fn require_mpin(&self, user_id: Uuid, mpin: Option<&str>, now: u64) -> Result<(), BankError>`: For actions that move money: fine if no MPIN is set, otherwise the right one must be sent.


## Everything that can go wrong in this layer
| Failure | What the person reads | HTTP | Raised how often, in which files |
|---|---|---:|---|
| `Internal` | internal error | 500 | 12: `auth.rs`, `reset.rs`, `security.rs` |
| `Unauthenticated` | login required | 401 | 8: `auth.rs`, `security.rs` |
| `InvalidCode` | wrong or expired code | 401 | 8: `reset.rs`, `security.rs` |
| `InvalidCredentials` | wrong email or password | 401 | 3: `auth.rs`, `security.rs` |
| `TooManyAttempts` | too many failed attempts, try again later | 429 | 3: `auth.rs`, `security.rs` |
| `WeakPassword` | password must be 12 to 128 characters | 400 | 2: `auth.rs`, `reset.rs` |
| `TwoFactorAlreadyOn` | two-factor sign-in is already on | 409 | 2: `security.rs` |
| `MpinRequired` | your MPIN is required for this action | 403 | 2: `security.rs` |
| `MpinLocked` | MPIN locked after too many wrong tries, try again later | 429 | 2: `security.rs` |
| `EmailTaken` | an account with this email already exists | 409 | 1: `auth.rs` |
| `MfaRequired` | a one-time code is required to finish signing in | 401 | 1: `auth.rs` |
| `InvalidEmail` | invalid email address | 400 | 1: `auth.rs` |
| `TwoFactorNotSetUp` | start two-factor setup first | 409 | 1: `security.rs` |
| `WeakMpin` | MPIN must be 6 digits and not an obvious pattern like 123456 or 000000 | 400 | 1: `security.rs` |
| `WrongMpin` | wrong MPIN | 403 | 1: `security.rs` |

## Database tables
| Table | Queries | Files |
|---|---:|---|
| `users` | 24 | `auth.rs`, `reset.rs`, `security.rs` |
| `mfa_challenges` | 7 | `reset.rs`, `security.rs` |
| `auth_sessions` | 6 | `auth.rs`, `reset.rs` |
| `password_resets` | 6 | `reset.rs` |
| `recovery_codes` | 5 | `security.rs` |
| `admin_audit` | 2 | `audit.rs` |

What each table holds: [the database guide](../06-database-guide.md).

## Tests: the promises this layer keeps
**`src/audit.rs`** (2)

- The actor name never contains the token
- Entries are kept newest first and cannot be changed

**`src/auth.rs`** (11)

- Emails are cleaned and checked
- Passwords hash and verify
- Hashes made before the upgrade still verify
- New hashes use argon2id with a fresh salt each time
- Tokens are long and different
- Register login authenticate logout
- Token expires
- Unknown tokens are refused
- Weak password and duplicate email are refused
- Wrong password and unknown email look the same
- Repeated failures lock the email for a while

**`src/ratelimit.rs`** (4)

- Allows up to the limit then says how long to wait
- Clients and buckets are counted separately
- The window resets
- Buckets for paths

**`src/reset.rs`** (5)

- Codes are six digits
- A reset changes the password and ends old sessions
- Unknown emails send nothing and asking again too soon is ignored
- Wrong codes lock the code and old codes expire
- A weak new password is refused before the code is spent

**`src/security.rs`** (14)

- Matches the rfc 6238 test vectors
- Base32 round trips
- Codes allow one step of clock drift and nothing else
- Easy mpins are refused
- Two factor full flow setup login and one time codes
- Two factor secrets are locked in the database and still work
- Turning the key on does not lock out existing people and upgrades their secret
- Rotating the key relocks every secret and nobody is locked out
- The rotate command relocks secrets that were not used and counts the unopenable
- A locked secret is never guessed without the right key
- Recovery codes work once and a challenge expires or locks
- Turning two factor off needs password and a code
- Mpin is optional then required then locks after five wrong tries
- Logout all ends every session


The two-factor and MPIN tests include the official **RFC 6238 test vectors**, so the code generator is checked against the standard, not against itself.

## How to change it
- **Change a limit** (lockout length, tries): the constants at the top of `auth.rs` and `security.rs`. Change the matching test with it.
- **Add a new way to send** (SMS, push): keep `notify.rs` as the one exit and give the message a new `channel`; do not call a provider from a handler.
- **Add a new proof** (say, SMS codes): put it in `security.rs` beside TOTP, reuse the "challenge ticket" pattern from `login_step`, add a table for it in a **new** migration, and give it its own tries limit. Do not skip the "exactly one row" single-use trick.
- **Protect another action with the MPIN:** call `state.auth.require_mpin(user.id, body.mpin.as_deref(), now_secs()).await?` at the top of the handler (as `transfer` does) and add an `mpin` field to the request struct.

## Common mistakes
- Comparing secrets with `==`. Use a constant-time comparison (`upi::constant_time_eq`) for tokens.
- Counting failures only in memory. For anything an attacker would restart the server to reset, keep the count in the database (as the MPIN does).
- Logging a token or password. Logs may be read by many people. Only fingerprints go in logs and in the audit log.

**Previous:** [Layer 3](b3-rules.md) | **Next:** [Layer 5: Money in](b5-money-in.md)
