#!/usr/bin/env python3
"""Builds the PDF books from the Markdown pages.   python3 tools/make_pdf.py

Output (in pdf/):
  infinity-rail-developer-handbook.pdf   the whole developer handbook: big picture, every layer, database, glossary, recipes, API list, code map
  infinity-rail-tutorials.pdf            the tutorials for customers, companies and bank staff (and the overview pages)

Needs: pip install markdown playwright, and Google Chrome (it prints the pages to PDF). No internet is needed.
Run the other generators first (code_stats, db_doc, api_list, layer_docs, render_diagrams) so the pages and pictures are current."""
import html
import re
from datetime import date
from pathlib import Path

import markdown
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "pdf"
D = ROOT / "developer"
L = D / "layers"
G = ROOT / "guides"

HANDBOOK = [
    D / "README.md", G / "ramu-somu-hari.md", D / "01-big-picture.md", D / "10-architecture-diagrams.md",
    L / "README.md", *(L / f"{n}.md" for n in ["b1-startup", "b2-http", "b3-rules", "b4-security", "b5-money-in", "b6-platform", "b7-rails", "b8-integrity", "b9-database", "o1-operations",
                                                "a1-api", "a2-state", "a3-theme", "a4-screens", "a5-widgets", "a6-startup", "a7-tests", "c1-consoles", "s1-sdks"]),
    D / "03-backend-walkthrough.md", D / "04-app-walkthrough.md", D / "05-consoles-walkthrough.md",
    D / "06-database-guide.md", D / "07-glossary.md", D / "08-how-to-change-things.md", D / "09-api-cheatsheet.md", D / "02-code-map.md",
]
TUTORIALS = [G / "ramu-somu-hari.md", G / "tutorial-customer.md", G / "tutorial-company.md", G / "tutorial-operator.md", G / "customer-app.md", G / "client-integration.md", G / "operator-console.md", G / "how-the-code-works.md"]

CSS = """
@page { size: A4; margin: 16mm 15mm 18mm 15mm; }
* { box-sizing: border-box; }
body { font: 10pt/1.5 'Inter', 'DejaVu Sans', 'Noto Sans', Arial, sans-serif; color: #0f172a; }
h1 { font-size: 22pt; margin: 0 0 6mm; padding-bottom: 3mm; border-bottom: 2px solid #7c3aed; page-break-before: always; page-break-after: avoid; }
h1.first { page-break-before: avoid; }
h2 { font-size: 15pt; margin: 8mm 0 3mm; color: #5b21b6; page-break-after: avoid; }
h3 { font-size: 12pt; margin: 6mm 0 2mm; page-break-after: avoid; }
h4 { font-size: 10.5pt; margin: 4mm 0 1mm; page-break-after: avoid; }
p { margin: 0 0 3mm; } li { margin: 0 0 1mm; }
a { color: #6d28d9; text-decoration: none; }
code { font: 8.6pt/1.35 'DejaVu Sans Mono', 'Noto Sans Mono', monospace; background: #f1f5f9; padding: 0 1.2mm; border-radius: 1mm; word-break: break-word; }
pre { background: #0f172a; color: #e2e8f0; padding: 3mm; border-radius: 2mm; white-space: pre-wrap; word-break: break-word; page-break-inside: avoid; font-size: 8.2pt; }
pre code { background: none; color: inherit; padding: 0; font-size: inherit; }
table { border-collapse: collapse; width: 100%; margin: 0 0 4mm; font-size: 8.8pt; table-layout: auto; }
th, td { border: 0.3mm solid #cbd5e1; padding: 1.4mm 2mm; text-align: left; vertical-align: top; word-break: break-word; }
th { background: #ede9fe; font-weight: 650; }
tr { page-break-inside: avoid; }
blockquote { margin: 0 0 3mm; padding: 2mm 4mm; border-left: 1.2mm solid #14b8a6; background: #f0fdfa; }
img { max-width: 100%; height: auto; }
details { display: none; }
hr { border: 0; border-top: 0.3mm solid #cbd5e1; margin: 5mm 0; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center; page-break-after: always; }
.cover h1 { font-size: 34pt; border: 0; page-break-before: avoid; margin: 0 0 4mm; }
.cover .sub { font-size: 16pt; color: #475569; margin-bottom: 14mm; }
.cover .bar { height: 3mm; width: 60mm; background: linear-gradient(90deg, #14b8a6, #7c3aed, #d946ef); margin-bottom: 8mm; }
.cover .note { font-size: 9.5pt; color: #475569; max-width: 140mm; }
.toc { page-break-after: always; } .toc h1 { page-break-before: avoid; } .toc li { font-size: 10pt; margin-bottom: 1.2mm; }
"""


def slug(path):
    rel = path.relative_to(ROOT).with_suffix("")
    return "doc-" + re.sub(r"[^a-zA-Z0-9]+", "-", str(rel)).strip("-")


