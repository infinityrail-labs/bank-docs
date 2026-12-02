#!/usr/bin/env python3
"""Builds one documentation page PER LAYER, mixing hand-written explanations with reference tables measured from the code.

    python3 tools/layer_docs.py ~/bank-repos

Input : developer/layers/_src/*.md      (hand-written; contain {{PLACEHOLDERS}})
Output: developer/layers/*.md           (the finished pages)

Placeholders (each is replaced by a table or list made from the real code, so it can never go stale):
  {{STATS}}      the layer's numbers: files, lines, functions, decisions, loops, tests...
  {{FILES}}      every file with its own numbers and what it says it is for
  {{TYPES}}      the types (struct / enum / trait / class) with their one-line explanation
  {{FUNCTIONS}}  the public functions of each file with their one-line explanation
  {{ERRORS}}     the failures this layer can raise, with the sentence a person sees and the HTTP status
  {{TABLES}}     the database tables this layer reads or changes
  {{TESTS}}      the tests, as sentences (they read like promises)
Honest note: made by pattern matching on the text, not by a compiler, so numbers are close, not exact."""
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else "~/bank-repos").expanduser()
sys.argv = [sys.argv[0], str(ROOT)]
sys.path.insert(0, str(HERE))
import code_stats as cs  # noqa: E402

DOCS = HERE.parent / "developer" / "layers"
SRC = DOCS / "_src"

# id -> (repo, language, path prefixes)
LAYERS = {
    "b1-startup": ("bank-platform", "rust", ["src/main.rs"]),
    "b2-http": ("bank-platform", "rust", ["src/routes/", "src/api_v1.rs", "src/ui.rs"]),
    "b3-rules": ("bank-platform", "rust", ["src/bank.rs", "src/controls.rs", "src/currency.rs", "src/models.rs", "src/errors.rs"]),
    "b4-security": ("bank-platform", "rust", ["src/auth.rs", "src/security.rs", "src/reset.rs", "src/notify.rs", "src/ratelimit.rs", "src/audit.rs"]),
    "b5-money-in": ("bank-platform", "rust", ["src/payments.rs", "src/upi.rs", "src/cards", "src/receivables.rs", "src/review.rs"]),
    "b6-platform": ("bank-platform", "rust", ["src/tenant/", "src/webhooks.rs"]),
    "b7-rails": ("bank-platform", "rust", ["src/rails/"]),
    "b8-integrity": ("bank-platform", "rust", ["src/chain.rs", "src/metrics.rs", "src/worker.rs"]),
    "a1-api": ("bank-app", "dart", ["lib/api/"]),
    "a2-state": ("bank-app", "dart", ["lib/state/", "lib/storage/"]),
    "a3-theme": ("bank-app", "dart", ["lib/theme/"]),
    "a4-screens": ("bank-app", "dart", ["lib/ui/login_screen", "lib/ui/home_shell", "lib/ui/dashboard", "lib/ui/accounts_page", "lib/ui/send_money", "lib/ui/add_money", "lib/ui/settings_page", "lib/ui/command_palette", "lib/ui/security"]),
    "a5-widgets": ("bank-app", "dart", ["lib/ui/aurora", "lib/ui/widgets", "lib/ui/common", "lib/ui/txn_row", "lib/ui/insights"]),
    "a6-startup": ("bank-app", "dart", ["lib/main.dart"]),
    "a7-tests": ("bank-app", "dart", ["test/"]),
    "c1-consoles": ("bank-platform", "js", ["ui/"]),
}


# ---------------------------------------------------------------- reading the code
def files_of(layer):
    repo, lang, prefixes = LAYERS[layer]
    base = ROOT / repo
    out = []
    for path in sorted(base.rglob("*")):
        if not path.is_file():
            continue
        rel = str(path.relative_to(base))
        if any(part in rel.split("/") for part in ("build", ".dart_tool", "target", "node_modules", ".git")):
            continue
        suffix = {"rust": ".rs", "dart": ".dart", "js": None}[lang]
        if lang == "js":
            if path.suffix not in (".js", ".css", ".html"):
                continue
        elif path.suffix != suffix:
            continue
        if any(rel.startswith(p) for p in prefixes):
            out.append((rel, path))
    return out


