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

> Pages are made by `tools/layer_docs.py`: hand-written explanations from `_src/` plus reference tables measured from the code on {{DATE}}. After code changes run `python3 tools/layer_docs.py ~/bank-repos` and the numbers update. The numbers come from pattern matching on the text, not a compiler: close, not exact.

## How the layers fit together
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

## All layers at a glance
{{INDEX}}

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
