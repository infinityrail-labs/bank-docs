# Layer 4: Security and records (`auth.rs`, `security.rs`, `ratelimit.rs`, `audit.rs`)

*Backend, layer 4 of 8. Generated numbers were measured on {{DATE}}.*

## In one sentence
This layer decides **who you are** (passwords, sessions, one-time codes, the MPIN), **slows down guessers** (limits and lockouts), and keeps a **permanent record** of what staff do.

## An everyday picture
The security guard and the logbook. The guard checks your ID (password), may ask for a second proof (a code from your phone), and for big payments asks for your secret PIN (the MPIN). If someone keeps guessing, the guard stops letting them try. Every staff action is written in a logbook **before** the staff member acts, in ink: the logbook cannot be edited.

## Ramu, Somu and Hari
The guard asks Ramu for his password, then (if Ramu turned it on) for a 6-digit code from his phone, and for his secret PIN before a payment. If someone keeps guessing, the guard stops letting them try. Hari's every action is written in a logbook that nobody can edit, before he acts.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 1, 4 and 6.*

## Where it sits
```mermaid
flowchart TB
  H["Layer 2 handlers"] --> A["auth.rs: register, login, sessions"]
  H --> S["security.rs: two-factor, recovery codes, MPIN"]
  H --> R["ratelimit.rs: requests per minute"]
  H --> AU["audit.rs: staff actions, written first"]
  A --> DB[("users, auth_sessions")]
  S --> DB2[("users, recovery_codes, mfa_challenges")]
  AU --> DB3[("admin_audit (append-only)")]
```

## The numbers
{{STATS}}

## The files
{{FILES}}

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

**Honest limits** (also in `docs/CUSTOMER_SECURITY.md`): a 6-digit PIN is weak on its own; the lockout is what protects it. TOTP secrets are stored as text in the database, not encrypted per column. Password reset by email, SMS codes and biometric unlock are **not built**.

## Rate limiting (`ratelimit.rs`)
A tiny in-memory counter: for each (caller, bucket) it counts requests in the current 60-second window and answers "wait N seconds" when the limit is reached. Memory is bounded (at most 50,000 tracked pairs; old ones are dropped). It is **per server process**: if you run several copies behind a load balancer, limit at the proxy as well. The buckets and numbers are in [layer 2](b2-http.md).

## The audit log (`audit.rs`)
Three rules, all visible in the code:
1. **Written before the action.** `audited(...)` is called first; if writing the entry fails, the action does not happen.
2. **Append-only.** The `admin_audit` table refuses `UPDATE` and `DELETE` (a database trigger), so history cannot be edited.
3. **No secrets.** The "who" is `admin:` plus the first 8 hex characters of the SHA-256 of the admin token. Enough to tell tokens apart after a rotation, useless to an attacker.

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

The two-factor and MPIN tests include the official **RFC 6238 test vectors**, so the code generator is checked against the standard, not against itself.

## How to change it
- **Change a limit** (lockout length, tries): the constants at the top of `auth.rs` and `security.rs`. Change the matching test with it.
- **Add a new proof** (say, SMS codes): put it in `security.rs` beside TOTP, reuse the "challenge ticket" pattern from `login_step`, add a table for it in a **new** migration, and give it its own tries limit. Do not skip the "exactly one row" single-use trick.
- **Protect another action with the MPIN:** call `state.auth.require_mpin(user.id, body.mpin.as_deref(), now_secs()).await?` at the top of the handler (as `transfer` does) and add an `mpin` field to the request struct.

## Common mistakes
- Comparing secrets with `==`. Use a constant-time comparison (`upi::constant_time_eq`) for tokens.
- Counting failures only in memory. For anything an attacker would restart the server to reset, keep the count in the database (as the MPIN does).
- Logging a token or password. Logs may be read by many people. Only fingerprints go in logs and in the audit log.

**Previous:** [Layer 3](b3-rules.md) | **Next:** [Layer 5: Money in](b5-money-in.md)
