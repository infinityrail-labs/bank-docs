# Web consoles: operator console and client portal (`bank-platform/ui/`)

*Plain JavaScript, served by the backend. Generated numbers were measured on 2026-12-02.*

## In one sentence
Two web pages, **built into the backend program**, that let **bank staff** run the bank (the operator console) and let a **client company** see and run its own customers, accounts and payouts (the client portal).

## An everyday picture
Two control rooms in the same building. One is for the bank's own staff (all clients, all alarms). The other is a window for a single client company showing only its own part of the building.

## Ramu, Somu and Hari
Hari sits at the operator console and decides about the stuck payout. Somu's team has its own window, the client portal, showing only Somu's part of the building. Both are built so that nothing the server sends can turn into a trick.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 6.*

## Where it sits
![Where it sits](../../diagrams/layer-c1-consoles-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart TB
  Staff["Bank staff"] --> Op["/dashboard: operator console"]
  Client["Company team"] --> Po["/portal: client portal"]
  Op --> C["common.js: the frame, tables, forms, pop-ups, icons"]
  Po --> C
  Op -->|"admin token"| Api["Backend API"]
  Po -->|"API key"| Api
```

</details>

## The numbers
| Measure | Number |
|---|---:|
| Files | 6 |
| Lines in total | 1,061 |
| Lines of real code | 982 |
| Lines of comments (explanations) | 12 |
| Functions | 247 |
| Decisions: `if` | 44 |
| Decisions: one-line `a ? b : c` | 90 |
| Loops (`for` + `while` + `loop`) | 5 |
| Hidden loops (`.map`, `.filter`, ...) | 32 |
| Automated tests | 0 |
| Deepest `{ }` nesting in any file | 7 |

## The files
| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |
|---|---:|---:|---:|---:|---:|---|
| `ui/app.css` | 240 | 0 | 0 | 0 | 0 |  |
| `ui/common.js` | 414 | 77 | 30 | 4 | 0 | Shared building blocks for both web consoles (the operator console and the client portal). |
| `ui/operator.html` | 5 | 0 | 0 | 0 | 0 |  |
| `ui/operator.js` | 219 | 75 | 6 | 1 | 0 | Operator dashboard: onboard clients, resolve what needs a person, watch the system. */ |
| `ui/portal.html` | 5 | 0 | 0 | 0 | 0 |  |
| `ui/portal.js` | 178 | 95 | 8 | 0 | 0 | Client portal: a company sees and runs its own customers, accounts, payouts and webhooks. */ |

## How the pieces split the work
| File | Job |
|---|---|
| `common.js` | **How things look and behave.** The page frame (side menu, top bar, sign-in screen), tables with filter and copy buttons, number cards, forms, pop-ups (`UI.modal`, `UI.confirm`, `UI.ask`), toasts, icons, light and dark, the API client. |
| `operator.js` | **What staff see.** One function per tab: Overview, Clients, Review, Owed, Banks, Billing, Accounts, Audit, Ledger. |
| `portal.js` | **What a client sees.** One function per tab: Overview, Customers, Accounts, Payouts, Collections, Events, Developers, Billing. |
| `app.css` | Colours and sizes at the top (the *tokens*), then every style. Light, dark, phone, tablet. |
| `operator.html`, `portal.html` | Four lines each: load the style and the scripts. |

## The shared building blocks (`UI.*`)
**`ui/common.js`**

- `UI.h(tag, props, ...kids)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.icon(name, size)`
- `UI.money(minor, digits, currency)`
- `UI.when(unix)`
- `UI.whenCell(unix)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.ago(unix)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.status(s)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.toast(message, bad)`
- `UI.modal(title, ...body)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.confirm(title, text, okLabel, danger)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.ask(title, intro, fields, okLabel)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.copyable(text, shown)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.secretBox(text)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.table(cols, rows, emptyText, options)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.card(n, l, kind, icon)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.skeleton()`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.form(fields, submitLabel, onsubmit)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.toMinor(text, digits)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.client(storageKey)`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.
- `UI.app({ title, storageKey, tokenLabel, check, pages, headerExtra, tagline, points })`: h("div", {class: "x", onclick: fn}, child, "text", ...) builds one page element.


## How a tab is made
A tab is **one function** that receives an empty box and fills it:
```js
Overview: async (root, api) => {
  const o = await api.get("/admin/overview");                     // ask the server
  root.append(h("h2", { text: "Overview" }),                      // build elements with h("tag", {props}, children)
    h("div", { class: "cards" }, card(o.tenants_active, "active clients", "", "users")));
}
```
The frame calls it when its address (`#Overview`) is chosen, shows a **loading placeholder** meanwhile, and shows a "Something went wrong" panel if it throws. A `401` or `403` from the server sends the person back to the sign-in screen.

## Safety rules (a test enforces them)
The server sends a strict **Content-Security-Policy**: only our own files may run, nothing inline, no framing, no external fonts or scripts.
- **No inline styles or scripts.** Colours come from CSS classes only.
- **Everything from the server is shown as text.** The code never uses `innerHTML`, `eval` or `document.write`, so nothing the server (or an attacker) sends can turn into a script. The Rust test `ui::tests::the_pages_use_no_inline_styles_scripts_or_html_injection` fails if anyone tries.
- **The sign-in token lives in this browser tab only** (`sessionStorage`) and disappears on sign-out or when the tab closes.
- **Dangerous actions ask first** in a pop-up that explains the effect (rotate a secret, close an account); **decisions ask for a reason** that goes to the audit log.
- **Keep the operator console on your office network** (the Caddyfile limits `/dashboard` to `ADMIN_ALLOWED_CIDRS`).

## Handy features
Side menu with icons (collapses to icons, then to a top bar on phones), **light and dark** (remembered), a **filter box** on long tables, **copy buttons** on ids and keys, "5 min ago" times with the exact time on hover, loading placeholders, clear empty states, **Esc** closes a pop-up.

## What each tab calls
| Console | Tab | Main calls |
|---|---|---|
| Operator | Overview | `GET /admin/overview`, `GET /chain/verify` |
| Operator | Clients | `GET/POST /admin/tenants`, per-client keys, limits, fees, webhook URL and secret |
| Operator | Review | `GET /admin/review`, `POST /admin/review/:kind/:id/resolve` |
| Operator | Owed | `GET /admin/receivables`, collect, write off |
| Operator | Banks | `GET /admin/rails`, `PUT /admin/rails/routes` |
| Operator | Billing | `GET /admin/billing` |
| Operator | Accounts | `POST /admin/accounts/:id/freeze` and `unfreeze` |
| Operator | Audit, Ledger | `GET /admin/audit`, `GET /chain/anchors`, `POST /admin/chain/anchor` |
| Portal | Overview, Customers, Accounts, Payouts, Collections, Events, Developers, Billing | the `/v1/...` endpoints with the company's API key |

The full list: [the API cheat sheet](../09-api-cheatsheet.md).

## Tests
*The tests that cover this layer live in other files (see the neighbouring layers).*

The pages' code has one automated test (the safety test above). They were checked in a real browser with screenshots in light mode; see the pictures in `images/consoles/`.

## How to change it
[Recipe 6](../08-how-to-change-things.md): add a function to `pages` in `operator.js` or `portal.js`, give it an icon in `PAGE_ICONS` (`common.js`), build it from `table`, `card` and `form`, ask before dangerous actions with `UI.confirm` or `UI.ask`, then run `cargo test ui::`.

## Common mistakes
- Setting `style` attributes or `innerHTML` (the safety test fails).
- Using the browser's `prompt()`/`confirm()`; use `UI.ask`/`UI.confirm`.
- Forgetting that these files are **compiled into the program**: rebuild the backend to see a change.

**Back to** [the developer handbook](../README.md)
