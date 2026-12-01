#!/usr/bin/env python3
"""Turns every Mermaid diagram in developer/*.md into a PICTURE (PNG) and puts the picture on the page, with the Mermaid
source folded underneath. Why: some viewers cannot draw Mermaid ("Unable to render rich display"); a picture works
everywhere. GitHub still draws the source if you unfold it.

    python3 tools/render_diagrams.py

Run it AFTER regenerating the generated pages (code_stats / db_doc / api_list), because those write plain Mermaid blocks.
Needs: pip install playwright, Google Chrome, internet (loads the Mermaid library from a public CDN inside the browser)."""
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
PAGES = sorted((ROOT / "developer").glob("*.md")) + sorted((ROOT / "developer" / "layers").glob("*.md")) + [ROOT / "guides" / "ramu-somu-hari.md"]  # not _src: those are templates
OUT = ROOT / "diagrams"
MERMAID = "https://cdn.jsdelivr.net/npm/mermaid@11.4.0/dist/mermaid.esm.min.mjs"

WRAPPED = re.compile(r"(?:!\[[^\]]*\]\([^)]*\)\n\n)?<details><summary>Diagram source \(Mermaid\)</summary>\n\n```mermaid\n(.*?)```\n\n</details>", re.S)
BARE = re.compile(r"```mermaid\n(.*?)```", re.S)


def heading_before(text, pos):
    heads = re.findall(r"^#{1,4}\s+(.*)$", text[:pos], re.M)
    return re.sub(r"[`*]", "", heads[-1]).strip() if heads else "Diagram"


def main():
    OUT.mkdir(exist_ok=True)
    html = "<html><body style='margin:0;background:#fff'><div id='stage' style='display:inline-block;padding:24px;background:#fff'></div><script type='module'>" \
           f"import mermaid from '{MERMAID}'; mermaid.initialize({{startOnLoad:false, securityLevel:'strict', theme:'default', flowchart:{{htmlLabels:true}}}}); window.mm = mermaid; window.ready = true;</script></body></html>"
    stage = ROOT / ".render_stage.html"
    stage.write_text(html)
    done = 0
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)
        page = browser.new_page(viewport={"width": 1500, "height": 900}, device_scale_factor=2)
        page.goto(stage.as_uri())
        page.wait_for_function("window.ready === true", timeout=60000)
        for md in PAGES:
            text = md.read_text()
            text = WRAPPED.sub(lambda m: "```mermaid\n" + m.group(1) + "```", text)  # unwrap, so everything is refreshed
            n = 0

            def wrap(m):
                nonlocal n, done
                n += 1
                source = m.group(1)
                name = f"layer-{md.stem}-{n:02d}" if md.parent.name == "layers" else (f"story-{n:02d}" if md.stem == "ramu-somu-hari" else f"{md.stem}-{n:02d}")
                svg = page.evaluate("async ([id, s]) => (await window.mm.render(id, s)).svg", [f"d{n}", source])
                page.evaluate("(svg) => { const s = document.getElementById('stage'); s.innerHTML = svg; }", svg)
                (OUT / f"{name}.svg").write_text(svg)
                page.locator("#stage").screenshot(path=str(OUT / f"{name}.png"))
                done += 1
                caption = heading_before(text, m.start()).replace("[", "(").replace("]", ")")
                print("rendered", name)
                rel = os.path.relpath(OUT, md.parent).replace(os.sep, "/")
                return (f"![{caption}]({rel}/{name}.png)\n\n<details><summary>Diagram source (Mermaid)</summary>\n\n"
                        f"```mermaid\n{source}```\n\n</details>")

            new = BARE.sub(wrap, text)
            if new != text or n:
                md.write_text(new)
        browser.close()
    stage.unlink()
    print(f"{done} diagrams rendered into {OUT}")


main()
