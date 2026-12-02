# App layer G: Tests (`test/`)

*Customer app, layer G of G. Generated numbers were measured on 2026-12-02.*

## In one sentence
The tests are the **promises** the app keeps, written as code that runs in seconds **without a network**, against a **pretend bank server**.

## An everyday picture
A **flight simulator**. Pilots (developers) can practise every emergency (bank down, wrong MPIN, dropped connection) without a real plane, and the simulator tells them exactly what the controls did.

## Ramu, Somu and Hari
Before a new version reaches the real Ramu, a robot Ramu uses a pretend bank: it signs in, sends money, taps twice, drops the signal, types a wrong PIN. If anything surprises the robot, the new version does not go out.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 2 and 4.*

## Where it sits
![Where it sits](../../diagrams/layer-a7-tests-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  T["a test"] --> App["the real app code (screens, AppState, BankApi)"]
  App --> Fake["fake_bank.dart: a pretend server (MockClient)"]
  T -->|"sets what the pretend bank answers"| Fake
  T -->|"checks what the app did and showed"| App
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 8 |
| Lines in total | 1,739 |
| Lines of real code | 1,581 |
| Lines of comments (explanations) | 10 |
| Functions | 65 |
| Decisions: `if` | 33 |
| Decisions: `switch` blocks | 0 |
| Decisions: one-line `a ? b : c` | 4 |
| Loops (`for` + `while` + `loop`) | 10 |
| Hidden loops (`.map`, `.filter`, ...) | 14 |
| Types you can create | 2 |
| Automated tests | 80 |
| Deepest `{ }` nesting in any file | 6 |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `test/aurora_test.dart` | 188 | 8 | 0 | 2 | 11 |  |
| `test/bank_api_test.dart` | 121 | 3 | 0 | 0 | 9 |  |
| `test/biometric_test.dart` | 152 | 7 | 2 | 0 | 8 | A pretend fingerprint sensor. |
| `test/fake_bank.dart` | 237 | 3 | 29 | 1 | 0 | A pretend bank server, so the app can be tested without a network. |
| `test/money_test.dart` | 82 | 2 | 0 | 1 | 5 |  |
| `test/security_test.dart` | 330 | 14 | 0 | 0 | 15 |  |
| `test/theme_test.dart` | 262 | 10 | 2 | 6 | 15 |  |
| `test/widget_test.dart` | 367 | 18 | 0 | 0 | 17 | Pump the whole app (it picks sign-in or the signed-in screens itself). |

## The pretend server (`fake_bank.dart`)
A `MockClient` (from the `http` package) that answers like the real bank: login (with or without two-factor), accounts, statements, transfers, UPI sessions, security status, two-factor setup, MPIN. A test **configures** it (`bank.twoFactorOn = true`, `bank.mpin = '482915'`, `bank.failNextTransfersWithNetworkError = 1`) and afterwards **looks at what the app asked** (`bank.to('/transfers')`). `signedInState()` builds an `AppState` wired to it, already signed in.

## What each file proves
| File | Proves |
|---|---|
| `money_test.dart` | money formatting and parsing (Indian grouping, refused inputs, no floating point) |
| `bank_api_test.dart` | the server calls and the errors turned into sentences |
| `widget_test.dart` | sign-in, accounts, statements, sending (including the **retry-safety promise**), adding money by UPI, layout switching |
| `security_test.dart` | two-factor sign-in, the MPIN prompt on send, the lock screen, enabling two-factor and setting an MPIN from Settings, sign out everywhere |
| `aurora_test.dart` | the Home calculations (`greeting`, `firstName`, `balanceSeries`, `weeklyFlow`, `relativeTime`), the new widgets, the search palette, contrast |
| `theme_test.dart` | **contrast** of every colour pair in both themes, theme switching and persistence, skeletons, empty states, and that **every tab fits without overflow at four widths in both themes** |

## The tests, as promises
**`test/aurora_test.dart`** (11)

- greeting follows the hour
- firstName takes the first word of the email
- balanceSeries runs oldest first and ends at today's balance
- weeklyFlow buckets by day, splits in and out, ignores older days
- relativeTime reads like a person
- CountUpText ends on the exact formatted balance
- Sparkline and FlowBars draw without errors, even with flat or empty data
- the floating bar reports taps by index
- the command palette filters, and Enter runs the first match
- white text stays readable over every stop of the signature gradient on card faces
- body text is readable on the night backdrop and on the light backdrop

**`test/bank_api_test.dart`** (9)

- logging in returns the token, and later calls carry it
- accounts read their balance and status
- a wrong password is explained in the bank's own words
- an expired session is recognised so the app can sign out
- no connection gives a friendly message, never a stack trace
- a server fault never leaks technical detail to the customer
- a transfer sends exactly what the customer meant, with an idempotency key
- statements read credits and debits and the paging cursor
- UPI sessions are read with their payment link

**`test/biometric_test.dart`** (8)

- turning it on needs a passing check and an MPIN
- it cannot be turned on at all on a device without a sensor
- a match opens the lock; a mismatch leaves it locked
- it never opens anything when the person has not turned it on
- it does NOT stand in for the MPIN when sending money
- signing out turns it off, so the next person starts clean
- the lock screen asks once on its own and also has a button
- the lock screen shows no fingerprint button when it is off

**`test/money_test.dart`** (5)

- uses Indian digit grouping for rupees and international grouping otherwise
- handles small, zero, negative and zero-decimal amounts
- turns plain amounts into minor units with no rounding errors
- refuses anything that is not a plain positive amount
- idempotency keys look like version-4 identifiers and differ

**`test/security_test.dart`** (15)

- a right password then a right code signs in; nothing is saved before the code
- Back returns to the password step
- with an MPIN set, the person is asked and the bank gets it
- cancelling the MPIN box sends nothing
- without an MPIN nothing extra is asked and no mpin field is sent
- a wrong MPIN shows the bank's message
- opening the app with a saved session and an MPIN shows the lock until it is entered
- lock() does nothing when no MPIN is set, and covers the app when one is
- "Sign out instead" on the lock screen signs out
- turning on two-factor shows the key and the recovery codes once
- setting an MPIN needs the two entries to match, then it is sent with the password
- sign out everywhere asks first, then ends the session
- BankApi.loginStep tells a code challenge from a session
- ask for a code, type it with a new password, then sign in
- a short new password is refused before anything is sent

**`test/theme_test.dart`** (15)

- the contrast helper agrees with the published values
- main text, buttons and tonal colours are readable in ${brightness.name} mode
- white text stays readable on every account card colour
- it is remembered between launches
- one tap flips light and dark whatever is showing
- garbage in storage falls back to following the device
- Settings has an Appearance switch that changes the whole app
- the app bar button flips the theme too
- status chips and badges work even under a plain MaterialApp (no custom theme)
- a skeleton pulses without leaving a timer behind
- the empty state shows its message and button
- while accounts load for the first time, placeholders show instead of an empty page
- a customer with no accounts is invited to open one
- every tab fits without overflow at ${size.width.toInt()}px wide (${dark ? 
- the sign-in screen uses the two-column brand layout when wide, one column when narrow

**`test/widget_test.dart`** (17)

- a signed-out person sees the sign-in screen, and signing in shows their accounts
- a wrong password shows the bank's message and stays on the sign-in screen
- creating an account needs a long password before anything is sent
- a saved but expired session returns to sign-in at start
- signing out clears the session
- a phone gets a floating pill bar, a wide window gets an icon rail
- opening an account asks the bank and shows the new account
- tapping an account shows its statement with credits and debits
- the person confirms, then the bank gets exactly the amount and a key
- cancelling the confirmation sends nothing
- IMPORTANT: retrying after a dropped connection reuses the same key, so money moves once
- changing the amount after a failure makes a NEW payment with a new key
- amounts the person cannot afford or cannot write are stopped before the bank is asked
- an account id that is not an id is refused
- shows a QR for the payment link, then confirms when the bank says paid
- an expired code says so and does not claim success
- over the UPI limit is stopped before asking the bank


## How to run them
```bash
flutter analyze    # style and common mistakes
flutter test       # all tests
dart format lib test
```
CI runs the same (with Flutter pinned to 3.47.9) and also builds the web app.

## Writing a good test
1. **Arrange:** `final s = await signedInState();` and configure the fake (`s.bank.mpin = '...'`).
2. **Act:** `await pumpApp(tester, s.state);` then tap and type like a person would (`tester.tap(...)`, `tester.enterText(...)`).
3. **Assert:** check what is **on screen** (`find.text(...)`) **and** what the app **sent** (`s.bank.to('/transfers')`).
4. Test the **failure** as well as the success.

## Common mistakes
- Tapping a button hidden under the floating bar on a phone: scroll first (`tester.drag(...)`).
- Asserting only that a screen appeared, not that nothing was sent when the person cancelled.
- A test that needs the real network. Everything must go through `FakeBank`.

**Previous:** [Layer F](a6-startup.md) | **Back to** [the developer handbook](../README.md)
