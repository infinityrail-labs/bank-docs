#!/usr/bin/env python3
"""Turns the database migration files into a plain-words guide.   python3 tools/db_doc.py ~/bank-repos > developer/06-database-guide.md

It lists every table with its columns, what each column holds (from the comments in the migration), the rules the
database enforces by itself, and later changes. Honest note: it reads the SQL text with simple patterns."""
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").expanduser() / "bank-platform" / "migrations"

TYPES = {
    "uuid": "an id (a long unique code)", "text": "text", "bigint": "a whole number (large)", "integer": "a whole number",
    "boolean": "yes or no", "jsonb": "structured data (JSON)", "bytea": "raw bytes", "smallint": "a small whole number",
}


def plain_type(t):
    base = t.split("(")[0].lower()
    return TYPES.get(base, t)


def rules(line):
    found = []
    up = line.upper()
    if "PRIMARY KEY" in up: found.append("unique id of the row")
    if "NOT NULL" in up: found.append("must be filled")
    if re.search(r"\bUNIQUE\b", up): found.append("no duplicates allowed")
    m = re.search(r"REFERENCES\s+(\w+)", line, re.I)
    if m: found.append(f"points to a row in `{m.group(1)}`")
    m = re.search(r"CHECK\s*\((.*?)\)(?:\s*,|\s*--|\s*$)", line, re.I)
    if m: found.append(f"database refuses unless `{m.group(1).strip()}`")
    m = re.search(r"DEFAULT\s+([^\s,]+)", line, re.I)
    if m: found.append(f"starts as `{m.group(1)}`")
    return found


def parse(path):
    tables, alters, extras = [], [], []
    lines = path.read_text().split("\n")
    section = ""
    continuing = False
    i = 0
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if stripped.startswith("--") and not line.startswith("    "):
            text = re.sub(r"^--\s*[-=]*\s*", "", stripped)
            text = re.sub(r"\s*[-=]{3,}\s*$", "", text).strip()
            if text:
                # Consecutive comment lines form one sentence; a blank line starts a new one.
                section = (section + " " + text) if continuing else text
            continuing = True
        elif not stripped.startswith("--"):
            continuing = False if not stripped else continuing
        m = re.match(r"CREATE TABLE (?:IF NOT EXISTS )?(\w+)\s*\(", line, re.I)
        if m:
            cols, pending = [], []
            i += 1
            while i < len(lines) and not lines[i].strip().startswith(");"):
                l = lines[i]
                s = l.strip()
                if s.startswith("--"):
                    pending.append(re.sub(r"^--\s*", "", s))
                elif s:
                    code, _, comment = s.partition("--")
                    code = code.rstrip().rstrip(",")
                    parts = code.split(None, 2)
                    if parts and parts[0].upper() not in ("PRIMARY", "UNIQUE", "CHECK", "FOREIGN", "CONSTRAINT"):
                        note = " ".join(pending + ([comment.strip()] if comment.strip() else []))
                        cols.append((parts[0], plain_type(parts[1]) if len(parts) > 1 else "", rules(code), note, (parts[1].split("(")[0].lower() if len(parts) > 1 else "text"), code))
                        pending = []
                    else:
                        extras.append(f"`{m.group(1)}`: `{code}`")
                i += 1
            tables.append((m.group(1), section, cols))
        else:
            a = re.match(r"ALTER TABLE (\w+)", line, re.I)
            if a:
                block = line
                while ";" not in block and i + 1 < len(lines):
                    i += 1
                    block += "\n" + lines[i]
                for add in re.findall(r"ADD COLUMN\s+(\w+)\s+([^\n,;]+?)(?:,|;|\s*--|\n)", block, re.I):
                    alters.append((a.group(1), add[0], plain_type(add[1].split()[0]), rules(add[1])))
            x = re.match(r"CREATE (?:UNIQUE )?INDEX (\w+) ON (\w+)", line, re.I)
            if x:
                extras.append(f"index `{x.group(1)}` on `{x.group(2)}`")
            t = re.match(r"CREATE TRIGGER (\w+)", line, re.I)
            if t:
                extras.append(f"trigger `{t.group(1)}` (a rule the database runs by itself)")
        i += 1
    return tables, alters, extras



