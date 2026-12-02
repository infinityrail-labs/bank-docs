# App layer D: Screens (`lib/ui/`)

*Customer app, layer D of G. Generated numbers were measured on 2026-12-02.*

## In one sentence
Screens are what the person **sees and taps**. They draw data from `AppState`, call its methods when something is tapped, and contain **no banking decisions**.

## An everyday picture
The **counter** where customers stand. The clerk behind it (the server) makes every decision. The counter only has forms, buttons and displays, laid out nicely.

## Ramu, Somu and Hari
The counter where Ramu stands: sign in, Home, Send, Add money, Settings. The clerk behind it (the bank) makes every decision. The counter only has forms, buttons and displays.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 1, 2, 3 and 4.*

## The screens and how they connect
![The screens and how they connect](../../diagrams/layer-a4-screens-01.png)

<details><summary>Diagram source (Mermaid)</summary>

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

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 21 |
| Lines in total | 2,969 |
| Lines of real code | 2,709 |
| Lines of comments (explanations) | 57 |
| Functions | 85 |
| Decisions: `if` | 110 |
| Decisions: `switch` blocks | 1 |
| Decisions: one-line `a ? b : c` | 79 |
| Loops (`for` + `while` + `loop`) | 15 |
| Hidden loops (`.map`, `.filter`, ...) | 9 |
| Types you can create | 34 |
| Automated tests | 0 |
| Deepest `{ }` nesting in any file | 6 |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `lib/ui/accounts_page.dart` | 189 | 7 | 14 | 3 | 0 | One account: its card on top, and below it every transaction, grouped by day. |
| `lib/ui/add_money_page.dart` | 353 | 14 | 16 | 2 | 0 | "Add money": type an amount, get a UPI QR code, pay from any UPI app, and watch it arrive. |
| `lib/ui/command_palette.dart` | 117 | 6 | 2 | 1 | 0 | The Ctrl+K "jump to anything" box. |
| `lib/ui/dashboard/account_carousel.dart` | 167 | 5 | 2 | 1 | 0 | Your accounts as swipeable bank cards. |
| `lib/ui/dashboard/balance_hero.dart` | 74 | 1 | 0 | 2 | 0 | The total-balance panel with the balance line. |
| `lib/ui/dashboard/open_account_dialog.dart` | 57 | 1 | 2 | 1 | 0 | The dialog that opens an account. Used from Home and from the command palette. |
| `lib/ui/dashboard/quick_actions.dart` | 47 | 1 | 0 | 0 | 0 | The row of round shortcut buttons. |
| `lib/ui/dashboard/recent_activity.dart` | 57 | 1 | 3 | 1 | 0 | The latest transactions across all accounts. |
| `lib/ui/dashboard/week_flow_card.dart` | 51 | 2 | 0 | 0 | 0 | Money in and out over the last seven days. |
| `lib/ui/dashboard_page.dart` | 135 | 4 | 2 | 0 | 0 | The Home screen: your balance, your cards, quick buttons, and recent activity. |
| `lib/ui/home_shell.dart` | 159 | 4 | 4 | 0 | 0 | The frame around the signed-in app: the top bar, the menu (side rail or bottom bar) and which page shows. |
| `lib/ui/login_screen.dart` | 377 | 10 | 15 | 0 | 0 | The sign-in and sign-up screen, with the extra step for the one-time code. |
| `lib/ui/security/forgot_password.dart` | 191 | 6 | 10 | 0 | 0 | Forgot password: ask for a code by email, then type the code and a new password. |
| `lib/ui/security/lock_screen.dart` | 132 | 6 | 7 | 0 | 0 | Covers the app until the MPIN is entered. |
| `lib/ui/security/mpin_dialogs.dart` | 116 | 2 | 6 | 0 | 0 | Setting or changing the MPIN, and signing out everywhere. |
| `lib/ui/security/pin_field.dart` | 74 | 2 | 1 | 0 | 0 | The 6-digit MPIN box and the dialog that asks for it. |
| `lib/ui/security/security_card.dart` | 118 | 2 | 2 | 0 | 0 | The Settings card: two-factor, MPIN, sign out everywhere. |
| `lib/ui/security/two_factor_dialogs.dart` | 164 | 3 | 7 | 0 | 0 | Turning two-factor on and off, and the one-time recovery codes. |
| `lib/ui/security_ui.dart` | 8 | 0 | 0 | 0 | 0 | MPIN and two-factor screens. Each piece lives in its own file under |
| `lib/ui/send_money_page.dart` | 287 | 7 | 17 | 4 | 0 | "Send money": choose from and to, type an amount, confirm, and enter the MPIN if one is set. |
| `lib/ui/settings_page.dart` | 96 | 1 | 0 | 0 | 0 | Settings: who you are, light or dark, security options, and which bank server the app talks to. |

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
**`lib/ui/accounts_page.dart`**

