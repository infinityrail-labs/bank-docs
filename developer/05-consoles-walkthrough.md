# 5. Web consoles walkthrough (plain JavaScript)
> **Want more depth?** Each layer has its own detailed page: [the layer pages](layers/README.md).

Repo: `bank-platform`, folder `ui/`. Two web pages served by the backend itself (`src/ui.rs`):

| Page | Address | For | Signs in with |
|---|---|---|---|
| **Operator console** | `/dashboard` | The bank's own staff | the operator (admin) token |
| **Client portal** | `/portal` | A company that integrates | one of its API keys |

## The files (small on purpose)
| File | Job |
|---|---|
| `ui/common.js` | **How things look and behave**: the page frame (side menu, top bar, sign-in screen), tables, cards, forms, pop-ups, icons, copy buttons, light and dark. Both consoles share it. |
| `ui/operator.js` | **What the operator sees**: one function per tab (Overview, Clients, Review, Owed, Banks, Billing, Accounts, Audit, Ledger). |
| `ui/portal.js` | **What a client sees**: one function per tab (Overview, Customers, Accounts, Payouts, Collections, Events, Developers, Billing). |
| `ui/app.css` | Colours and sizes at the top (the "tokens"), then every style. |
| `ui/operator.html`, `ui/portal.html` | Four lines each: load the styles and the scripts. |

## How a page is made
A tab is **one function** that receives an empty box and fills it:
```js
Overview: async (root, api) => {
  const data = await api.get("/admin/overview");   // ask the server
  root.append(h("h2", { text: "Overview" }), card(data.tenants_active, "active clients", "", "users"));
}
```
`h("div", {class: "x"}, children...)` builds one element. `table(columns, rows)`, `card(number, label)`, `form(fields, label, onsubmit)` are ready-made pieces. To add a tab, add one function and it appears in the side menu ([How to change things](08-how-to-change-things.md)).

## Safety rules (a test enforces them)
The server sends a strict **Content-Security-Policy**: only our own files may run, nothing inline, no framing. So:
- **No inline styles or scripts.** Colours come from CSS classes only.
- **Data is always text.** The code never uses `innerHTML`, `eval` or `document.write`, so nothing a server sends can become a script. The Rust test `ui::tests::the_pages_use_no_inline_styles_scripts_or_html_injection` fails if anyone tries.
- The sign-in token lives in **this browser tab only** (`sessionStorage`) and disappears when you sign out or close the tab.
- Dangerous actions (rotate a secret, close an account, resolve a review item) ask in a pop-up that explains the effect, and decisions ask for a reason that goes to the audit log.

## Handy features
Side menu with icons, light and dark (remembered), filter boxes on long tables, copy buttons on ids and keys, "5 min ago" times with the exact time on hover, loading placeholders, clear empty states, keyboard: **Esc** closes a pop-up.

## Numbers
Files, lines, functions, decisions: [the code map](02-code-map.md), section 3 (Consoles).