def er_diagrams(parsed):
    """Mermaid entity-relationship diagrams made from the REFERENCES in the migrations."""
    rel_lines, group_tables = [], []
    tables = {}
    for fname, (tbls, _, _) in parsed.items():
        for name, section, cols in tbls:
            tables[name] = (fname, cols)
    for name, (fname, cols) in tables.items():
        for col, _k, _r, _n, _raw, code in cols:
            m = re.search(r"REFERENCES\s+(\w+)", code, re.I)
            if m and m.group(1) in tables:
                rel_lines.append(f'    {m.group(1)} ||--o{{ {name} : "{col}"')
    for fname, (_t, alters, _e) in parsed.items():  # links added later with ALTER TABLE ... ADD COLUMN
        for t, c, _k, rs in alters:
            for r in rs:
                m = re.match(r"points to a row in `(\w+)`", r)
                if m and m.group(1) in tables and t in tables:
                    rel_lines.append(f'    {m.group(1)} ||--o{{ {t} : "{c}"')
    out = []
    out.append("## How the tables connect")
    out.append("")
    out.append("Each line means **one row on the left is pointed at by many rows on the right**. For example one `users` row has many `accounts`. The label is the column that holds the pointer.")
    out.append("")
    out.append("```mermaid")
    out.append("erDiagram")
    out.extend(rel_lines)
    out.append("```")
    out.append("")
    groups = [
        ("Customers, accounts and the ledger", ["users", "auth_sessions", "accounts", "blocks", "chain_head", "transfers", "exchange_rates", "chain_anchors", "recovery_codes", "mfa_challenges"]),
        ("Money in: UPI and cards", ["payment_sessions", "unmatched_confirmations", "card_payments", "refunds", "disputes", "receivables", "settlement_lines", "admin_audit"]),
        ("The platform for companies", ["tenants", "api_keys", "payouts", "collections", "webhook_events", "tenant_fees", "fee_ledger", "rail_routes"]),
    ]
    for title, names in groups:
        out.append(f"### {title}")
        out.append("")
        out.append("```mermaid")
        out.append("erDiagram")
        for n in names:
            if n not in tables:
                continue
            out.append(f"    {n} {{")
            shown = 0
            for col, _k, rs, _n, raw, code in tables[n][1]:
                key = " PK" if "PRIMARY KEY" in code.upper() else (" FK" if "REFERENCES" in code.upper() else "")
                raw = raw if re.fullmatch(r"[a-z0-9_]+", raw) else "text"
                out.append(f"        {raw} {col}{key}")
                shown += 1
                if shown >= 9:
                    break
            out.append("    }")
        for line in rel_lines:
            a, b = re.findall(r"(\w+) \|\|--o\{ (\w+)", line)[0]
            if a in names and b in names:
                out.append(line)
        out.append("```")
        out.append("")
    return out


def main():
    files = sorted(ROOT.glob("*.sql"))
    out = []
    w = out.append
    w("# Database guide: the filing cabinets")
    w("")
    w(f"*Generated on {date.today().isoformat()} by `tools/db_doc.py` from `bank-platform/migrations/`. Run it again after a new migration.*")
    w("")
    w("The bank keeps everything in **PostgreSQL**. Think of each **table** as a filing cabinet drawer, each **row** as one card in it,")
    w("and each **column** as one line written on every card. A **migration** is a numbered, one-way change to the drawers, applied in order.")
    w("")
    w("Why this matters: many safety rules live **in the database itself**. For example it refuses a negative balance and refuses to edit")
    w("the ledger, so even a bug in the code cannot break those rules.")
    w("")
    all_tables = []
    parsed = {}
    for f in files:
        parsed[f.name] = parse(f)
        for name, section, cols in parsed[f.name][0]:
            all_tables.append((name, section, f.name, len(cols)))
    w(f"## All {len(all_tables)} tables at a glance")
    w("")
    w("| Table | What it is for | Made in | Columns |")
    w("|---|---|---|---:|")
    for name, section, fname, n in all_tables:
        w(f"| `{name}` | {section} | `{fname}` | {n} |")
    w("")
    out.extend(er_diagrams(parsed))
    for f in files:
        tables, alters, extras = parsed[f.name]
        w(f"## `{f.name}`")
        w("")
        for name, section, cols in tables:
            w(f"### `{name}`" + (f": {section}" if section else ""))
            w("")
            w("| Column | Holds | Rules | Note |")
            w("|---|---|---|---|")
            for col, kind, rs, note, _raw, _code in cols:
                w(f"| `{col}` | {kind} | {'; '.join(rs)} | {note} |")
            w("")
        if alters:
            w("**Added to existing tables**")
            w("")
            w("| Table | New column | Holds | Rules |")
            w("|---|---|---|---|")
            for t, c, k, rs in alters:
                w(f"| `{t}` | `{c}` | {k} | {'; '.join(rs)} |")
            w("")
        if extras:
            w("**Also in this file:** " + "; ".join(extras))
            w("")
    print("\n".join(out))


main()