- `class AccountDetailPage`: One account: its card, a balance line, and the full statement grouped by day.

**`lib/ui/add_money_page.dart`**

- `class AddMoneyPage`: Add money to a rupee account by UPI: pay a QR code or open your UPI app.

**`lib/ui/command_palette.dart`**

- `class PaletteAction`

**`lib/ui/dashboard/account_carousel.dart`**

- `class AccountsHeader`
- `class AccountCarousel`: Swipe sideways through your accounts, drawn as bank cards.
- `class AccountCardView`

**`lib/ui/dashboard/balance_hero.dart`**

- `class BalanceHero`: The big "total balance" panel with the balance line of the selected account.

**`lib/ui/dashboard/quick_actions.dart`**

- `class QuickActions`

**`lib/ui/dashboard/recent_activity.dart`**

- `class RecentActivity`

**`lib/ui/dashboard/week_flow_card.dart`**

- `class WeekFlowCard`

**`lib/ui/dashboard_page.dart`**

- `class DashboardPage`

**`lib/ui/home_shell.dart`**

- `class HomeShell`: The signed-in app: an icon rail on wide screens, a floating pill bar on phones, a "jump to anything" palette on Ctrl/Cmd+K, all over the aurora backdrop.

**`lib/ui/login_screen.dart`**

- `class LoginScreen`

**`lib/ui/security/forgot_password.dart`**

- `class ForgotPasswordPage`

**`lib/ui/security/lock_screen.dart`**

- `class LockScreen`: Covers the app until the MPIN is entered.

**`lib/ui/security/pin_field.dart`**

- `class PinField`

**`lib/ui/security/security_card.dart`**

- `class SecurityCard`: The Settings card: two-factor, MPIN, sign out everywhere.
- `class SettingRow`

**`lib/ui/send_money_page.dart`**

- `class SendMoneyPage`: Send money from one of your accounts to another of yours, or to any account by its id.

**`lib/ui/settings_page.dart`**

- `class SettingsPage`


## Public functions
**`lib/ui/accounts_page.dart`**

- `String two(int n)`

**`lib/ui/add_money_page.dart`**

- `Widget page(Widget child)`

**`lib/ui/command_palette.dart`**

- `Future<void> showCommandPalette(BuildContext context, List<PaletteAction> actions)`: A "jump to anything" box, opened with Ctrl+K (Cmd+K on a Mac) or the search pill.

**`lib/ui/dashboard/open_account_dialog.dart`**

- `Future<void> showOpenAccountDialog(BuildContext context)`: The dialog that opens an account.

**`lib/ui/dashboard/week_flow_card.dart`**

- `Widget legend(Color color, String label, int minor)`

**`lib/ui/dashboard_page.dart`**

- `Future<void> openAccountDialog(BuildContext context)`

**`lib/ui/login_screen.dart`**

- `Widget point(IconData icon, String title, String body)`

**`lib/ui/security/mpin_dialogs.dart`**

- `Future<void> showSetMpinDialog(BuildContext context)`
- `Future<void> confirmSignOutEverywhere(BuildContext context)`

**`lib/ui/security/pin_field.dart`**

- `Future<String?> askMpin(BuildContext context, {String title = 'Enter your MPIN', String? message})`

**`lib/ui/security/two_factor_dialogs.dart`**

- `Future<void> showEnableTwoFactorDialog(BuildContext context)`
- `Future<void> showRecoveryCodes(BuildContext context, List<String> codes)`
- `Future<void> showDisableTwoFactorDialog(BuildContext context)`

**`lib/ui/send_money_page.dart`**

- `Widget page(Widget child)`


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