def doc_before(raw, pos):
    """The first line of the `///` (or `/** */`) comment sitting just above position `pos`."""
    head = raw[:pos].rstrip().split("\n")
    lines = []
    for line in reversed(head):
        t = line.strip()
        if t.startswith("///"):
            lines.append(t[3:].strip())
        elif t.startswith(("#[", "@")):
            continue
        else:
            break
    lines.reverse()
    text = " ".join(l for l in lines if l)
    if not text:
        m = re.search(r"/\*\*(.*?)\*/\s*$", raw[:pos], re.S)
        if m:
            text = re.sub(r"\s*\n\s*\*?\s*", " ", m.group(1)).strip()
    first = re.split(r"(?<=[.!?])\s", text, maxsplit=1)[0] if text else ""
    return first.replace("|", "/")


def production_part(raw):
    inline = re.search(r"#\[cfg\(test\)\]\s*\n\s*mod\s+\w+\s*\{", raw)
    return raw[: inline.start()] if inline else raw


def is_test_file(path):
    return path.name in ("tests.rs", "testutil.rs", "test_support.rs")


# ---------------------------------------------------------------- the pieces
def analyse(layer):
    repo, lang, _ = LAYERS[layer]
    rows = []
    for rel, path in files_of(layer):
        if lang == "rust":
            c, longest = cs.analyse_rust(path, rel)
        elif lang == "dart":
            c, longest = cs.analyse_dart(path, rel)
        else:
            c, longest = cs.analyse_js(path, rel) if path.suffix == ".js" else (defaultdict(int, files=1, lines=len(path.read_text().split("\n")), code=len(path.read_text().split("\n"))), [])
        rows.append((rel, path, c, longest))
    return rows


def fmt(n):
    return f"{n:,}"


def stats_block(layer, rows):
    repo, lang, _ = LAYERS[layer]
    keys = ["files", "lines", "code", "comment", "functions", "async_functions", "ifs", "matches", "match_arms", "switches", "ternaries",
            "for_loops", "while_loops", "plain_loops", "iterator_steps", "structs", "enums", "traits", "classes", "sql_queries", "tests", "awaits"]
    t = {k: sum(r[2].get(k, 0) for r in rows) for k in keys}
    nest = max((r[2].get("nesting", 0) for r in rows), default=0)
    loops = t["for_loops"] + t["while_loops"] + t["plain_loops"]
    types = t["structs"] + t["enums"] + t["traits"] + t["classes"]
    longest = sorted((l for r in rows for l in r[3]), key=lambda x: -x[3])[:3]
    lines = ["| Measure | Number |", "|---|---:|",
             f"| Files | {fmt(t['files'])} |", f"| Lines in total | {fmt(t['lines'])} |", f"| Lines of real code | {fmt(t['code'])} |",
             f"| Lines of comments (explanations) | {fmt(t['comment'])} |", f"| Functions | {fmt(t['functions'])} |"]
    if lang == "rust":
        lines.append(f"| Functions that wait (`async`) | {fmt(t['async_functions'])} |")
    lines += [f"| Decisions: `if` | {fmt(t['ifs'])} |"]
    if lang == "rust":
        lines.append(f"| Decisions: `match` blocks, with their branches | {fmt(t['matches'])}, {fmt(t['match_arms'])} branches |")
    if lang == "dart":
        lines.append(f"| Decisions: `switch` blocks | {fmt(t['switches'])} |")
    if lang in ("dart", "js"):
        lines.append(f"| Decisions: one-line `a ? b : c` | {fmt(t['ternaries'])} |")
    lines += [f"| Loops (`for` + `while` + `loop`) | {fmt(loops)} |", f"| Hidden loops (`.map`, `.filter`, ...) | {fmt(t['iterator_steps'])} |"]
    if lang in ("rust", "dart"):
        lines.append(f"| Types you can create | {fmt(types)} |")
    if lang == "rust":
        lines.append(f"| Database questions (`sqlx::query`) | {fmt(t['sql_queries'])} |")
    lines += [f"| Automated tests | {fmt(t['tests'])} |", f"| Deepest `{{ }}` nesting in any file | {nest} |"]
    if longest:
        lines.append("| Longest functions | " + "; ".join(f"`{n}` ({length} lines)" for n, _, _, length in longest) + " |")
    return "\n".join(lines)


