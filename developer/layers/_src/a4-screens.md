# App layer D: Screens (`lib/ui/`)

*Customer app, layer D of G. Generated numbers were measured on {{DATE}}.*

## In one sentence
Screens are what the person **sees and taps**. They draw data from `AppState`, call its methods when something is tapped, and contain **no banking decisions**.

## An everyday picture
The **counter** where customers stand. The clerk behind it (the server) makes every decision. The counter only has forms, buttons and displays, laid out nicely.

## Ramu, Somu and Hari
The counter where Ramu stands: sign in, Home, Send, Add money, Settings. The clerk behind it (the bank) makes every decision. The counter only has forms, buttons and displays.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 1, 2, 3 and 4.*

## The screens and how they connect
```mermaid
flowchart TB
  Main["main.dart"] --> Login["login_screen.dart"]
  Main --> Lock["security/lock_screen.dart"]
  Main --> Shell["home_shell.dart: menu + pages"]
  Shell --> Home["dashboard_page.dart (Home)"]
  Shell --> Send["send_money_page.dart"]
  Shell --> Add["add_money_page.dart"]
  Shell --> Set["settings_page.dart"]
  Home --> Detail["accounts_page.dart: one account's statement"]
  Shell --> Pal["command_palette.dart: Ctrl+K"]
  Set --> Sec["security/: two-factor, MPIN, sign out everywhere"]
```

## The numbers
{{STATS}}

## The files
{{FILES}}

## Screen by screen
| Screen | File | What it shows | What it calls | Watches (`AppState`) |
|---|---|---|---|---|
| **Sign in / Sign up** | `login_screen.dart` | two columns on wide screens (brand panel + form), one column on a phone; a **second step** for the 6-digit code | `signIn`, `registerAndSignIn`, `completeTwoFactor` | - |
| **The shell** | `home_shell.dart` | the menu (floating pill bar on phones, icon rail from 768 px), the top bar (search, refresh, light/dark, avatar), which page is showing, a notice if the bank is unreachable; **Ctrl/Cmd+K** | `refresh`, theme toggle | `loadError` |
| **Home** | `dashboard_page.dart` + `dashboard/` | greeting, total balance with a count-up number and a balance line, **swipeable bank cards**, quick actions, a 7-day in/out chart, recent activity; two columns from 1100 px | `refresh`, `openAccount` | `accounts`, `history`, `loadingAccounts` |
| **One account** | `accounts_page.dart` | the card, then the **statement grouped by day** (Today, Yesterday, the date) with the balance after each line; **Load older** | `api.statement` | - |
| **Send money** | `send_money_page.dart` | from / to / amount, a confirmation question, the MPIN prompt, the result | `api.transfer`, `refresh` | `accounts`, `security` |
| **Add money** | `add_money_page.dart` | a 3-step indicator (Amount, Pay, Done), the **QR code**, an "open UPI app" button, a copyable link; **checks every 3 seconds** until the bank confirms | `createUpiSession`, `upiSession` | `accounts` |
| **Settings** | `settings_page.dart` | who you are, light/dark, the **Security card**, the server address, sign out | theme controller, `signOut` | `email`, `security` |
| **Search palette** | `command_palette.dart` | type to filter: send, add money, open account, go to Home/Settings, toggle dark, refresh, sign out; **Enter** runs the first match | the chosen action | - |
| **Forgot password** | `security/forgot_password.dart` | step 1: email; step 2: the emailed code and a new password (at least 12 characters, checked before anything is sent); then "Back to sign in". Reached from "Forgot password?" on the sign-in screen | `api.requestPasswordReset`, `api.confirmPasswordReset` | - |
| **Lock screen** | `security/lock_screen.dart` | asks for the MPIN; if fingerprint/face unlock is on, asks the sensor once on its own and shows a "Use fingerprint or face" button | `unlock`, `unlockWithBiometrics` | `email`, `biometricUnlockOn` |
| **Two-factor and MPIN** | `security/` | enable (QR + secret + code, then the **recovery codes shown once**), disable (password + code), set or change the MPIN (typed twice), sign out everywhere | `api.twoFactor*`, `setMpin`, `signOutEverywhere` | `security` |

## The five-line shape of a screen
Every screen follows the same shape:
```dart
Widget build(BuildContext context) {
  final state = context.watch<AppState>();      // 1. watch the shared data (redraws when it changes)
  if (state.loadingAccounts) return Skeleton(); // 2. loading: show a placeholder, never a blank page
  if (state.accounts.isEmpty) return EmptyState(...); // 3. nothing yet: say so, offer the next step
  return ListView(...);                          // 4. draw the data with named widgets
}                                                // 5. a tap calls a method on `state` (never the network)
```

## What a screen must do for every input
| Situation | What the app does |
|---|---|
| Loading | skeleton placeholders (grey shimmering shapes) |
| Empty | an **empty state** with a sentence and a button ("Open your first account") |
| Error | the bank's own sentence in a notice or a snackbar (`showApiError`) |
| In progress | the button shows a spinner and cannot be pressed twice |
| Small screen | the page scrolls and leaves 112 px at the bottom, so the last item can scroll **above the floating bar** |
| Wide screen | content is centred with a maximum width (`Constrained`) |

## The send flow in detail (`send_money_page.dart`, `_send`)
1. Ask "Send money?" with the amount, so nothing goes by accident.
2. If an MPIN is set (`state.security.mpinSet`), ask for it. Cancelling sends **nothing**.
3. Create the idempotency key **once per attempt** (`_key ??= ...`).
4. Call `api.transfer(... , idempotencyKey: _key!, mpin: mpin)`.
5. Success: refresh accounts, clear the form and the key, show "Sent".
6. Failure: keep the key only when the answer is **unknown** (no connection, or a server fault), because a retry must be recognised; drop it on a definite 4xx. Show the sentence.

## The types to know
{{TYPES}}

## Public functions
{{FUNCTIONS}}

## Tests
Screen tests are listed in [layer G](a7-tests.md): signing in, two-factor, the MPIN prompt and lock, sending (including the retry promise), adding money (QR, polling, expiry), settings, the palette, and that **every tab fits without overflow** at four widths in both themes.

## How to change it
**Add a screen:** [recipe 5](../08-how-to-change-things.md): a server call in `BankApi`, shared data in `AppState` if needed, the page file (start it with one plain sentence), a `NavEntry` and page in `home_shell.dart`, a `FakeBank` answer and a `testWidgets`.

## Common mistakes
- Calling `http` or `BankApi` directly from a screen instead of through `AppState`.
- Forgetting the loading and empty states: the screen looks broken for a moment, or forever.
- Hard-coding a width. Use `Constrained` and the breakpoints.
- A button that can be tapped twice while a request is running.

**Previous:** [Layer C](a3-theme.md) | **Next:** [App layer E: Reusable pieces](a5-widgets.md)