def title_of(text, path):
    m = re.search(r"^#\s+(.*)$", text, re.M)
    return re.sub(r"[`*]", "", m.group(1)).strip() if m else path.stem


def tidy(text):
    """Python-Markdown (unlike GitHub) needs a blank line before a list or a table that follows a paragraph. Add them."""
    out, fence = [], False
    list_item = re.compile(r"^\s*(?:[-*+]|\d+\.)\s+")
    for line in text.split("\n"):
        if line.strip().startswith("```"):
            fence = not fence
        prev = out[-1] if out else ""
        if not fence and prev.strip():
            starts_list = bool(list_item.match(line)) and not line.startswith("    ")
            starts_table = line.lstrip().startswith("|") and not prev.lstrip().startswith("|")
            prev_is_list = bool(list_item.match(prev)) or prev.startswith("  ")
            if (starts_list and not prev_is_list and not prev.lstrip().startswith("|")) or starts_table:
                out.append("")
        out.append(line)
    return "\n".join(out)


def render(path, known):
    text = tidy(path.read_text())
    title = title_of(text, path)
    # The Mermaid source lives inside <details> (hidden in the PDF, the picture shows instead). A bare Mermaid block
    # that was never turned into a picture would print as code, which is fine.
    html_body = markdown.markdown(text, extensions=["tables", "fenced_code", "sane_lists", "md_in_html"])
    base = path.parent

    def fix_src(m):  # pictures: relative path to a file:// address
        src = m.group(2)
        if re.match(r"(https?:|data:|file:)", src):
            return m.group(0)
        return f'{m.group(1)}{(base / src).resolve().as_uri()}"'

    html_body = re.sub(r'(<img[^>]*?src=")([^"]+)"', fix_src, html_body)

    def fix_href(m):  # links between pages: jump inside the book when the page is part of it
        target = m.group(2)
        if re.match(r"(https?:|mailto:|#)", target):
            return m.group(0)
        file_part, _, frag = target.partition("#")
        resolved = (base / file_part).resolve() if file_part else path
        if resolved in known:
            return f'{m.group(1)}#{slug(resolved)}"'
        return m.group(0)

    html_body = re.sub(r'(<a[^>]*?href=")([^"]+)"', fix_href, html_body)
    html_body = html_body.replace("<h1>", f'<h1 id="{slug(path)}">', 1)
    return title, html_body


def build(name, pages, heading, subtitle, note):
    known = {p.resolve() for p in pages}
    parts, toc = [], []
    for i, p in enumerate(pages):
        title, body = render(p, known)
        toc.append((slug(p), title))
        parts.append(body)
    cover = (f'<div class="cover"><div class="bar"></div><h1 class="first">{html.escape(heading)}</h1><div class="sub">{html.escape(subtitle)}</div>'
             f'<div class="note">{note}<br><br>Made {date.today().isoformat()} from the repository <b>bank-docs</b>. '
             f'No real bank is connected: live mode moves no money.</div></div>')
    toc_html = '<div class="toc"><h1>Contents</h1><ol>' + "".join(f'<li><a href="#{s}">{html.escape(t)}</a></li>' for s, t in toc) + "</ol></div>"
    doc = f"<!doctype html><html><head><meta charset='utf-8'><title>{html.escape(heading)}</title><style>{CSS}</style></head><body>{cover}{toc_html}{''.join(parts)}</body></html>"
    page_html = ROOT / f".{name}.html"
    page_html.write_text(doc)
    OUT.mkdir(exist_ok=True)
    pdf = OUT / f"{name}.pdf"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)
        page = browser.new_page()
        page.goto(page_html.as_uri())
        page.wait_for_load_state("load")
        page.pdf(path=str(pdf), format="A4", print_background=True, display_header_footer=True, outline=True, tagged=True,
                 header_template="<span></span>",
                 footer_template="<div style=\"font:8px sans-serif;color:#64748b;width:100%;text-align:center\">" + html.escape(heading) + " &nbsp;|&nbsp; <span class=\"pageNumber\"></span> / <span class=\"totalPages\"></span></div>",
                 margin={"top": "16mm", "bottom": "18mm", "left": "15mm", "right": "15mm"})
        browser.close()
    page_html.unlink()
    print("wrote", pdf, f"({pdf.stat().st_size // 1024} KB, {len(pages)} pages of Markdown)")


if __name__ == "__main__":
    build("infinity-rail-developer-handbook", HANDBOOK, "Infinity Rail: Developer Handbook",
          "Every layer explained, in plain words", "Big picture, every layer of the backend, the customer app, the web consoles and the SDKs, the database in plain words, a glossary, step-by-step recipes, all 100 endpoints, and the numbers of the code.")
    build("infinity-rail-tutorials", TUTORIALS, "Infinity Rail: Tutorials",
          "For customers, companies and bank staff", "Step-by-step tutorials with pictures: using the app, sending a first payout through the API, and running the operator console.")
