"""Checks that every Mermaid diagram in developer/*.md is valid.  python3 tools/check_diagrams.py
Needs: pip install playwright, Google Chrome, and internet (it loads the Mermaid library from a public CDN in the browser)."""
import re, json, glob
from playwright.sync_api import sync_playwright
blocks=[]
for f in sorted(glob.glob('developer/*.md') + glob.glob('developer/layers/*.md') + ['guides/ramu-somu-hari.md']):
    for i,m in enumerate(re.findall(r"```mermaid\n(.*?)```", open(f).read(), re.S)):
        blocks.append((f"{f}#{i+1}", m))
html = "<html><body><script type='module'>import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10.9.1/dist/mermaid.esm.min.mjs'; mermaid.initialize({startOnLoad:false}); window.mm = mermaid; window.ready = true;</script></body></html>"
open('/tmp/mm.html','w').write(html)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path="/usr/bin/google-chrome", headless=True)
    pg = b.new_page()
    pg.goto("file:///tmp/mm.html")
    pg.wait_for_function("window.ready === true", timeout=30000)
    bad = 0
    for name, src in blocks:
        r = pg.evaluate("async (s) => { try { await window.mm.parse(s); return 'ok'; } catch (e) { return String(e.message || e).slice(0, 300); } }", src)
        print(("OK   " if r == 'ok' else "FAIL ") + name + ("" if r == 'ok' else "\n     " + r))
        bad += r != 'ok'
    print("failures:", bad, "of", len(blocks))
    b.close()
