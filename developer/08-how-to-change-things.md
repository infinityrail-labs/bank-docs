# 8. How to change things: step-by-step recipes

Each recipe says **which files to touch, in order**, and **how to know it worked**.

## 0. Run everything on your computer
You need: Docker, Rust, Flutter.
```bash
# 1. A database (temporary, fast)
docker run -d --name bank_db -p 5432:5432 -e POSTGRES_PASSWORD=testpw postgres:17-alpine

# 2. The backend (from the bank-platform folder)
export DATABASE_URL=postgres://postgres:testpw@localhost:5432/postgres
export ADMIN_TOKEN=aaaaaaaaaaaaaaaabbbbbbbbbbbbbbbb            # 32+ characters
export CONFIRMATION_SECRET=fedcba9876543210fedcba9876543210
export PLATFORM_MASTER_KEY=masterkeymasterkeymasterkey0123456789abcdef   # turns on the client API
export UPI_VPA=shop@okbank UPI_NAME="Demo Bank"
export CORS_ALLOWED_ORIGINS=http://localhost:8099
cargo run

# 3. The app, in a browser (from the bank-app folder)
flutter run -d chrome --dart-define=API_BASE_URL=http://localhost:8080
```
Open `http://localhost:8080/dashboard` and paste the admin token. Fill in demo data with `bank-docs/capture/seed.sh`.

## 0b. Run the tests and checks
```bash
# bank-platform
export DATABASE_URL=postgres://postgres:testpw@localhost:5432/postgres
cargo test                                  # every test, against a real database
cargo clippy --all-targets -- -D warnings   # style and common mistakes
cargo fmt                                   # tidy formatting
# bank-app
flutter analyze && flutter test
dart format lib test
```
They must all pass before you push. The CI repeats them.

## 1. Add a customer endpoint (backend)
*Example: `GET /accounts/:id/summary`.*
1. **Rule:** write the logic as a function in `src/bank.rs` (or the closest rule file). It takes plain arguments and returns `Result<_, BankError>`. If it changes money, wrap it in one database transaction.
2. **Failure names:** if it can fail in a new way, add a variant to `BankError` in `src/errors.rs`, give it a sentence, and choose its HTTP status in `into_response`.
3. **Handler:** in `src/routes/accounts.rs` write `async fn summary(State(state): State<AppState>, user: AuthUser, Path(id): Path<Uuid>) -> Result<Json<...>, BankError>`. Taking `user: AuthUser` is what **requires sign-in**.
4. **Route:** add `.route("/accounts/:id/summary", get(summary))` inside `routes()` in the same file.
5. **Test:** add a `#[sqlx::test]` next to the rule. Test the success **and** the failures (someone else's account must look "not found").
6. **Docs:** add a one-line description to `DESC` in `bank-docs/tools/api_list.py`, then regenerate the pages (see the handbook index).
7. **Worked when:** `cargo test` passes and `curl` returns what you expect.

## 2. Add a staff-only endpoint
Same as 1, but the handler takes `headers: HeaderMap` and starts with `let actor = admin(&state, &headers)?; audited(&state, &actor, "what_you_do", &target, json!({...})).await?;`. The audit line comes **first**.

## 3. Change the database
1. Add a **new** file `migrations/0008_what_it_does.sql`. **Never edit an old migration**: databases already ran it.
2. Write the change with comments above each table and next to each column (the guide is made from them).
3. Prefer rules the database enforces (`NOT NULL`, `CHECK`, `REFERENCES`, `UNIQUE`).
4. Run `cargo test` (every test builds a fresh database from all migrations), then regenerate `06-database-guide.md`.

## 4. Connect a real bank (a new rail adapter)
1. Create `src/rails/<bankname>.rs` and implement the `Rail` trait: `name()`, `submit_payout`, `request_collection`, `parse_callback`.
2. Return the honest outcome. Success is `Ok(RailAck::Settled { reference })` (money arrived) or `Ok(RailAck::Accepted { reference })` (the bank has it, the final answer comes later by callback). Trouble is `Err(RailError::...)`:
   - `Rejected`: the bank definitely refused. No other bank would accept it, so no failover.
   - `NotSent`: the request provably **never left us**. Failover to the next bank is safe. Say this **only when you are certain**.
   - `Unavailable`: no clear answer; the payment may or may not have happened. The payout goes to **review** and the money stays held. **Never guess.**
3. `parse_callback` must **prove** the bank's message is genuine (check the signature) or refuse it. It returns a `RailEvent` (`PayoutSettled`, `PayoutFailed`, `CollectionSucceeded` or `CollectionFailed`).
4. Register it where the `Rails` value is built (see `main.rs`): `rails.register_live(RailKind::Upi, Arc::new(MyBank::new()))`. Register several for one rail to route between them. The callback address `POST /rails/<name>/callback` already exists.
5. Test with a fake bank server the way `tenant/tests.rs` does.
6. Needs a **licensed partner bank agreement** before real use. See `docs/RAILS.md`.

## 5. Add a screen to the app
1. **Server call:** add a method to `lib/api/bank_api.dart` (and a small class for the answer).
2. **Shared data:** if several screens need it, add a field and a loader to `lib/state/app_state.dart` and call `notifyListeners()` after it changes.
3. **Screen:** create `lib/ui/my_page.dart`. Start the file with one plain sentence saying what it is for.
4. **Menu:** add a `NavEntry` to `_entries` and the page to `pages` in `lib/ui/home_shell.dart`.
5. **Test:** teach `test/fake_bank.dart` the new answer, then write a `testWidgets` in `test/`.
6. **Worked when:** `flutter analyze` and `flutter test` pass, and it fits at 360 px wide (the width test covers every tab).

## 6. Add a console tab
1. In `ui/operator.js` or `ui/portal.js`, add a function to the `pages` object: `Name: async (root, api) => { ... root.append(...) }`.
2. Give it an icon by adding the name to `PAGE_ICONS` in `ui/common.js`.
3. Show data with `table`, `card`, `form`; show every server value as **text** (never HTML).
4. Ask before dangerous actions with `UI.confirm` or `UI.ask`.
5. Run `cargo test ui::` (it fails on inline styles or `innerHTML`).

## 7. Release checklist
- [ ] `cargo test`, `cargo clippy ... -D warnings`, `cargo fmt --check`, `cargo audit` all pass.
- [ ] `flutter analyze`, `flutter test` pass.
- [ ] Migrations are new files only; the database guide is regenerated.
- [ ] No secret in any file (`.env`, keys). `scripts/gen-secrets.sh` makes new ones.
- [ ] `docs/RUNBOOK.md` steps still match.
- [ ] Say honestly what is **not** done (README "not built" lists).

## 8. Things that went wrong before (and the fix)
| Symptom | Cause | Fix |
|---|---|---|
| App CI fails with "`package:flutter/material.dart` is deprecated" | GitHub's "stable" Flutter moved ahead of ours | Pin the version in `.github/workflows/ci.yml` (we use 3.47.9) |
| Platform CI fails at "Known vulnerabilities" | `Cargo.lock` lists crates we never compile (sqlx's MySQL and SQLite drivers) | Listed with reasons in `.cargo/audit.toml`; re-check after upgrading sqlx |
| `clippy` fails on a doc comment list | A list item continued without a blank line | Put a blank `///` line after the list |
| A screen test cannot tap a button on a phone | The floating bar covers the bottom | Pages already leave 112 px at the bottom; scroll before tapping |
