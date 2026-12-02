# 4. Customer app walkthrough (Flutter / Dart)
> **Want more depth?** Each layer has its own detailed page: [the layer pages](layers/README.md).

Repo: `bank-app`. Folder: `lib/` (the app), `test/` (the tests). One code base runs on Android, iOS, web, Windows, macOS and Linux.
Numbers (files, widgets, decisions, loops, tests): [the code map](02-code-map.md).

> **New to Flutter?** Three ideas cover most of what you will read:
> - A **widget** is a piece of screen: a button, a card, a whole page. You build screens by putting widgets inside widgets.
> - A **`StatelessWidget`** only draws what it is given. A **`StatefulWidget`** also remembers things that change while it is on screen (like text being typed).
> - **State management here is the `provider` package:** one shared object (`AppState`) holds the signed-in person's data. When it changes it calls `notifyListeners()` and every screen that watches it redraws.

## The layers (from the bottom up)

| Layer | Folder | For |
|---|---|---|
| **A. Talking to the bank** | `lib/api/` | `bank_api.dart` (every call to the server, and how errors become messages), `money.dart` (whole-number money, formatting, parsing, retry keys) |
| **B. What the app remembers** | `lib/state/`, `lib/storage/` | `app_state.dart` (who is signed in, accounts, history, security status, the lock), `stores.dart` (where the session token is kept: secure storage) |
| **C. Look and feel** | `lib/theme/` | `tokens.dart` (colours, spacing, sizes, the Aurora palette), `app_theme.dart` (turns them into a Flutter theme), `theme_controller.dart` (light / dark / follow my phone) |
| **D. Screens** | `lib/ui/` | sign in, home shell and menu, Home, statement, send, add money, settings, search palette, lock screen |
| **E. Reusable pieces** | `lib/ui/aurora/`, `widgets.dart`, `common.dart`, `txn_row.dart`, `insights.dart` | glass cards, bank cards, charts, navigation, status chips, one line of a statement, the small calculations behind Home |
| **F. Start-up** | `lib/main.dart` | build `AppState`, choose sign-in or Home or lock screen |
| **G. Tests** | `test/` | the promises the app keeps |

![The layers (from the bottom up)](../diagrams/04-app-walkthrough-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Screens["D Screens (lib/ui): draw and react to taps"]
  State["B AppState: the data screens watch"]
  Api["A BankApi: HTTP calls, errors to sentences"]
  Server["bank-platform (the server)"]
  Theme["C Theme: colours and shapes"]
  Screens -->|reads / calls| State
  State -->|calls| Api
  Api -->|HTTPS + JSON| Server
  Screens --- Theme
```

</details>

## One tap, step by step: "Send"
1. **Screen** (`send_money_page.dart`, the function `_send`): shows "Send money?" so nothing goes by accident, then asks for the MPIN if one is set (`security/pin_field.dart`).
2. **Money** (`money.dart`): the typed text `250.00` becomes `25000` (whole paise) using **whole-number arithmetic only**.
3. **Key:** the page creates a unique key for this attempt (`newKey()`). If the connection drops and the person taps again, the **same key** is reused, so the bank knows it is a retry.
4. **API** (`bank_api.dart` `transfer`): builds the JSON, adds the session token, sends it with a time limit. Failures become `ApiException(status, sentence)`.
5. **State** (`app_state.dart` `refresh`): reloads the accounts, then `notifyListeners()`.
6. **Screens** that watch `AppState` redraw: the new balance, the "Sent" card.

## The files you will touch most
| File | Why |
|---|---|
| `lib/api/bank_api.dart` | A new server call goes here first. |
| `lib/state/app_state.dart` | Holds data that several screens share. |
| `lib/ui/dashboard_page.dart` + `lib/ui/dashboard/` | The Home screen and its pieces (balance hero, card carousel, quick actions, week chart, recent activity). |
| `lib/ui/security_ui.dart` + `lib/ui/security/` | MPIN prompt, lock screen, two-factor and MPIN dialogs, the Security card. |
| `lib/ui/aurora.dart` + `lib/ui/aurora/` | The look: backdrop, glass, bank cards, charts, floating bar, side rail. |
| `lib/theme/tokens.dart` | Change a colour or a size once, everywhere. |

## Safety choices in the app
- The **session token** is kept in the platform's secure storage (Keychain, Keystore, encrypted storage), never in plain preferences.
- **No API keys or secrets** are in the app. Everything it can do is limited to the signed-in customer, and the server enforces ownership, limits and freezes.
- **Retries are safe** (the key idea above).
- **Money is whole numbers** everywhere, with Indian digit grouping for rupees.
- **Server faults** are shown as a plain sentence. Technical detail never reaches the screen.
- The **MPIN lock** covers the app when it opens with a saved session and when it comes back from the background.

## Tests (`test/`)
- `fake_bank.dart`: a **pretend server** (no network). Tests set up what it answers (for example "two-factor is on") and check what the app did.
- `money_test`, `bank_api_test`: the number handling and the server calls.
- `widget_test`, `security_test`, `aurora_test`, `theme_test`: screens, the MPIN and two-factor flows, the new widgets, colours and contrast (text must stay readable in both themes), and that every tab fits without overflow at four screen widths.
- Run: `flutter test` and `flutter analyze` (the CI pins Flutter 3.47.9, because a newer one can add new warnings by itself).

## Not built (honest list)
Forgot-password works through an emailed code (it needs the server's `NOTIFY_URL` to send real email). Fingerprint or face unlock exists (`security/biometrics.dart`, off by default; it only opens the lock screen and never replaces the MPIN for payments) but was tested with a fake sensor, not a real phone. No SMS codes, no push notifications, no certificate pinning. CI builds the app for Android, Linux, Windows, macOS and iOS (iOS and macOS unsigned, the APK debug-signed unless you add `android/key.properties`). That proves it compiles; nothing has been run on a real phone or desktop session. Payees by name or phone number do not exist yet: you send to a full account id.

## Code style the project follows
- Every screen file starts with one plain sentence saying what it is for.
- Big screens are split into folders of small files (`ui/aurora/`, `ui/dashboard/`, `ui/security/`).
- Run `dart format lib test` before committing.
