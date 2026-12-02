#!/usr/bin/env python3
"""Counts what is in the code (files, lines, functions, types, loops, conditions, tests, layers) and writes a Markdown
report. Run:  python3 tools/code_stats.py ~/bank-repos > developer/02-code-map.md

HONEST NOTE: this reads the TEXT of the files with simple pattern matching. It does not understand the languages like a
compiler does, so every number is close but not exact (a keyword inside an odd string, or an unusual layout, can be
miscounted). Treat the numbers as a map, not an audit. Comments and string contents are removed before counting."""
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(sys.argv[1] if len(sys.argv) > 1 else ".").expanduser()

# ---------- which layer does a file belong to? (first match wins) ----------
RUST_LAYERS = [
    ("1  Start-up and wiring", ["src/main.rs"]),
    ("2  HTTP reception desk", ["src/routes/", "src/api_v1.rs", "src/ui.rs"]),
    ("3  Banking rules (the cashier)", ["src/bank.rs", "src/controls.rs", "src/currency.rs", "src/models.rs", "src/errors.rs"]),
    ("4  Security and records", ["src/auth.rs", "src/security.rs", "src/reset.rs", "src/notify.rs", "src/ratelimit.rs", "src/audit.rs"]),
    ("5  Money in: UPI, cards, owed money, review", ["src/payments.rs", "src/upi.rs", "src/cards", "src/receivables.rs", "src/review.rs"]),
    ("6  Platform for companies (tenants, payouts, webhooks)", ["src/tenant/", "src/webhooks.rs"]),
    ("7  Bank connections (rails)", ["src/rails/"]),
    ("8  Ledger integrity, monitoring, background jobs", ["src/chain.rs", "src/metrics.rs", "src/worker.rs"]),
    ("9  Test helpers", ["src/testutil.rs"]),
]
DART_LAYERS = [
    ("A  Talking to the bank (api)", ["lib/api/"]),
    ("B  What the app remembers (state, storage)", ["lib/state/", "lib/storage/"]),
    ("C  Look and feel (theme)", ["lib/theme/"]),
    ("D  Screens", ["lib/ui/login_screen", "lib/ui/home_shell", "lib/ui/dashboard", "lib/ui/accounts_page", "lib/ui/send_money", "lib/ui/add_money", "lib/ui/settings_page", "lib/ui/command_palette", "lib/ui/security"]),
    ("E  Reusable pieces (widgets, aurora)", ["lib/ui/aurora", "lib/ui/widgets", "lib/ui/common", "lib/ui/txn_row", "lib/ui/insights"]),
    ("F  Start-up", ["lib/main.dart"]),
    ("G  Tests", ["test/"]),
]
JS_LAYERS = [("Consoles (operator and client portal)", ["ui/"])]


def layer_of(rel, table):
    for name, prefixes in table:
        if any(rel.startswith(p) for p in prefixes):
            return name
    return "other"


# ---------- stripping comments and strings so keywords inside them are not counted ----------
def _blank(match, replacement):
    """What to leave behind: the replacement plus the same number of line breaks, so line numbers stay true."""
    return replacement + "\n" * match.group(0).count("\n")


# One left-to-right scan, so a quote inside a comment (or a comment sign inside a string) cannot confuse the next one.
_RUST_TOKENS = re.compile(
    r"""(?P<block>/\*.*?\*/)"""
    r"""|(?P<line>//[^\n]*)"""
    r"""|(?P<raw>r(?P<h>\#*)".*?"(?P=h))"""
    r"""|(?P<str>"(?:\\.|[^"\\])*")"""
    r"""|(?P<chr>'(?:\\.|[^'\\\n])')""",
    re.S,
)
_C_TOKENS = re.compile(
    r"""(?P<block>/\*.*?\*/)"""
    r"""|(?P<line>//[^\n]*)"""
    r"""|(?P<str>"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)""",
    re.S,
)


def strip_rust(src):
    return _RUST_TOKENS.sub(lambda m: _blank(m, "" if m.lastgroup in ("block", "line") else '""'), src)


