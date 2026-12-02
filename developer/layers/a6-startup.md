# App layer F: Start-up (`lib/main.dart`)

*Customer app, layer F of G. Generated numbers were measured on 2026-12-02.*

## In one sentence
`main.dart` builds the app's shared objects, hands them to every screen, and decides **what to show first**: a loading spinner, the sign-in screen, the MPIN lock, or Home.

## An everyday picture
The **doorman**: when you arrive he checks whether you are expected (a saved session), whether you must show your PIN first (the lock), and sends you to the right room.

## Ramu, Somu and Hari
The doorman: when Ramu opens the app, he checks whether Ramu is expected (a saved pass), and if Ramu set a secret PIN, asks for it before showing anything.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 4.*

## The numbers
| Measure | Number |
|---|---:|
| Files | 1 |
| Lines in total | 93 |
| Lines of real code | 79 |
| Lines of comments (explanations) | 2 |
| Functions | 7 |
| Decisions: `if` | 3 |
| Decisions: `switch` blocks | 0 |
| Decisions: one-line `a ? b : c` | 1 |
| Loops (`for` + `while` + `loop`) | 0 |
| Hidden loops (`.map`, `.filter`, ...) | 0 |
| Types you can create | 3 |
| Automated tests | 0 |
| Deepest `{ }` nesting in any file | 3 |

## The file
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `lib/main.dart` | 93 | 7 | 3 | 0 | 0 |  |

## What happens when the app starts
![What happens when the app starts](../../diagrams/layer-a6-startup-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Start["main()"] --> Build["Build BankApi, TokenStore, SettingsStore, AppState, ThemeController"]
  Build --> Boot["AppState.boot(): restore server address and saved session"]
  Boot --> Show{"_Root decides"}
  Show -->|"still booting"| Spin["loading spinner"]
  Show -->|"no session"| Login["LoginScreen"]
  Show -->|"session and MPIN set"| Lock["LockScreen"]
  Show -->|"session"| Home["HomeShell"]
```

</details>
1. `main()` creates `AppState` (with a `BankApi`, the **secure** token store and the preferences store) and calls `boot()`; it creates the `ThemeController` and calls `load()`.
2. `BankApp` provides both to the whole app (`MultiProvider`) and builds a `MaterialApp` with the **light** theme, the **dark** theme and the saved `themeMode`.
3. `_Root` watches `AppState` and picks the screen:
   - `booting` is true: a spinner,
   - not signed in: `LoginScreen`,
   - signed in and `locked`: `LockScreen`,
   - otherwise: `HomeShell`.
4. `_Root` also **listens to the app's life cycle**: when the app goes to the background (`paused` or `hidden`) it calls `lock()`, so a set MPIN is asked for again on return.

## Where the server address comes from
`defaultBaseUrl()` in `app_state.dart`: the build-time setting `--dart-define=API_BASE_URL=https://api...`; otherwise `http://10.0.2.2:8080` on an Android emulator (how an emulator reaches the computer it runs on) or `http://localhost:8080`. A person can also change it from the sign-in screen's server icon (it is remembered).

## Public functions
**`lib/main.dart`**

- `void main()`


## How to change it
- **A new global object** (say a notifications service): create it in `main()`, add a provider in `BankApp`, read it with `context.read<...>()`.
- **A new "first screen" rule:** change `_Root.build`. Keep the order: loading, sign-in, lock, home.

## Common mistakes
- Doing slow work in `main()` before `runApp`: the app shows a blank window. Do it in `boot()` and show a spinner.
- Forgetting that tests build `BankApp` themselves: keep it constructible with fakes (`state`, `themeController`).

**Previous:** [Layer E](a5-widgets.md) | **Next:** [App layer G: Tests](a7-tests.md)
