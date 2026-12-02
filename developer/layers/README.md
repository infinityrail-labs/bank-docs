# The layers, one by one

Every layer of the system has **its own explanation page**, written the same way so you always know where to look:

1. **In one sentence** and **an everyday picture**, so you understand the job before any code.
2. **Where it sits**: a diagram showing what talks to what.
3. **The numbers**: files, lines, functions, `if`s, loops, types, tests (measured from the code).
4. **The files**, then **the types** and **the public functions** (lists made from the code, so they never go stale).
5. **How it works**, step by step, with the real code where it helps.
6. **Everything that can go wrong** (the failures, the sentence a person reads, the HTTP status) and **the database tables it touches** (both measured from the code).
7. **Tests as promises**: the real test names, read like a list of guarantees.
8. **How to change it** and **common mistakes**.

> Pages are made by `tools/layer_docs.py`: hand-written explanations from `_src/` plus reference tables measured from the code on 2026-12-02. After code changes run `python3 tools/layer_docs.py ~/bank-repos` and the numbers update. The numbers come from pattern matching on the text, not a compiler: close, not exact.

## How the layers fit together
![How the layers fit together](../../diagrams/layer-README-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  subgraph Apps ["What people touch"]
    App["Customer app: layers A to G"]
    Con["Web consoles"]
    Sdk["SDKs (company servers)"]
  end
  subgraph Backend ["bank-platform, the Rust service"]
    L1["1 Start-up"] --> L2["2 HTTP reception desk"]
    L2 --> L3["3 Banking rules"]
    L2 --> L4["4 Security and records"]
    L2 --> L5["5 Money in"]
    L2 --> L6["6 Platform for companies"]
    L6 --> L7["7 Rails"]
    L5 --> L3
    L6 --> L3
    L3 --> L8["8 Integrity and upkeep"]
  end
  DB[("9 The database")]
  App --> L2
  Con --> L2
  Sdk --> L2
  L3 --> DB
  L4 --> DB
  L5 --> DB
  L6 --> DB
  L8 --> DB
  Ops["Operations: Docker, Caddy, monitoring, backups, CI"] -.-> Backend
```

</details>

## All layers at a glance
### Backend (Rust)

| Layer | Files | Code lines | Functions | `if` | Loops | Tests |
|---|---:|---:|---:|---:|---:|---:|
| [Layer 1: Start-up](b1-startup.md) | 1 | 273 | 11 | 9 | 0 | 0 |
| [Layer 2: The HTTP reception desk](b2-http.md) | 12 | 1,596 | 124 | 21 | 0 | 2 |
| [Layer 3: Banking rules, the cashier](b3-rules.md) | 5 | 1,270 | 45 | 37 | 6 | 25 |
| [Layer 4: Security and records](b4-security.md) | 6 | 1,379 | 56 | 39 | 6 | 34 |
| [Layer 5: Money in, from UPI and cards](b5-money-in.md) | 11 | 2,542 | 50 | 57 | 11 | 66 |
| [Layer 6: The platform for companies](b6-platform.md) | 9 | 3,335 | 93 | 64 | 19 | 59 |
| [Layer 7: Rails, the roads to other banks](b7-rails.md) | 3 | 470 | 30 | 8 | 0 | 12 |
| [Layer 8: Integrity and upkeep](b8-integrity.md) | 3 | 377 | 17 | 13 | 8 | 8 |

### Customer app (Flutter)

| Layer | Files | Code lines | Functions | `if` | Loops | Tests |
|---|---:|---:|---:|---:|---:|---:|
| [App layer A: Talking to the bank](a1-api.md) | 2 | 370 | 38 | 10 | 2 | 0 |
| [App layer B: What the app remembers](a2-state.md) | 2 | 282 | 47 | 16 | 3 | 0 |
| [App layer C: Look and feel](a3-theme.md) | 3 | 530 | 19 | 1 | 2 | 0 |
| [App layer D: Screens](a4-screens.md) | 21 | 2,709 | 85 | 110 | 15 | 0 |
| [App layer E: Reusable pieces](a5-widgets.md) | 10 | 1,207 | 50 | 20 | 10 | 0 |
| [App layer F: Start-up](a6-startup.md) | 1 | 81 | 7 | 3 | 0 | 0 |
| [App layer G: Tests](a7-tests.md) | 8 | 1,581 | 65 | 33 | 10 | 80 |

### Web consoles

| Layer | Files | Code lines | Functions | `if` | Loops | Tests |
|---|---:|---:|---:|---:|---:|---:|
| [Web consoles: operator console and client portal](c1-consoles.md) | 6 | 982 | 247 | 44 | 5 | 0 |


## The pages
| Page | Read it to understand... |
|---|---|
| [Layer 1: Start-up](b1-startup.md) | how the program starts, the settings, and why it refuses to start on a broken ledger |
| [Layer 2: HTTP reception desk](b2-http.md) | how a request is read, who is calling, the five steps of every handler, rate limits |
| [Layer 3: Banking rules](b3-rules.md) | how money really moves: locks, checks, conversion, the ledger |
| [Layer 4: Security and records](b4-security.md) | passwords, sessions, two-factor, the MPIN, rate limiting, the audit log |
| [Layer 5: Money in](b5-money-in.md) | UPI and cards, signed confirmations, refunds, chargebacks, debts, the review list |
| [Layer 6: Platform for companies](b6-platform.md) | API keys, test and live, payouts, collections, fees, routing, webhooks |
| [Layer 7: Rails](b7-rails.md) | the bank-connection interface, the five honest answers, the pretend bank |
| [Layer 8: Integrity and upkeep](b8-integrity.md) | the hash chain, anchors, background jobs, metrics |
| [Layer 9: The database](b9-database.md) | migrations, and the safety rules the database enforces itself |
| [Operations](o1-operations.md) | Docker, Caddy, monitoring, backups, the restore drill, CI |

## Customer app, Flutter
| Page | Read it to understand... |
|---|---|
| [Layer A: Talking to the bank](a1-api.md) | the one place that calls the server, whole-number money, safe retries |
| [Layer B: What the app remembers](a2-state.md) | `AppState`, provider, secure storage |
| [Layer C: Look and feel](a3-theme.md) | tokens, light and dark, the contrast promise |
| [Layer D: Screens](a4-screens.md) | every screen, what it shows and calls, the shape of a screen |
| [Layer E: Reusable pieces](a5-widgets.md) | glass cards, bank cards, charts, navigation, the small calculations |
| [Layer F: Start-up](a6-startup.md) | what is shown first and why |
| [Layer G: Tests](a7-tests.md) | the pretend bank and how to write a test |

## Others
| Page | Read it to understand... |
|---|---|
| [Web consoles](c1-consoles.md) | the operator console and client portal, and their safety rules |
| [The SDKs](s1-sdks.md) | the Python, JavaScript and Dart libraries for companies |