def strip_c_like(src):
    return _C_TOKENS.sub(lambda m: _blank(m, "" if m.lastgroup in ("block", "line") else '""'), src)


def line_kinds(raw, lang):
    blank = sum(1 for l in raw.split("\n") if not l.strip())
    marker = ("//", "///", "//!") if lang in ("rust", "dart", "js") else ("#",)
    comment = sum(1 for l in raw.split("\n") if l.strip().startswith(marker))
    total = len(raw.split("\n"))
    return total, blank, comment, total - blank - comment


def functions_with_length(text):
    """(name, start line, length in lines) for each Rust function.
    The code is auto-formatted (rustfmt), so a function ends at the first line that is a lone `}` indented exactly like
    the line where the function started. That is more reliable than counting braces."""
    out = []
    lines = text.split("\n")
    for i, line in enumerate(lines):
        m = re.search(r"\bfn\s+(\w+)", line)
        if not m:
            continue
        indent = len(line) - len(line.lstrip())
        end = None
        for j in range(i, len(lines)):
            stripped = lines[j].rstrip()
            if j > i and stripped.startswith(" " * indent + "}") and (len(lines[j]) - len(lines[j].lstrip())) == indent:
                end = j
                break
            if j >= i and stripped.endswith(";") and "{" not in "".join(lines[i : j + 1]):
                break  # a declaration without a body (a trait method)
            if j > i and re.match(r"\s{0,%d}(?:pub\s+)?(?:async\s+)?fn\s" % indent, lines[j]) and "{" not in "".join(lines[i:j]):
                break
        if end is not None:
            out.append((m.group(1), i + 1, end - i + 1))
    return out


def deepest_nesting(text):
    depth = best = 0
    for ch in text:
        if ch == "{":
            depth += 1
            best = max(best, depth)
        elif ch == "}":
            depth -= 1
    return best


def new_counts():
    return defaultdict(int)


def analyse_rust(path, rel):
    raw = path.read_text(errors="ignore")
    # Whole files that only hold tests, or the inline `#[cfg(test)] mod name { ... }` block at the bottom of a file.
    is_test_file = path.name in ("tests.rs", "testutil.rs", "test_support.rs")
    inline = re.search(r"#\[cfg\(test\)\]\s*\n\s*mod\s+\w+\s*\{", raw)
    if is_test_file:
        prod_raw, test_raw = raw, ""
    elif inline:
        prod_raw, test_raw = raw[: inline.start()], raw[inline.start():]
    else:
        prod_raw, test_raw = raw, ""
    c = new_counts()
    total, blank, comment, code = line_kinds(raw, "rust")
    c.update(files=1, lines=total, blank=blank, comment=comment, code=code,
             test_lines=total if is_test_file else (len(test_raw.split("\n")) if test_raw else 0))
    p = "" if is_test_file else strip_rust(prod_raw)  # test-only files are counted as tests, not as program structure
    t = strip_rust(test_raw) if test_raw else ""
    c["functions"] = len(re.findall(r"\bfn\s+\w+", p))
    c["async_functions"] = len(re.findall(r"\basync\s+fn\b", p))
    c["structs"] = len(re.findall(r"\bstruct\s+\w+", p))
    c["enums"] = len(re.findall(r"\benum\s+\w+", p))
    c["traits"] = len(re.findall(r"\btrait\s+\w+", p))
    c["impls"] = len(re.findall(r"\bimpl\b", p))
    c["for_loops"] = len(re.findall(r"^\s*(?:'\w+:\s*)?for\s.+\sin\s", p, flags=re.M))
    c["while_loops"] = len(re.findall(r"\bwhile\b", p))
    c["plain_loops"] = len(re.findall(r"\bloop\s*\{", p))
    c["iterator_steps"] = len(re.findall(r"\.(?:map|filter|filter_map|fold|any|all|for_each|find|position|collect)\(", p))
    c["ifs"] = len(re.findall(r"\bif\b", p))
    c["matches"] = len(re.findall(r"\bmatch\b", p))
    c["match_arms"] = len(re.findall(r"=>", p))
    c["question_marks"] = len(re.findall(r"\?\s*[;.),}\]]|\?\s*$", p, flags=re.M))
    c["awaits"] = len(re.findall(r"\.await\b", p))
    c["sql_queries"] = len(re.findall(r"sqlx::query", p))
    c["unwraps"] = 0 if is_test_file else len(re.findall(r"\.unwrap\(\)|\.expect\(", p))
    c["unsafe"] = len(re.findall(r"\bunsafe\b", p))
    c["tests"] = len(re.findall(r"#\[(?:test|sqlx::test|tokio::test)\]", raw))
    c["test_ifs"] = len(re.findall(r"\bif\b", t))
    c["nesting"] = deepest_nesting(p)
    longest = [(n, rel, line, length) for n, line, length in functions_with_length(p)]
    return c, longest


