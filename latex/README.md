# LaTeX version of the architecture diagrams

`architecture.pdf` is a 15-page picture book of the whole architecture (system context, layers, deployment, request
pipeline, a transfer, two-factor sign-in, a payout, its states, the webhook outbox, test vs live, the hash chain,
background jobs, the Flutter app, and how the database tables connect). Each picture has a plain-words caption.

| File | What it is |
|---|---|
| `architecture.tex` | The document: one TikZ picture per page. Edit this to change a picture. |
| `preamble.tex` | Shared colours and styles (the Aurora palette) and the sequence-diagram helpers `\msg` and `\ret`. |
| `er-diagram.tex` | **Generated** by `tools/latex_er.py` from the database migrations. Do not edit by hand. |
| `architecture.pdf` | The built result. |

## Build
Needs a LaTeX install with TikZ (TeX Live: `texlive-pictures`, `texlive-latex-extra`).
```bash
python3 tools/latex_er.py ~/bank-repos      # refresh the table diagram from the migrations
cd latex && pdflatex architecture.tex
```

## Use one picture inside your own paper
Copy the `tikzpicture` you want and put `\input{preamble}`-style settings (the `\tikzset{...}` block and the colours) in your own preamble.
The same pictures also exist as Mermaid text in `developer/10-architecture-diagrams.md` and as PNG files in `diagrams/`.
