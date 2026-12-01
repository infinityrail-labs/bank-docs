# App layer G: Tests (`test/`)

*Customer app, layer G of G. Generated numbers were measured on {{DATE}}.*

## In one sentence
The tests are the **promises** the app keeps, written as code that runs in seconds **without a network**, against a **pretend bank server**.

## An everyday picture
A **flight simulator**. Pilots (developers) can practise every emergency (bank down, wrong MPIN, dropped connection) without a real plane, and the simulator tells them exactly what the controls did.

## Ramu, Somu and Hari
Before a new version reaches the real Ramu, a robot Ramu uses a pretend bank: it signs in, sends money, taps twice, drops the signal, types a wrong PIN. If anything surprises the robot, the new version does not go out.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 2 and 4.*

## Where it sits
```mermaid
flowchart TB
  T["a test"] --> App["the real app code (screens, AppState, BankApi)"]
  App --> Fake["fake_bank.dart: a pretend server (MockClient)"]
  T -->|"sets what the pretend bank answers"| Fake
  T -->|"checks what the app did and showed"| App
```

## The numbers
{{STATS}}

## The files
{{FILES}}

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
{{TESTS}}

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