def analyse_dart(path, rel):
    raw = path.read_text(errors="ignore")
    c = new_counts()
    total, blank, comment, code = line_kinds(raw, "dart")
    c.update(files=1, lines=total, blank=blank, comment=comment, code=code)
    p = strip_c_like(raw)
    method = r"^\s*(?:static\s+)?(?:@override\s+)?(?:Future<[^=;{]*?>|Future|Stream<[^=;{]*?>|void|bool|int|double|num|String\??|Widget|Color|Duration|List<[^=;{]*?>|Map<[^=;{]*?>|[A-Z]\w*(?:<[^=;{]*?>)?\??|\(\{[^)]*\}\)|\([^)]*\))\s+(?:get\s+)?[a-z_]\w*\s*(?:\(|=>|\{)"
    c["functions"] = len(re.findall(method, p, flags=re.M))
    c["async_functions"] = len(re.findall(r"\)\s*async\b", p))
    c["classes"] = len(re.findall(r"^\s*(?:abstract\s+|final\s+)?class\s+\w+", p, flags=re.M))
    c["enums"] = len(re.findall(r"^\s*enum\s+\w+", p, flags=re.M))
    c["mixins_ext"] = len(re.findall(r"^\s*(?:mixin|extension)\s+", p, flags=re.M))
    c["typedefs"] = len(re.findall(r"^\s*typedef\s+", p, flags=re.M))
    c["for_loops"] = len(re.findall(r"\bfor\s*\(", p))
    c["while_loops"] = len(re.findall(r"\bwhile\s*\(", p))
    c["iterator_steps"] = len(re.findall(r"\.(?:map|where|fold|any|every|forEach|firstWhere|reduce|toList)\(", p))
    c["ifs"] = len(re.findall(r"\bif\s*\(", p))
    c["ternaries"] = len(re.findall(r"\s\?\s(?!\?)", p))
    c["switches"] = len(re.findall(r"\bswitch\b", p))
    c["awaits"] = len(re.findall(r"\bawait\b", p))
    c["tests"] = len(re.findall(r"\b(?:testWidgets|test)\(", p))
    c["nesting"] = deepest_nesting(p)
    return c, []


def analyse_js(path, rel):
    raw = path.read_text(errors="ignore")
    c = new_counts()
    total, blank, comment, code = line_kinds(raw, "js")
    c.update(files=1, lines=total, blank=blank, comment=comment, code=code)
    p = strip_c_like(raw)
    c["functions"] = len(re.findall(r"\bfunction\b|=>", p))
    c["for_loops"] = len(re.findall(r"\bfor\s*\(", p))
    c["while_loops"] = len(re.findall(r"\bwhile\s*\(", p))
    c["iterator_steps"] = len(re.findall(r"\.(?:map|filter|reduce|forEach|some|every|find)\(", p))
    c["ifs"] = len(re.findall(r"\bif\s*\(", p))
    c["ternaries"] = len(re.findall(r"\s\?\s(?!\?)", p))
    c["awaits"] = len(re.findall(r"\bawait\b", p))
    c["nesting"] = deepest_nesting(p)
    return c, []


