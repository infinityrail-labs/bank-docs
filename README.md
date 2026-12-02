# Infinity Rail: pictures, videos and guides

Banking software you can hand to other companies, plus a customer app on every platform.

| Repo | What it is |
|---|---|
| [bank-platform](https://github.com/infinityrail-labs/bank-platform) | The Rust service: accounts, payouts, collections, UPI, cards, the ledger, the consoles. |
| [bank-app](https://github.com/infinityrail-labs/bank-app) | The customer app in Flutter (Android, iOS, web, Windows, macOS, Linux). |
| [bank-sdks](https://github.com/infinityrail-labs/bank-sdks) | Client libraries for companies: Python, JavaScript, Dart. |
| **bank-docs** (this one) | Pictures, videos, tutorials, the developer handbook, and the scripts that make them. |

## Watch
| Video | |
|---|---|
| [Customer app on a computer](videos/customer-app-tour.mp4) | Sign in, send money with an MPIN, add money by UPI, security, search, the lock screen. |
| [Customer app on a phone](videos/customer-phone-tour.mp4) | The same on a phone. |
| [Company portal and operator console](videos/console-tour.mp4) | A payout from a company's side, then the bank team's console. |
| [Developers: run it in two minutes](videos/dev-quickstart.mp4) | Start the service, check it is alive, the three things to know, run the tests. |
| [Developers: the API, call by call](videos/dev-api-walkthrough.mp4) | Register, sign in, open accounts, deposit, transfer, a safe retry, statement, ledger check. Every answer on screen is real server output. |
| [Developers: the architecture](videos/dev-architecture.mp4) | The big picture, the request road, a transfer, the hash chain. |

See [what each video shows and how they are made](guides/videos.md). All videos have a spoken voiceover made **offline** with [Kokoro](https://github.com/thewh1teagle/kokoro-onnx) (voice: af_heart; Piper is the fallback). Setup is in `capture/narrate.py`.

![Customer app tour](videos/customer-app-tour.gif)

## PDFs (read offline or print)
| PDF | What it holds |
|---|---|
| [Developer handbook](pdf/infinity-rail-developer-handbook.pdf) | ~200 pages: big picture, **every layer**, the database, glossary, recipes, all 100 endpoints, the code numbers |
| [Tutorials](pdf/infinity-rail-tutorials.pdf) | ~30 pages: customers, companies, bank staff |
| [Architecture picture book (LaTeX)](latex/architecture.pdf) | 15 pages of diagrams drawn in TikZ |
| [Ramu, Somu and Hari (LaTeX)](latex/layman-stories.pdf) | 13 pages: the bank as eleven stories with pictures |

## The bank for a layman: Ramu, Somu and Hari
Eleven short stories with three people: **Ramu** (a customer), **Somu** (a shopkeeper whose computer uses the bank's API) and **Hari** (the bank's clerk). Each has a picture, the steps in plain words, what it teaches and where to read the code. [Read the stories](guides/ramu-somu-hari.md) or the [LaTeX / PDF picture book](latex/layman-stories.pdf).

## Learn how to use it (tutorials)
| Tutorial | For | Time |
|---|---|---|
| [Customers: your money step by step](guides/tutorial-customer.md) | Anyone using the app | 10 min |
| [Companies: send your first payout](guides/tutorial-company.md) | A company's developer | 15 min |
| [Bank staff: run the operator console](guides/tutorial-operator.md) | The bank's own team | 15 min |

## Understand the code (developer handbook)
Start at **[developer/README.md](developer/README.md)**. It is written so that a developer who is new to banking, and even someone new to programming, can follow it.

| Page | What you get |
|---|---|
| **[Every layer, one page each](developer/layers/README.md)** | 8 backend layers, the database, operations, 7 app layers, the web consoles and the SDKs: each explained the same way, with measured numbers |
| [Big picture](developer/01-big-picture.md) | The pieces, the layers, one request step by step, the six rules |
| [Code map](developer/02-code-map.md) | **The numbers**: files, lines, functions, types, `if`s, loops, tests, per layer and per file |
| [Backend walkthrough](developer/03-backend-walkthrough.md) | The Rust service, layer by layer |
| [App walkthrough](developer/04-app-walkthrough.md) | The Flutter app |
| [Consoles walkthrough](developer/05-consoles-walkthrough.md) | The two web consoles |
| [Database guide](developer/06-database-guide.md) | Every table and column in plain words |
| [Glossary](developer/07-glossary.md) | Banking and programming words, A to Z |
| [How to change things](developer/08-how-to-change-things.md) | Recipes: add an endpoint, a screen, a bank connection, a table |
| [API cheat sheet](developer/09-api-cheatsheet.md) | All 100 endpoints, who may call each |
| [Project status](PROJECT_STATUS.md) | What is done, what needs outside people, and what engineering work remains |
| [Architecture in pictures](developer/10-architecture-diagrams.md) | 13 diagrams as PNG images, with Mermaid source folded underneath |
| [Architecture as LaTeX / PDF](latex/architecture.pdf) | The same pictures drawn in TikZ for papers and print (15 pages), source in `latex/` |

## Older overview pages
[The customer app](guides/customer-app.md), [Use the bank through the API](guides/client-integration.md), [The operator console](guides/operator-console.md), [How the code works (the story version)](guides/how-the-code-works.md).

## Pictures
<p>
<img src="images/phone-dark/02-home.png" width="200"> <img src="images/phone-dark/08-add-money-upi.png" width="200"> <img src="images/phone-light/02-home.png" width="200"> <img src="images/phone-dark/12-mpin-lock.png" width="200">
</p>

Every screen is in `images/` for phone and desktop, light and dark (`phone-dark`, `phone-light`, `desktop-dark`,
`desktop-light`), and the two web consoles are in `images/consoles/`.

## Make them again
The pictures, videos and three of the handbook pages (code map, database guide, API cheat sheet) are made by scripts, so they can be refreshed after the code changes.
```bash
python3 tools/code_stats.py ~/bank-repos > developer/02-code-map.md
python3 tools/db_doc.py     ~/bank-repos > developer/06-database-guide.md
python3 tools/api_list.py   ~/bank-repos > developer/09-api-cheatsheet.md
python3 tools/stories.py                            # the Ramu, Somu and Hari stories (Markdown and LaTeX)
python3 tools/layer_docs.py ~/bank-repos            # one page per layer
python3 tools/render_diagrams.py                    # diagrams as pictures
python3 tools/make_pdf.py                           # the two PDF books (run last)
```
For the pictures and videos:
```bash
# 1. Start bank-platform (with PLATFORM_MASTER_KEY and UPI_VPA set) and serve the bank-app web build on :8099.
# 2. Fill it with demo data:
bash capture/seed.sh
# 3. Take the pictures and videos (needs: pip install playwright, and Google Chrome):
python3 capture/screenshots.py
python3 capture/consoles.py
python3 capture/videos.py all        # the three app and console tours
python3 capture/dev_videos.py        # the three developer videos (slides built from real command output)
# Add KOKORO_PY=... KOKORO_DIR=... in front of either to get the voiceover (see capture/narrate.py); without them the videos are silent.
```
The demo data is fake. **Nothing here moves real money**: no real bank is connected, and live mode refuses requests until
a licensed partner bank is.

## License
MIT. See [LICENSE](LICENSE). It covers the documentation, the pictures and videos, and the scripts in this repository.

## Contributing and security
See [CONTRIBUTING.md](CONTRIBUTING.md) to help, and [SECURITY.md](SECURITY.md) to report a vulnerability privately. License: [MIT](LICENSE).
