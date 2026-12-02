# App layer B: What the app remembers (`lib/state/`, `lib/storage/`)

*Customer app, layer B of G. Generated numbers were measured on 2026-12-02.*

## In one sentence
`AppState` is the app's **shared memory**: who is signed in, their accounts and recent activity, their security settings, and whether the app is locked. When it changes, every screen that is watching it **redraws**.

## An everyday picture
A **notice board** in the middle of the room. Screens read from it and ask the clerk (`AppState`'s methods) to change it. When a note on the board changes, everyone looking at that note automatically looks again. No screen talks to the network itself.

## Ramu, Somu and Hari
The notice board in the middle of the room: Ramu's name, his accounts, his recent activity, whether the app is locked. When a note changes, every screen looking at it looks again.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 1 and 4.*

## Where it sits
![Where it sits](../../diagrams/layer-a2-state-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Screens["Screens"] -->|"watch / read"| St["AppState (ChangeNotifier)"]
  Screens -->|"call methods"| St
  St -->|"notifyListeners()"| Screens
  St --> Api["BankApi (layer A)"]
  St --> Tok["TokenStore: the session token, in secure storage"]
  St --> Set["SettingsStore: server address, theme choice"]
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 2 |
| Lines in total | 379 |
| Lines of real code | 282 |
| Lines of comments (explanations) | 34 |
| Functions | 47 |
| Decisions: `if` | 16 |
| Decisions: `switch` blocks | 0 |
| Decisions: one-line `a ? b : c` | 0 |
| Loops (`for` + `while` + `loop`) | 3 |
| Hidden loops (`.map`, `.filter`, ...) | 4 |
| Types you can create | 7 |
| Automated tests | 0 |
| Deepest `{ }` nesting in any file | 5 |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `lib/state/app_state.dart` | 259 | 20 | 16 | 3 | 0 | What the whole app knows: who is signed in and their accounts. Screens read this and call its methods; |
| `lib/storage/stores.dart` | 120 | 27 | 0 | 0 | 0 | Where the app keeps the sign-in token and the server address. |

## How "provider" works here (in plain words)
- `AppState extends ChangeNotifier`: an object that can say "I changed" with `notifyListeners()`.
- At the top of the app (`main.dart`) it is **provided** once. Any screen can ask for it:
  - `context.watch<AppState>()`: "give it to me **and redraw me whenever it changes**".
  - `context.read<AppState>()`: "give it to me **once**, do not redraw me" (used inside button handlers).
- That is all the "state management" there is. There is no hidden machinery.

## What `AppState` holds
| Field | Meaning |
|---|---|
| `email`, `signedIn` | who is signed in (`signedIn` is simply "do we have a session token?") |
| `accounts`, `loadingAccounts`, `loadError` | the account list, a "loading" flag for skeleton placeholders, and a message if the bank could not be reached (the session is **kept**: the bank may just be offline) |
| `history` | recent statement lines per account (for Home's chart and activity feed) |
| `security` | two-factor on/off, MPIN set, recovery codes left |
| `locked` | true while the MPIN lock screen covers the app |
| `biometricsAvailable`, `biometricUnlockOn` | does this device have an enrolled fingerprint or face sensor, and has the person turned fingerprint/face unlock on |
| `booting` | true until the app finished deciding "sign-in or Home?" at start-up |

## What it can do (its methods)
| Method | Plain meaning |
|---|---|
| `boot()` | At start: restore the server address and the saved session; if there is one, load the person, accounts, history and security; if an MPIN is set, **lock**. A rejected session (`401`) is forgotten; a network failure keeps it. |
| `signIn(email, password)` | Step one. Returns `null` when signed in, or a **ticket** when a 6-digit code is still needed. |
| `completeTwoFactor(ticket, code)` | Step two. |
| `registerAndSignIn(...)` | Make an account, then sign in. |
| `signOut()` / `signOutEverywhere()` | Sign out. Signing out **always works locally**, even with no connection. |
| `refresh()` | Reload accounts, then history in the background. |
| `openAccount(name, currency)` | Ask the bank, then refresh. |
| `loadHistory()`, `recent()` | Fetch the last 30 lines of each account in parallel; merge them newest first. A failure only leaves the charts empty. |
| `loadSecurity()` | Fetch the security status. |
| `unlockWithBiometrics()`, `setBiometricUnlock(on)` | Open the lock screen with a fingerprint or face instead of the MPIN (turning it on needs a passing check, an MPIN, and a sensor; signing out turns it off). It **only opens the app**: payments still ask for the MPIN and the server still checks it. The sensor sits behind the `Biometrics` interface (`security/biometrics.dart`) so tests use a fake. |
| `lock()`, `unlock(mpin)` | Cover the app / ask the bank to check the MPIN (wrong tries count at the bank: 5 lock it for 30 minutes). |

## Where the data is kept (`lib/storage/stores.dart`)
| Store | What | How |
|---|---|---|
| `TokenStore` (`SecureTokenStore`) | the **session token** | the platform's secure storage: Keychain (Apple), Keystore (Android), encrypted storage elsewhere. **Never** plain preferences. A read failure is treated as "no token", not a crash. |
| `SettingsStore` (`PrefsSettingsStore`) | the server address and the light/dark choice | ordinary preferences (not secret) |
| `MemoryTokenStore`, `MemorySettingsStore` | the same, in memory | for **tests**: no disk, no platform |

`TokenStore` and `SettingsStore` are **interfaces** (`abstract class`), so tests can swap in the memory versions without changing any app code.

## Safety choices
- **The token is stored securely** and cleared on sign-out and on a rejected session.
- **A forgotten session wipes everything:** `_forget()` clears the token, accounts, history, security status and the lock, so nothing from one person's session can show for the next.
- **The lock** is only a gate in the app; the server enforces the MPIN for money-moving calls.

## The types to know
**`lib/state/app_state.dart`**

- `class AppState`

**`lib/storage/stores.dart`**

- `class TokenStore`
- `class SecureTokenStore`
- `class MemoryTokenStore`: For tests, and a safe fallback.
- `class SettingsStore`
- `class PrefsSettingsStore`
- `class MemorySettingsStore`


## Public functions
**`lib/state/app_state.dart`**

- `String defaultBaseUrl()`
- `Future<void> loadHistory()`: Load the latest statement lines of every account.
- `Future<void> boot()`: Called once at start: restore the server address and the saved session, if any.
- `Future<void> setBaseUrl(String url)`
- `Future<String?> signIn(String emailAddress, String password)`: Step one of signing in, in plain words: - Send the email and password to the bank.
- `Future<void> completeTwoFactor(String mfaToken, String code)`
- `Future<void> loadSecurity()`
- `void lock()`: Cover the app with the lock screen (when an MPIN is set).
- `Future<void> unlock(String mpin)`: Wrong tries count at the bank (5 wrong locks it for 30 minutes).
- `Future<bool> unlockWithBiometrics()`: Open the lock screen with a fingerprint or face instead of typing the MPIN.
- `Future<bool> setBiometricUnlock(bool on)`: Turn fingerprint / face unlock on or off.
- `Future<void> signOutEverywhere()`
- `Future<void> registerAndSignIn(String emailAddress, String password)`
- `Future<void> signOut()`
- `Future<void> refresh()`
- `Future<Account> openAccount(String name, String currency)`

**`lib/storage/stores.dart`**

- `Future<String?> read()`
- `Future<void> write(String token)`
- `Future<void> clear()`
- `Future<String?> baseUrl()`
- `Future<void> setBaseUrl(String url)`
- `Future<String?> themeMode()`
- `Future<void> setThemeMode(String mode)`
- `Future<bool> biometricUnlock()`
- `Future<void> setBiometricUnlock(bool on)`


## Tests: the promises this layer keeps
*The tests that cover this layer live in other files (see the neighbouring layers).*

## How to change it
- **Share new data between screens:** add a field and a loader to `AppState`, call `notifyListeners()` after it changes, and load it where the others are loaded (`boot`, `_startSession`).
- **Remember something on the device:** add it to `SettingsStore` (and both implementations).
- **Something only one screen needs** (like text being typed): keep it in that screen's own `State`, not here.

## Common mistakes
- Changing a field without `notifyListeners()`: the screen will not update.
- Using `context.watch` inside a button handler (use `read`).
- Forgetting to clear a new field in `_forget()` when signing out.

**Previous:** [Layer A](a1-api.md) | **Next:** [App layer C: Look and feel](a3-theme.md)