def analyse_sql(path, rel):
    raw = path.read_text(errors="ignore")
    c = new_counts()
    total, blank, comment, code = line_kinds(raw.replace("--", "#", 1) if False else "\n".join(("# " + l) if l.strip().startswith("--") else l for l in raw.split("\n")), "py")
    c.update(files=1, lines=total, blank=blank, comment=comment, code=code)
    body = "\n".join(l for l in raw.split("\n") if not l.strip().startswith("--"))
    c["tables"] = len(re.findall(r"\bCREATE\s+TABLE\b", body, flags=re.I))
    c["indexes"] = len(re.findall(r"\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", body, flags=re.I))
    c["checks"] = len(re.findall(r"\bCHECK\b", body, flags=re.I))
    c["foreign_keys"] = len(re.findall(r"\bREFERENCES\b", body, flags=re.I))
    c["uniques"] = len(re.findall(r"\bUNIQUE\b", body, flags=re.I))
    return c, []



def purpose_and_names(path, kind):
    """The file's own one-line explanation (its first comment) and the main names defined inside."""
    raw = path.read_text(errors="ignore")
    purpose = ""
    for line in raw.split("\n"):
        t = line.strip()
        if t.startswith(("//!", "///", "//", "/*", "*")):
            purpose = re.sub(r"^(//!|///|//|/\*+|\*)\s?", "", t).strip()
            if purpose:
                break
        elif t and not t.startswith(("import", "library", "use", "export", "#!", "\"use strict\"", "(function")):
            break
    names = []
    if kind == "rust":
        stripped = strip_rust(raw)
        cut = re.search(r"#\[cfg\(test\)\]\s*\n\s*mod\s+\w+\s*\{", stripped)
        body = stripped[: cut.start()] if cut else stripped
        names += ["fn " + n for n in re.findall(r"\bpub(?:\([a-z]+\))?\s+(?:async\s+)?fn\s+(\w+)", body)]
        names += [k + " " + n for k, n in re.findall(r"\bpub(?:\([a-z]+\))?\s+(struct|enum|trait)\s+(\w+)", body)]
    elif kind == "dart":
        stripped = strip_c_like(raw)
        names += [n for n in re.findall(r"^\s*(?:abstract\s+|final\s+)?(?:class|enum|mixin)\s+([A-Z]\w+)", stripped, flags=re.M)]
        names += ["fn " + n for n in re.findall(r"^(?:Future<[^>]*>|Future|void|bool|String|int|Widget|[A-Z]\w*)\s+([a-z]\w*)\s*\(", stripped, flags=re.M)]
    return purpose, [n for n in names if not n.endswith(("_", "main"))]


def collect():
    groups = {}  # repo -> list of (rel, kind, counts, longest)
    for repo in ["bank-platform", "bank-app", "bank-sdks"]:
        base = ROOT / repo
        if not base.exists():
            continue
        items = []
        for path in sorted(base.rglob("*")):
            if not path.is_file():
                continue
            rel = str(path.relative_to(base))
            if any(part in rel.split("/") for part in ("build", ".dart_tool", "target", "node_modules", "android", "ios", "linux", "macos", "windows", ".git")):
                continue
            if rel.startswith("web/"):
                continue
            if path.suffix == ".rs":
                items.append((rel, "rust", *analyse_rust(path, rel)))
            elif path.suffix == ".dart":
                items.append((rel, "dart", *analyse_dart(path, rel)))
            elif path.suffix in (".js", ".mjs") and (repo != "bank-sdks" or True):
                items.append((rel, "js", *analyse_js(path, rel)))
            elif path.suffix == ".sql":
                items.append((rel, "sql", *analyse_sql(path, rel)))
        groups[repo] = items
    return groups


def total(items, keys):
    return {k: sum(c.get(k, 0) for _, _, c, _ in items) for k in keys}


def fmt(n):
    return f"{n:,}"