def files_block(layer, rows):
    out = ["| File | Lines | Functions | `if` | Loops | Tests | What it says it is for |", "|---|---:|---:|---:|---:|---:|---|"]
    for rel, path, c, _ in rows:
        kind = {"rust": "rust", "dart": "dart", "js": "js"}[LAYERS[layer][1]]
        purpose, _names = cs.purpose_and_names(path, kind) if path.suffix in (".rs", ".dart", ".js") else ("", [])
        loops = c.get("for_loops", 0) + c.get("while_loops", 0) + c.get("plain_loops", 0)
        out.append(f"| `{rel}` | {fmt(c.get('lines', 0))} | {c.get('functions', 0)} | {c.get('ifs', 0)} | {loops} | {c.get('tests', 0)} | {purpose.replace('|', '/')} |")
    return "\n".join(out)


def types_block(layer, rows):
    lang = LAYERS[layer][1]
    out = []
    for rel, path, c, _ in rows:
        raw = path.read_text(errors="ignore")
        body = production_part(raw) if lang == "rust" else raw
        found = []
        if lang == "rust":
            for m in re.finditer(r"\bpub(?:\([a-z]+\))?\s+(struct|enum|trait)\s+(\w+)", body):
                found.append((m.group(1), m.group(2), doc_before(body, m.start())))
        elif lang == "dart":
            for m in re.finditer(r"^(?:abstract\s+|final\s+)?(class|enum|mixin|typedef)\s+([A-Z]\w+)", body, re.M):
                found.append((m.group(1), m.group(2), doc_before(body, m.start())))
        if found:
            out.append(f"**`{rel}`**")
            out.append("")
            for kind, name, doc in found:
                out.append(f"- `{kind} {name}`" + (f": {doc}" if doc else ""))
            out.append("")
    return "\n".join(out) if out else "*This layer defines no types of its own.*"


def functions_block(layer, rows):
    lang = LAYERS[layer][1]
    out = []
    for rel, path, c, _ in rows:
        if is_test_file(path):
            continue
        raw = path.read_text(errors="ignore")
        body = production_part(raw) if lang == "rust" else raw
        found = []
        if lang == "rust":
            for m in re.finditer(r"\bpub(?:\([a-z]+\))?\s+((?:async\s+)?fn\s+\w+[^{;]*)", body):
                sig = re.sub(r"\s+", " ", m.group(1)).strip().rstrip(",")
                sig = re.sub(r"\(\s+", "(", sig)
                sig = re.sub(r",\s*\)", ")", sig)
                found.append((sig, doc_before(body, m.start())))
        elif lang == "dart":
            pat = r"^\s*(?:static\s+)?((?:Future<[^=;{]*?>|Future|Stream<[^=;{]*?>|void|bool|int|double|String\??|Widget|[A-Z]\w*(?:<[^=;{]*?>)?\??)\s+(?!_)[a-z]\w*\s*\([^)]*\))\s*(?:async\s*)?(?:\{|=>)"
            boilerplate = {"toString", "build", "createState", "dispose", "initState", "paint", "shouldRepaint", "didChangeAppLifecycleState"}
            for m in re.finditer(pat, body, re.M):
                sig = re.sub(r"\(\s+", "(", re.sub(r"\s+", " ", m.group(1)))
                if re.search(r"\b(\w+)\s*\(", sig) and re.search(r"\b(\w+)\s*\(", sig).group(1) in boilerplate:
                    continue  # plumbing every Flutter class has; it says nothing about this app
                found.append((sig, doc_before(body, m.start())))
        elif lang == "js":
            for m in re.finditer(r"(UI\.\w+)\s*=\s*(?:async\s+)?(?:function\s*)?(\([^)]*\))?", body):
                found.append((m.group(1) + (m.group(2) or ""), doc_before(body, m.start())))
        seen, unique = set(), []
        for sig, doc in found:  # an interface and its implementation list the same signature twice
            if sig not in seen:
                seen.add(sig)
                unique.append((sig, doc))
        found = unique
        if found:
            out.append(f"**`{rel}`**")
            out.append("")
            for sig, doc in found:
                out.append(f"- `{sig}`" + (f": {doc}" if doc else ""))
            out.append("")
    return "\n".join(out) if out else "*No public functions here.*"


_ERRORS = None


def error_catalogue():
    """variant -> (sentence, http status) parsed from errors.rs."""
    global _ERRORS
    if _ERRORS:
        return _ERRORS
    text = (ROOT / "bank-platform" / "src" / "errors.rs").read_text()
    sentences = dict(re.findall(r'BankError::(\w+)\s*=>\s*"([^"]*)"', text))
    status = {}
    for group, code in re.findall(r"((?:BankError::\w+\s*\|?\s*)+)=>\s*\{?\s*StatusCode::(\w+)", text):
        for name in re.findall(r"BankError::(\w+)", group):
            status[name] = code
    _ERRORS = (sentences, status)
    return _ERRORS


