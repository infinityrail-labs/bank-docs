# AGENTS.md: bank-docs

Instructions for any coding agent or contributor (Claude, GPT/Codex, Gemini, Copilot, Cursor, or a person). This file is the single source of truth; `CLAUDE.md`, `GEMINI.md` and `.github/copilot-instructions.md` only point here.

## What this is
Screenshots, demo videos, tutorials, the developer handbook (one page per layer), LaTeX and PDFs, and the scripts that make them. Many pages are **generated**, so edit the source, not the output.

## Generated vs hand-written
- Generated (do not hand-edit): `developer/02-code-map.md`, `06-database-guide.md`, `09-api-cheatsheet.md`, `developer/layers/*.md` (sources in `developer/layers/_src/`), diagram PNG/SVG in `diagrams/`, PDFs in `pdf/`.
- Stories (Ramu, Somu, Hari) live in `tools/stories.py`: one source for the Markdown page and the LaTeX picture book. Keep both in sync.
- Refresh commands are in `developer/README.md`.

## Videos
`capture/videos.py` records the app and consoles; `capture/dev_videos.py` makes the developer videos from real command output. Narration is offline (Kokoro, with Piper as a fallback, see `capture/narrate.py`). Needs a running demo server: see `capture/seed.sh`. Seeded data must be deterministic.

## Conventions
- Every claim about the code must match the code. Re-run the generators after code changes.
- Screenshots and videos must show only demo data and the organisation name.
- Diagrams are Mermaid source rendered to images (`tools/render_diagrams.py`); keep the source folded under the image.

## Ground rules for every contributor, human or AI agent

- **Be honest about limits.** No real bank is connected. Live mode moves no money. Never write or say a feature works, is "production ready", or is "secure" unless it was run and tested. Say what was not verified.
- **Explain for a layman.** Docs and comments use plain words and the three recurring characters: **Ramu** (a customer), **Somu** (a shopkeeper whose company uses the API, a "tenant") and **Hari** (the bank clerk / staff). Define every new word once.
- **No personal details.** This project is published under the organisation name only. Never put a real person's name, email, username, phone number or machine path in code, docs, commits or screenshots. Commits use the repo's configured author; do not change it, and do not add `Co-Authored-By` trailers.
- **No secrets.** Never commit keys, tokens, `.env` files or real customer data. Use `.env.example`.
- **Small, tested changes.** Add or update a test with every behaviour change. Do not skip or weaken tests to make them pass; fix the cause.
- **Ask before anything irreversible or outward-facing:** deleting or recreating repositories, force-pushing, changing branch protection, publishing, sending messages, spending money.
- **Security problems** go to the process in `SECURITY.md`, never into public issues or pull requests.

