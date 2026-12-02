#!/usr/bin/env python3
"""Writes PROJECT_STATUS.md from the organisation's GitHub Project board, so the page and the board cannot disagree.

    python3 tools/project_status.py            (needs the gh command-line tool, signed in with the `project` permission)
"""
import json
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWNER, NUMBER = "infinityrail-labs", "1"
PHASES = ["Now (Dec 2026)", "Next (Q1 2027)", "Later (Q2 2027)", "Outside code (long lead)"]


def board():
    raw = subprocess.run(["gh", "project", "item-list", NUMBER, "--owner", OWNER, "--limit", "200", "--format", "json"], capture_output=True, text=True, check=True).stdout
    return json.loads(raw)["items"]


def rows(items):
    return "\n".join(f"| {i['title']} | {i.get('area', '')} | {(i['content'].get('body') or '').replace('BLOCKED OUTSIDE CODE. ', '').replace('|', '/').replace(chr(10), ' ')} |" for i in items)


def main():
    items = board()
    done = [i for i in items if i.get("status") == "Done"]
    doing = [i for i in items if i.get("status") == "In Progress"]
    todo = [i for i in items if i.get("status") == "Todo"]
    outside = [i for i in todo if i.get("phase") == "Outside code (long lead)"]
    engineering = [i for i in todo if i.get("phase") != "Outside code (long lead)"]
    out = [f"# Project status: what is done and what remains", "",
           f"Last generated: {date.today()} from the organisation's GitHub Project board, \"Infinity Rail: status and roadmap\" (private to the organisation). Re-run `python3 tools/project_status.py` after changing the board.", "",
           "> **The honest summary:** the software is built, tested and published, but **no real bank is connected and live mode moves no money**. It is a sandbox platform, not a bank. The items under \"Needs people outside the code\" must happen before real money is ever involved.", "",
           f"## Done ({len(done)})", "", "| Item | Area | What it covers |", "|---|---|---|", rows(done), "",
           f"## In progress: partly done ({len(doing)})", "", "Each says what is finished and what is left.", "", "| Item | Area | Done and left |", "|---|---|---|", rows(doing), "",
           f"## Needs people outside the code ({len(outside)})", "", "These are not coding tasks. They need a partner bank, lawyers or auditors.", "", "| Item | Area | Why |", "|---|---|---|", rows(outside), "",
           f"## Remaining engineering and operations work ({len(engineering)})", "", "| Item | Area | Detail |", "|---|---|---|", rows(engineering), "",
           "## Proposed timeline", "",
           "These dates are a **proposal for planning**, not a promise. They assume one small team and ignore waiting time for banks, regulators and auditors. The same dates are on the board's **Timeline** view.", ""]
    for phase in PHASES:
        group = sorted([i for i in items if i.get("phase") == phase and i.get("status") != "Done"], key=lambda i: (i.get("start date") or "", i["title"]))
        if not group:
            continue
        out += [f"### {phase}", "", "| Item | Status | Area | Start | Target |", "|---|---|---|---|---|"]
        out += [f"| {i['title']} | {i.get('status', '')} | {i.get('area', '')} | {i.get('start date', '')} | {i.get('target date', '')} |" for i in group] + [""]
    out += ["## How to use this page", "", "Review the board, move items to In Progress and Done as work lands, then regenerate this page. If the page and the board disagree, the board is the live one.", ""]
    (ROOT / "PROJECT_STATUS.md").write_text("\n".join(out))
    print(f"{len(done)} done, {len(doing)} in progress, {len(todo)} todo ({len(outside)} need outside people)")


if __name__ == "__main__":
    main()