PRETTY = {"BAD_REQUEST": "400", "UNAUTHORIZED": "401", "FORBIDDEN": "403", "NOT_FOUND": "404", "CONFLICT": "409", "UNPROCESSABLE_ENTITY": "422",
          "TOO_MANY_REQUESTS": "429", "INTERNAL_SERVER_ERROR": "500", "BAD_GATEWAY": "502", "SERVICE_UNAVAILABLE": "503"}


def errors_block(layer, rows):
    if LAYERS[layer][1] != "rust":
        return "*Failures here are shown to the person as plain sentences; see the notes above.*"
    sentences, status = error_catalogue()
    counts, where = Counter(), defaultdict(set)
    for rel, path, c, _ in rows:
        if path.name == "errors.rs":
            continue  # that file DEFINES the failures; it does not raise them
        body = production_part(path.read_text(errors="ignore"))
        for name in re.findall(r"BankError::(\w+)", body):
            if name in sentences:  # a real failure, not a helper such as `BankError::from`
                counts[name] += 1
                where[name].add(Path(rel).name)
    if not counts:
        return "*This layer does not raise named failures itself.*"
    out = ["| Failure | What the person reads | HTTP | Raised how often, in which files |", "|---|---|---:|---|"]
    for name, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        code = PRETTY.get(status.get(name, "BAD_REQUEST"), "400")
        out.append(f"| `{name}` | {sentences.get(name, '')} | {code} | {n}: {', '.join(f'`{w}`' for w in sorted(where[name]))} |")
    return "\n".join(out)


def table_names():
    names = []
    for f in sorted((ROOT / "bank-platform" / "migrations").glob("*.sql")):
        names += re.findall(r"CREATE TABLE (\w+)", f.read_text(), re.I)
    return names


def tables_block(layer, rows):
    if LAYERS[layer][1] != "rust":
        return "*This layer never touches the database directly. It asks the server.*"
    known = set(table_names())
    counts, where = Counter(), defaultdict(set)
    for rel, path, c, _ in rows:
        body = production_part(path.read_text(errors="ignore"))
        for m in re.finditer(r'"([^"]*)"', body, re.S):
            q = m.group(1)
            if not re.search(r"\b(SELECT|INSERT|UPDATE|DELETE)\b", q):
                continue
            for t in re.findall(r"\b(?:FROM|JOIN|INTO|UPDATE)\s+(\w+)", q):
                if t in known:
                    counts[t] += 1
                    where[t].add(Path(rel).name)
    if not counts:
        return "*This layer does not read or change database tables.*"
    out = ["| Table | Queries | Files |", "|---|---:|---|"]
    for t, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        out.append(f"| `{t}` | {n} | {', '.join(f'`{w}`' for w in sorted(where[t]))} |")
    out.append("")
    out.append("What each table holds: [the database guide](../06-database-guide.md).")
    return "\n".join(out)


def sentence(name):
    return name.replace("_", " ").strip().capitalize()


def tests_block(layer, rows):
    lang = LAYERS[layer][1]
    out = []
    total = 0
    for rel, path, c, _ in rows:
        raw = path.read_text(errors="ignore")
        names = []
        if lang == "rust":
            names = [sentence(n) for n in re.findall(r"#\[(?:test|sqlx::test|tokio::test)\]\s*(?:#\[[^\]]*\]\s*)*(?:async\s+)?fn\s+(\w+)", raw)]
        elif lang == "dart":
            names = [n.replace("\\'", "'") for n in re.findall(r"\b(?:testWidgets|test)\(\s*'((?:[^'\\]|\\.)*)'", raw)] + re.findall(r'\b(?:testWidgets|test)\(\s*"((?:[^"\\]|\\.)*)"', raw)
        if names:
            total += len(names)
            out.append(f"**`{rel}`** ({len(names)})")
            out.append("")
            out += [f"- {n}" for n in names]
            out.append("")
    if not out:
        return "*The tests that cover this layer live in other files (see the neighbouring layers).*"
    return "\n".join(out)


ORDER = [("Backend (Rust)", ["b1-startup", "b2-http", "b3-rules", "b4-security", "b5-money-in", "b6-platform", "b7-rails", "b8-integrity"]),
         ("Customer app (Flutter)", ["a1-api", "a2-state", "a3-theme", "a4-screens", "a5-widgets", "a6-startup", "a7-tests"]),
         ("Web consoles", ["c1-consoles"])]


