# App layer A: Talking to the bank (`lib/api/`)

*Customer app, layer A of G. Generated numbers were measured on 2026-12-02.*

## In one sentence
This layer is the **only place** in the app that talks to the server: every request, every answer, and the plain sentence shown when something fails.

## An everyday picture
The app's **telephone operator**. Screens say "please get me the accounts" or "please send this money". The operator dials the bank, adds the caller's ID (the session token), waits a limited time for an answer, translates the bank's reply into something the app understands, and if the line fails says in plain words what went wrong.

## Ramu, Somu and Hari
Ramu's app has a telephone operator. Screens say "send this money"; the operator dials the bank, adds Ramu's pass, waits a limited time, and if the line drops says so in plain words. When Ramu taps twice, the operator uses the same unique code both times, so the bank pays once.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 2.*

## Where it sits
![Where it sits](../../diagrams/layer-a1-api-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  S["Screens (layer D)"] --> St["AppState (layer B)"]
  St --> Api["BankApi: bank_api.dart"]
  Api --> M["money.dart: whole-number money"]
  Api -->|"HTTPS + JSON"| Srv["bank-platform"]
  Srv -->|"error: a sentence"| Api
  Api -->|"ApiException(status, sentence)"| St
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 2 |
| Lines in total | 473 |
| Lines of real code | 370 |
| Lines of comments (explanations) | 28 |
| Functions | 38 |
| Decisions: `if` | 10 |
| Decisions: `switch` blocks | 2 |
| Decisions: one-line `a ? b : c` | 8 |
| Loops (`for` + `while` + `loop`) | 2 |
| Hidden loops (`.map`, `.filter`, ...) | 4 |
| Types you can create | 10 |
| Automated tests | 0 |
| Deepest `{ }` nesting in any file | 3 |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `lib/api/bank_api.dart` | 404 | 34 | 6 | 0 | 0 | Talks to the bank backend over HTTPS. Every screen goes through this one class, so there is one |
| `lib/api/money.dart` | 69 | 4 | 4 | 2 | 0 | Money is always an integer in the smallest unit of a currency (paise for INR): 25000 = 250.00. |

## `money.dart`: money without decimals
Money in the app is **always an integer in the smallest unit** (paise for INR): `25000` means 250.00. The same rule as the server, and for the same reason: decimals round badly, whole numbers do not.
| Function | Does | Example |
|---|---|---|
| `formatMinor(minor, digits, {currency})` | whole number to text, with **Indian digit grouping** for rupees | `1234567` (2 digits, INR) gives `12,345.67`; `12345678` gives `1,23,456.78` |
| `parseMajor(text, digits)` | what a person typed to a whole number; **refuses** anything that is not a plain positive amount | `"250.5"` gives `25050`; `"1e3"`, `"-5"`, `"1.234"` (too many decimals), `""`, `"."`, `"1,5"` give `null` |
| `newIdempotencyKey(nextInt)` | a random version-4 id used as the **retry key** for a payment | `3f0c...-4a1b-...` |

`parseMajor` also refuses amounts with more than 15 whole digits (far beyond any real amount, and safe for a 64-bit integer). Nothing here uses floating point.

## `bank_api.dart`: every server call
`BankApi` has one private function, **`_call(method, path, {body, headers})`**, and every public method is a thin wrapper around it. `_call` does the same steps every time:
1. Build the request; set `Content-Type: application/json`; add `Authorization: Bearer <token>` if signed in.
2. Send it with a **time limit** (default 20 seconds).
3. **No answer / connection broken:** throw `ApiException(0, "Could not reach the bank. Check your connection and try again.")` (or the "did not answer in time" sentence).
4. Read the JSON body; if the status is 2xx, return the data.
5. Otherwise throw `ApiException(status, sentence)`.

**Where sentences come from (`_friendly`):** the server's own explanation is already written for people, so for statuses below 500 the app shows it (first letter capitalised). Gaps are filled: `401` "Please sign in again.", `429` "Too many attempts. Please wait a moment.", `500+` "The bank is having trouble. Nothing was changed. Please try again soon." Technical detail **never** reaches the screen.

`ApiException.isLoggedOut` is true for status `401`: that is how the app learns the session ended.

### What the app can ask for
| Group | Methods |
|---|---|
| Sign in | `register`, `loginStep` (a session **or** a "code needed" ticket), `loginTwoFactor`, `requestPasswordReset`, `confirmPasswordReset`, `logout`, `logoutEverywhere`, `myEmail` |
| Security | `securityStatus`, `twoFactorSetup`, `twoFactorEnable`, `twoFactorDisable`, `setMpin`, `verifyMpin` |
| Accounts | `accounts`, `openAccount`, `statement(accountId, {limit, before})` |
| Money | `transfer(from, to, amountMinor, idempotencyKey, {mpin})`, `createUpiSession`, `upiSession` |

### The data classes (answers turned into Dart objects)
`Account` (with `isFrozen`, `isClosed`, `balanceText`), `Txn` (one statement line; `isCredit` says whether money came in), `StatementPage` (a page plus `nextBefore` for the next older page), `TransferResult`, `UpiSession`, `LoginStep`, `SecurityStatus`, `TwoFactorSetup`. Each has a `fromJson` that reads the server's JSON.

## The idea that matters most: safe retries
`transfer` takes an **idempotency key**. The screen creates the key **once per attempt** and **reuses it** if the person taps Send again after a dropped connection. The server sees the same key and **returns the first result instead of paying twice**. A new key is made only after a definite answer from the bank (a 4xx), or after success.

## The types to know
**`lib/api/bank_api.dart`**

- `class ApiException`: The server (or the network) said no.
- `class Account`
- `class Txn`
- `class StatementPage`
- `class LoginStep`: What the password step of signing in led to: a session token, or a request for a one-time code.
- `class SecurityStatus`
- `class TwoFactorSetup`
- `class UpiSession`
- `class TransferResult`
- `class BankApi`


## Public functions
**`lib/api/bank_api.dart`**

- `String newKey()`
- `Future<void> register(String email, String password)`
- `Future<String> login(String email, String password)`: Returns the session token.
- `Future<LoginStep> loginStep(String email, String password)`: The password step.
- `Future<String> loginTwoFactor(String mfaToken, String code)`: The code step: a 6-digit authenticator code or a recovery code.
- `Future<void> requestPasswordReset(String email)`: Forgot password, step 1: ask for a code by email.
- `Future<void> confirmPasswordReset(String email, String code, String newPassword)`: Forgot password, step 2: the emailed code plus the new password.
- `Future<void> logout()`
- `Future<void> logoutEverywhere()`
- `Future<SecurityStatus> securityStatus()`
- `Future<TwoFactorSetup> twoFactorSetup()`
- `Future<List<String>> twoFactorEnable(String code)`: Returns the one-time recovery codes.
- `Future<void> twoFactorDisable(String password, String code)`
- `Future<void> setMpin(String password, String mpin)`
- `Future<void> verifyMpin(String mpin)`
- `Future<String> myEmail()`
- `Future<List<Account>> accounts()`
- `Future<Account> openAccount(String name, String currency)`
- `Future<StatementPage> statement(String accountId, {int limit = 30, int? before})`
- `Future<TransferResult> transfer({required String from, required String to, required int amountMinor, required String idempotencyKey, String? mpin})`: [idempotencyKey]: keep the SAME key when retrying after a bad connection, so the money moves once.
- `Future<UpiSession> createUpiSession(String accountId, int amountMinor)`
- `Future<UpiSession> upiSession(String id)`

**`lib/api/money.dart`**

- `String formatMinor(int minor, int digits, {String? currency, bool showCurrency = true})`: 1234567 paise -> "12,345.67".


## Tests: the promises this layer keeps
*The tests that cover this layer live in other files (see the neighbouring layers).*

## How to change it
1. **A new server call:** add a method to `BankApi` that calls `_call`, and a small class with `fromJson` for the answer.
2. **Teach the test server:** add the new path to `test/fake_bank.dart`, then test the method in `test/bank_api_test.dart`.
3. **A new error sentence:** prefer improving the **server's** sentence (`errors.rs`): the app shows it as it is.

## Common mistakes
- Calling `http` directly from a screen. Everything goes through `BankApi` so errors, timeouts and the token are handled in one place.
- Using `double` for money. Use the integer and `formatMinor`.
- Making a new idempotency key on every tap. Then a retry can pay twice.

**Next:** [App layer B: What the app remembers](a2-state.md)
