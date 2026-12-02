# Developer handbook

For anyone who has to **read, change, or trust** this code, **including people who are new to programming or to banking**.
Nothing here assumes you know the jargon. Every new word is explained the first time, and there is a [glossary](07-glossary.md).

## Where to start
| You are... | Read in this order |
|---|---|
| **Brand new** (a layman who can read a little code) | [1. Big picture](01-big-picture.md), [Glossary](07-glossary.md), [How the code works (story version)](../guides/how-the-code-works.md), then the [layer pages](layers/README.md) one at a time |
| **A developer joining the project** | 1, 2, the [layer pages](layers/README.md) for the area you will work on, then [8. How to change things](08-how-to-change-things.md) |
| **A developer integrating from outside** (a company's engineer) | [Company tutorial](../guides/tutorial-company.md), [API cheat sheet](09-api-cheatsheet.md), `bank-sdks` |
| **Checking safety** (a reviewer or auditor) | 1 (the six rules), [6. Database](06-database-guide.md), `bank-platform/docs/CUSTOMER_SECURITY.md`, the "not built" lists |

**New to all this? Start with [Ramu, Somu and Hari](../guides/ramu-somu-hari.md):** eleven short stories about a customer, a shopkeeper and a bank clerk.

## Every layer has its own page
**[developer/layers/README.md](layers/README.md)** explains **each layer separately** (8 backend layers, the database, operations, 7 app layers, the web consoles and the SDKs), each with an everyday picture, a diagram, measured numbers, the files, types and functions, every failure it can raise, the tables it touches, its tests as promises, how to change it and the common mistakes.

## The pages
| Page | What it answers |
|---|---|
| [1. Big picture](01-big-picture.md) | What are the pieces? How does one request travel through the layers? What are the six rules the code never breaks? |
| [2. Code map](02-code-map.md) | **The numbers**: files, lines, functions, types, `if`s, loops, tests, per layer and per file. Made by a script, so it can be refreshed. |
| [3. Backend walkthrough](03-backend-walkthrough.md) | The Rust service, layer by layer, with the types and the patterns that repeat. |
| [4. App walkthrough](04-app-walkthrough.md) | The Flutter app: how a tap becomes a request and an answer becomes a screen. |
| [5. Consoles walkthrough](05-consoles-walkthrough.md) | The two web consoles (plain JavaScript) and the safety rules they follow. |
| [6. Database guide](06-database-guide.md) | Every table and column in plain words. Made from the migrations. |
| [7. Glossary](07-glossary.md) | Banking words and programming words, A to Z. |
| [8. How to change things](08-how-to-change-things.md) | Step-by-step recipes: add an endpoint, a screen, a console tab, a bank connection, a table. |
| [9. API cheat sheet](09-api-cheatsheet.md) | All 100 endpoints: who may call, where the code is, what it does. Made from the route files. |
| [10. Architecture in pictures](10-architecture-diagrams.md) (also as [LaTeX / PDF](../latex/architecture.pdf)) | 13 Mermaid diagrams: system, deployment, request pipeline, a transfer, two-factor sign-in, a payout, its states, the webhook outbox, test vs live, the hash chain, background jobs, the app, forgot password. The table diagram is in the database guide. |

## Refresh the generated pages
Three pages are made by scripts in [`../tools/`](../tools/), so the numbers never go stale. After changing code:
```bash
python3 tools/code_stats.py ~/bank-repos > developer/02-code-map.md
python3 tools/db_doc.py     ~/bank-repos > developer/06-database-guide.md
python3 tools/api_list.py   ~/bank-repos > developer/09-api-cheatsheet.md
python3 tools/layer_docs.py ~/bank-repos   # one page per layer (hand-written + measured)
python3 tools/render_diagrams.py          # turns every Mermaid diagram into a PNG picture on its page
python3 tools/latex_er.py   ~/bank-repos > /dev/null   # refreshes latex/er-diagram.tex
(cd latex && pdflatex architecture.tex)   # rebuilds the LaTeX picture book
python3 tools/make_pdf.py                  # rebuilds the PDF books in pdf/ (run last)
```
Run `render_diagrams.py` **after** the three generators, because they write plain Mermaid blocks.
(`~/bank-repos` is the folder that holds `bank-platform`, `bank-app` and `bank-sdks` side by side.)

## What this handbook does NOT claim
- The numbers in the code map come from simple text matching, not a compiler. They are close, not exact.
- No real bank is connected. Live mode moves no money. See the "not built" lists in each repo's README.