def index_block():
    """{{INDEX}}: one row per layer with its measured numbers and a link to its page."""
    out = []
    for group, ids in ORDER:
        out.append(f"### {group}")
        out.append("")
        out.append("| Layer | Files | Code lines | Functions | `if` | Loops | Tests |")
        out.append("|---|---:|---:|---:|---:|---:|---:|")
        for lid in ids:
            rows = analyse(lid)
            title = (SRC / f"{lid}.md").read_text().split("\n")[0].lstrip("# ").strip()
            title = re.sub(r"\s*\([^()]*(?:\([^()]*\)[^()]*)*\)\s*$", "", title)  # drop the trailing list of files
            t = lambda k: sum(r[2].get(k, 0) for r in rows)
            loops = t("for_loops") + t("while_loops") + t("plain_loops")
            out.append(f"| [{title}]({lid}.md) | {t('files')} | {fmt(t('code'))} | {t('functions')} | {t('ifs')} | {loops} | {t('tests')} |")
        out.append("")
    return "\n".join(out)


def migrations_block():
    out = ["| Migration | Tables | Indexes | Rules (`CHECK`) | Links (`REFERENCES`) | `UNIQUE` | Triggers | Lines |", "|---|---:|---:|---:|---:|---:|---:|---:|"]
    totals = [0] * 7
    for f in sorted((ROOT / "bank-platform" / "migrations").glob("*.sql")):
        body = "\n".join(l for l in f.read_text().split("\n") if not l.strip().startswith("--"))
        row = [len(re.findall(r"\bCREATE\s+TABLE\b", body, re.I)), len(re.findall(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", body, re.I)),
               len(re.findall(r"\bCHECK\b", body, re.I)), len(re.findall(r"\bREFERENCES\b", body, re.I)), len(re.findall(r"\bUNIQUE\b", body, re.I)),
               len(re.findall(r"\bCREATE\s+TRIGGER\b", body, re.I)), len(f.read_text().split("\n"))]
        totals = [a + b for a, b in zip(totals, row)]
        out.append(f"| `{f.name}` | " + " | ".join(str(n) for n in row) + " |")
    out.append("| **Total** | " + " | ".join(f"**{n}**" for n in totals) + " |")
    return "\n".join(out)


def tree_block(spec):
    """{{TREE:repo/path,repo/path2}}: every file under those paths (one table) with its line count."""
    files = []
    for one in spec.split(","):
        repo, _, sub = one.strip().partition("/")
        base = ROOT / repo / sub
        found = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file() and not any(x in p.parts for x in (".git", "node_modules", "__pycache__", "target", "build", ".dart_tool")))
        files += [(repo, p) for p in found]
    out = ["| File | Lines |", "|---|---:|"]
    for repo, p in files:
        try:
            n = len(p.read_text().split("\n"))
        except Exception:
            n = 0
        out.append(f"| `{p.relative_to(ROOT / repo)}` | {n:,} |")
    return "\n".join(out)


BLOCKS = {"STATS": stats_block, "FILES": files_block, "TYPES": types_block, "FUNCTIONS": functions_block, "ERRORS": errors_block, "TABLES": tables_block, "TESTS": tests_block}


def build(layer, source):
    rows = analyse(layer)
    text = source
    for key, fn in BLOCKS.items():
        text = text.replace("{{" + key + "}}", fn(layer, rows))
    return text


def main():
    DOCS.mkdir(parents=True, exist_ok=True)
    made = []
    for src in sorted(SRC.glob("*.md")):
        layer = src.stem
        if layer not in LAYERS:
            # pages without a code layer (database, operations, SDKs): copied as they are, with the date stamped
            text = src.read_text()
        else:
            text = build(layer, src.read_text())
        text = text.replace("{{DATE}}", date.today().isoformat()).replace("{{MIGRATIONS}}", migrations_block())
        if "{{INDEX}}" in text:
            text = text.replace("{{INDEX}}", index_block())
        text = re.sub(r"\{\{TREE:([^}]+)\}\}", lambda m: tree_block(m.group(1)), text)
        (DOCS / src.name).write_text(text)
        made.append(src.name)
    print(f"{len(made)} layer pages written to {DOCS}")


if __name__ == "__main__":
    main()