def main():
    groups = collect()
    out = []
    w = out.append
    w("# Code map: what is in the code, in numbers")
    w("")
    w(f"*Generated on {date.today().isoformat()} by `tools/code_stats.py`. Run it again after the code changes.*")
    w("")
    w("> **How to trust these numbers.** A script read the text of every file and counted patterns. It is not a compiler, so")
    w("> numbers are close, not exact. Comments and the insides of text strings are ignored. \"Production code\" means")
    w("> everything above the `#[cfg(test)]` line of a Rust file; the rest is tests.")
    w("")

    # ---------- the headline numbers ----------
    rust = [i for i in groups.get("bank-platform", []) if i[1] == "rust"]
    dart = [i for i in groups.get("bank-app", []) if i[1] == "dart"]
    js = [i for i in groups.get("bank-platform", []) if i[1] == "js"]
    sql = [i for i in groups.get("bank-platform", []) if i[1] == "sql"]
    sdks = [i for i in groups.get("bank-sdks", []) if i[1] in ("dart", "js")]
    keys = ["files", "lines", "code", "comment", "functions", "ifs", "for_loops", "while_loops", "tests"]
    r, d, j = total(rust, keys + ["test_lines", "structs", "enums", "traits", "impls", "matches", "match_arms", "plain_loops", "iterator_steps", "awaits", "question_marks", "sql_queries", "unwraps", "unsafe", "async_functions"]), total(dart, keys + ["classes", "enums", "ternaries", "switches", "iterator_steps", "awaits", "async_functions"]), total(js, keys + ["ternaries", "iterator_steps", "awaits"])
    w("## 1. The whole thing at a glance")
    w("")
    w("| | Backend (Rust) | Customer app (Dart) | Web consoles (JavaScript) |")
    w("|---|---:|---:|---:|")
    w(f"| Files | {fmt(r['files'])} | {fmt(d['files'])} | {fmt(j['files'])} |")
    w(f"| Lines in total | {fmt(r['lines'])} | {fmt(d['lines'])} | {fmt(j['lines'])} |")
    w(f"| Lines of real code | {fmt(r['code'])} | {fmt(d['code'])} | {fmt(j['code'])} |")
    w(f"| Lines of comments (explanations) | {fmt(r['comment'])} | {fmt(d['comment'])} | {fmt(j['comment'])} |")
    w(f"| Functions | {fmt(r['functions'])} | {fmt(d['functions'])} | {fmt(j['functions'])} |")
    w(f"| of which wait for something (async) | {fmt(r['async_functions'])} | {fmt(d['async_functions'])} | - |")
    w(f"| Decisions: `if` | {fmt(r['ifs'])} | {fmt(d['ifs'])} | {fmt(j['ifs'])} |")
    w(f"| Decisions: `match` / `switch` blocks | {fmt(r['matches'])} | {fmt(d['switches'])} | - |")
    w(f"| ...their branches (`=>` arms) | {fmt(r['match_arms'])} | - | - |")
    w(f"| Decisions: one-line `a ? b : c` | - | {fmt(d['ternaries'])} | {fmt(j['ternaries'])} |")
    w(f"| Loops: `for` | {fmt(r['for_loops'])} | {fmt(d['for_loops'])} | {fmt(j['for_loops'])} |")
    w(f"| Loops: `while` | {fmt(r['while_loops'])} | {fmt(d['while_loops'])} | {fmt(j['while_loops'])} |")
    w(f"| Loops: plain `loop` | {fmt(r['plain_loops'])} | - | - |")
    w(f"| Hidden loops (`.map`, `.filter`, `.fold`...) | {fmt(r['iterator_steps'])} | {fmt(d['iterator_steps'])} | {fmt(j['iterator_steps'])} |")
    w(f"| Types you can create (struct/class/enum/trait) | {fmt(r['structs'] + r['enums'] + r['traits'])} | {fmt(d['classes'] + d['enums'])} | - |")
    w(f"| Database questions (`sqlx::query`) | {fmt(r['sql_queries'])} | - | - |")
    w(f"| Automated tests | {fmt(r['tests'])} | {fmt(d['tests'])} | - |")
    w(f"| Risky shortcuts (`unwrap` / `expect`) in production code | {fmt(r['unwraps'])} | - | - |")
    w(f"| `unsafe` blocks | {fmt(r['unsafe'])} | - | - |")
    w("")
    ratio = r["test_lines"] / max(1, r["lines"]) * 100
    w(f"*Backend: about {ratio:.0f}% of all Rust lines are tests (the {fmt(r['tests'])} tests above, in `#[cfg(test)]` blocks at the bottom of files and in the "
      "test-only files `tests.rs`, `testutil.rs` and `test_support.rs`). The structure counts above (functions, decisions, loops) describe the real program only, not the tests.*")
    if sdks:
        s = total(sdks, ["files", "lines", "code", "functions"])
        w(f"*SDKs (`bank-sdks`): {s['files']} files, {fmt(s['code'])} lines of real code.*")
    w("")

    # ---------- how to read the words ----------
    w("## 2. What the words mean")
    w("")
    w("| Word | Plain meaning | Why you care |")
    w("|---|---|---|")
    w("| **Function** | A named little job: \"check the password\", \"move the money\". | Fewer, smaller functions are easier to understand. |")
    w("| **Type** (struct, class, enum, trait) | A description of a thing: what an *Account* contains, or the list of ways something can *fail*. | Types stop mistakes: you cannot put a name where a number belongs. |")
    w("| **`if`** | A decision with two outcomes. | More decisions means more cases to think about. |")
    w("| **`match` / `switch`** | A decision with many outcomes (one per *branch*, written `=>` in Rust). | Rust makes you handle EVERY outcome, so none is forgotten. |")
    w("| **Loop** (`for`, `while`, `loop`) | Do something again and again. | Loops over money need care; see the \"all or nothing\" idea in the handbook. |")
    w("| **Hidden loop** | `.map`, `.filter`... do a loop in one line, over a list. | Same idea, shorter to write. |")
    w("| **`async` / `await`** | \"This may take a while (the database, the network): wait without freezing everything.\" | Every database or network call is an `await` point. |")
    w("| **`?` (question mark, Rust)** | \"If this failed, stop here and pass the failure upwards.\" | It is how errors travel to the person who must see them. |")
    w("| **`unwrap` / `expect`** | \"I am sure this worked; crash if not.\" | Risky. Counted so you can see where the code is brave. |")
    w("| **Nesting depth** | How many `{ }` boxes sit inside each other. | Deeper means harder to read. |")
    w("")

    # ---------- layers ----------
    def layer_table(items, table, title, extra_cols):
        w(f"### {title}")
        w("")
        header = ["Layer", "Files", "Code lines", "Functions", "`if`", "Loops (for+while+loop)"] + [c[0] for c in extra_cols] + ["Tests"]
        w("| " + " | ".join(header) + " |")
        w("|" + "---|" + "---:|" * (len(header) - 1))
        per = defaultdict(lambda: defaultdict(int))
        for rel, kind, c, _ in items:
            name = layer_of(rel, table)
            for k, v in c.items():
                per[name][k] += v
        for name, _ in table + [("other", [])]:
            if name not in per:
                continue
            c = per[name]
            loops = c["for_loops"] + c["while_loops"] + c.get("plain_loops", 0)
            row = [name, fmt(c["files"]), fmt(c["code"]), fmt(c["functions"]), fmt(c["ifs"]), fmt(loops)] + [fmt(sum(c.get(k, 0) for k in keys_)) for _, keys_ in extra_cols] + [fmt(c["tests"])]
            w("| " + " | ".join(row) + " |")
        w("")

    w("## 3. The layers, one by one")
    w("")
    w("A *layer* is a group of files that do one kind of job. A request travels through the layers from the top down, and the answer travels back up.")
    w("")
    layer_table(rust, RUST_LAYERS, "Backend (Rust)", [("Types", ["structs", "enums", "traits"]), ("Database questions", ["sql_queries"])])
    layer_table(dart, DART_LAYERS, "Customer app (Dart / Flutter)", [("Types", ["classes", "enums"])])
    if js:
        layer_table(js, JS_LAYERS, "Web consoles (JavaScript)", [])

    # ---------- database ----------
    if sql:
        sq = total(sql, ["files", "tables", "indexes", "checks", "foreign_keys", "uniques"])
        w("## 4. The database (the filing cabinets)")
        w("")
        w(f"- **{sq['files']} migration files** (each one is a numbered change to the filing cabinets, applied in order).")
        w(f"- **{sq['tables']} tables**, **{sq['indexes']} indexes** (fast look-up shortcuts).")
        w(f"- **{sq['checks']} CHECK rules** (the database itself refuses wrong values, such as a negative balance), **{sq['foreign_keys']} links between tables**, **{sq['uniques']} UNIQUE rules** (no duplicates).")
        w("")
        w("| File | Tables made | Rules (CHECK) |")
        w("|---|---:|---:|")
        for rel, _, c, _ in sql:
            w(f"| `{rel}` | {c['tables']} | {c['checks']} |")
        w("")

    # ---------- file by file ----------
    w("## 5. File by file")
    w("")
    w("Sorted by size inside each repo. *Nest* = deepest `{ }` nesting. A high number means a harder file to read.")
    w("")
    for repo, items in groups.items():
        code_items = [i for i in items if i[1] in ("rust", "dart", "js")]
        if not code_items:
            continue
        w(f"### {repo}")
        w("")
        w("| File | Code lines | Functions | `if` | Loops | Tests | Nest |")
        w("|---|---:|---:|---:|---:|---:|---:|")
        for rel, kind, c, _ in sorted(code_items, key=lambda i: -i[2]["code"]):
            loops = c["for_loops"] + c["while_loops"] + c.get("plain_loops", 0)
            w(f"| `{rel}` | {fmt(c['code'])} | {c['functions']} | {c['ifs']} | {loops} | {c['tests']} | {c['nesting']} |")
        w("")

    # ---------- longest functions ----------
    longest = sorted((l for _, _, _, ls in rust for l in ls), key=lambda x: -x[3])[:12]
    w("## 6. The longest functions (where to read slowly)")
    w("")
    w("Long functions hide the most surprises. These are the 12 longest in the backend. Each has step-by-step comments in plain words where it matters.")
    w("")
    w("| Function | File | Starts at line | Length (lines) |")
    w("|---|---|---:|---:|")
    for n, rel, line, length in longest:
        w(f"| `{n}` | `{rel}` | {line} | {length} |")
    w("")

    # ---------- distribution of function size ----------
    sizes = [l[3] for _, _, _, ls in rust for l in ls]
    if sizes:
        small = sum(1 for s in sizes if s <= 20)
        mid = sum(1 for s in sizes if 20 < s <= 50)
        big = sum(1 for s in sizes if s > 50)
        w("## 7. How big are the functions?")
        w("")
        w(f"Of **{fmt(len(sizes))}** backend functions: **{fmt(small)}** are 20 lines or fewer, **{fmt(mid)}** are 21 to 50 lines, **{fmt(big)}** are longer than 50 lines.")
        w("")

    # ---------- every file in plain words ----------
    w("## 8. Every file, and what is inside")
    w("")
    w("Read this like a table of contents. The first column is the file, then what the file says about itself, then the main things it offers to the rest of the program (`fn` = function).")
    w("")
    for repo, items in groups.items():
        code_items = [i for i in items if i[1] in ("rust", "dart", "js")]
        if not code_items:
            continue
        w(f"### {repo}")
        w("")
        w("| File | What it is for | Main names inside |")
        w("|---|---|---|")
        for rel, kind, c, _ in code_items:
            purpose, names = purpose_and_names(ROOT / repo / rel, kind)
            shown = ", ".join(f"`{n}`" for n in names[:7]) + (f" and {len(names) - 7} more" if len(names) > 7 else "")
            w(f"| `{rel}` | {purpose.replace('|', '/')} | {shown} |")
        w("")
    print("\n".join(out))


if __name__ == "__main__":
    main()
