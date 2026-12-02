#!/usr/bin/env python3
"""Lists every web address (endpoint) the backend answers, who may call it, and where its code is.
   python3 tools/api_list.py ~/bank-repos > developer/09-api-cheatsheet.md

Honest note: "who may call" is worked out by looking for markers in each handler's code (a customer login, the operator
token, a client API key). Signed callbacks from banks and providers are listed as "signed". Check the code for details."""
import re
import sys
from datetime import date
from pathlib import Path

BASE = Path(sys.argv[1] if len(sys.argv) > 1 else ".").expanduser() / "bank-platform" / "src"
FILES = sorted(list((BASE / "routes").glob("*.rs")) + [BASE / "api_v1.rs", BASE / "ui.rs"])

AREA = {"health": "Health and monitoring", "auth": "Customer sign-in and security", "accounts": "Customer accounts and money",
        "upi": "Adding money by UPI", "cards": "Card payments", "admin": "Operator: refunds, review, owed money, settlements, audit",
        "chain": "The tamper-evident ledger", "api_v1": "Client companies (API key) and operator tools for clients", "ui": "The two web consoles"}



# Plain-words description of each endpoint, written by hand (a script cannot explain WHY an endpoint exists).
DESC = {
    ("GET", "/health"): "Says \"ok\" while the program is running. Used by the host to restart it if it stops.",
    ("GET", "/ready"): "Ready only if the database answers AND the ledger was last found intact.",
    ("GET", "/metrics"): "Numbers for monitoring tools (Prometheus): requests, payouts, queue sizes.",
    ("POST", "/auth/register"): "Create a customer login (email and a password of 12 to 128 characters).",
    ("POST", "/auth/login"): "Check email and password. Returns a session token, or (if two-factor is on) a 5-minute ticket asking for the code.",
    ("POST", "/auth/login/2fa"): "Finish signing in with the 6-digit code (or a recovery code) and the ticket from the step before.",
    ("POST", "/auth/logout"): "End this session.",
    ("POST", "/auth/logout-all"): "End every session of this customer, on every device.",
    ("GET", "/auth/security"): "Is two-factor on? Is an MPIN set? How many recovery codes are left?",
    ("POST", "/auth/2fa/setup"): "Start two-factor: returns the secret and the link for an authenticator app. Nothing changes yet.",
    ("POST", "/auth/2fa/enable"): "Prove the authenticator works by typing a code; turns two-factor on and returns 10 one-time recovery codes.",
    ("POST", "/auth/2fa/disable"): "Turn two-factor off. Needs the password and a current code.",
    ("PUT", "/auth/mpin"): "Set or change the 6-digit MPIN. Needs the account password.",
    ("POST", "/auth/mpin/verify"): "Check the MPIN (the app uses this for its lock screen). Five wrong tries lock it for 30 minutes.",
    ("GET", "/me"): "Who am I? Returns the signed-in customer.",
    ("POST", "/accounts"): "Open a new account in a chosen currency.",
    ("GET", "/accounts"): "List my accounts.",
    ("GET", "/accounts/:id"): "One of my accounts (someone else's looks like \"not found\").",
    ("POST", "/accounts/:id/deposit"): "Operator only: put money into an account. Customers cannot create money.",
    ("POST", "/accounts/:id/withdraw"): "Take money out of my account (needs the MPIN if one is set).",
    ("GET", "/accounts/:id/transactions"): "The statement: newest first, in pages.",
    ("GET", "/rates"): "Exchange rates (units per 1 USD).",
    ("PUT", "/rates/:code"): "Operator only: set an exchange rate.",
    ("POST", "/transfers"): "Move money between accounts, with a retry-safe key (needs the MPIN if one is set).",
    ("POST", "/upi/sessions"): "Start adding money by UPI: returns the payment link and details for the QR code.",
    ("GET", "/upi/sessions/:id"): "Has the UPI payment arrived yet? (the id is an unguessable link)",
    ("GET", "/upi/sessions/:id/qr"): "The QR code as an SVG picture.",
    ("POST", "/upi/confirmations"): "The bank tells us a UPI payment arrived. Signed, so we know it is genuine.",
    ("POST", "/card/orders"): "Start a card payment: returns what the checkout page needs.",
    ("GET", "/card/orders/:id"): "Status of my card payment.",
    ("POST", "/card/webhook"): "The card provider tells us what happened. Signed.",
    ("POST", "/admin/card-payments/:id/refund"): "Operator: send money back to a customer's card (all of it, or part).",
    ("GET", "/admin/card-report"): "Operator: totals per currency for the finance team.",
    ("GET", "/admin/review"): "Operator: everything waiting for a person to decide.",
    ("POST", "/admin/review/:kind/:id/resolve"): "Operator: decide one waiting item, with a reason that goes in the audit log.",
    ("GET", "/admin/receivables"): "Operator: money customers owe the bank.",
    ("POST", "/admin/receivables/:id/collect"): "Operator: take what the customer's balance allows.",
    ("POST", "/admin/receivables/:id/write-off"): "Operator: forgive a debt, with a reason.",
    ("POST", "/admin/disputes/:provider_id/contest"): "Operator: fight a card chargeback.",
    ("POST", "/admin/settlements/import"): "Operator: load the provider's settlement report to check it against our records.",
    ("GET", "/admin/settlements/discrepancies"): "Operator: where the provider's report and our records disagree.",
    ("POST", "/admin/chain/anchor"): "Operator: record the ledger's fingerprint now.",
    ("GET", "/admin/audit"): "Operator: the record of everything staff did.",
    ("GET", "/chain"): "Read blocks of the tamper-evident ledger.",
    ("GET", "/chain/verify"): "Check the whole ledger has not been altered.",
    ("GET", "/chain/anchors"): "Published fingerprints of the ledger. Public on purpose, so outsiders can keep copies.",
    ("GET", "/v1/me"): "Who is this API key? Mode (test or live), limits and pricing.",
    ("GET", "/v1/webhook-secret"): "The secret used to sign this client's webhooks.",
    ("POST", "/v1/customers"): "Create a customer (your own id goes in external_ref; repeating the call is safe).",
    ("GET", "/v1/customers"): "Your customers, or just one if you pass external_ref.",
    ("GET", "/v1/customers/:id"): "One customer.",
    ("POST", "/v1/customers/:id/kyc"): "Record whether the customer's identity was verified.",
    ("POST", "/v1/customers/:id/accounts"): "Open an account for a customer.",
    ("GET", "/v1/customers/:id/accounts"): "A customer's accounts.",
    ("GET", "/v1/accounts"): "All your accounts.",
    ("GET", "/v1/accounts/:id"): "One account.",
    ("GET", "/v1/accounts/:id/transactions"): "An account's statement.",
    ("POST", "/v1/accounts/:id/freeze"): "Stop an account from sending (it can still receive).",
    ("POST", "/v1/accounts/:id/unfreeze"): "Undo a freeze you made (not one the operator made).",
    ("PUT", "/v1/accounts/:id/limits"): "Set per-payment and per-day limits on an account.",
    ("POST", "/v1/accounts/:id/close"): "Close an account for good (balance must be zero).",
    ("GET", "/v1/fees"): "Your fee schedule.",
    ("GET", "/v1/fees/quote"): "What would a payment of this size cost?",
    ("GET", "/v1/billing"): "Fees charged to you, per rail.",
    ("POST", "/v1/transfers"): "Move money between two of your accounts.",
    ("POST", "/v1/payouts"): "Send money out over UPI, IMPS, NEFT or RTGS (Idempotency-Key required).",
    ("GET", "/v1/payouts"): "Your payouts.",
    ("GET", "/v1/payouts/:id"): "One payout and its status.",
    ("POST", "/v1/collections"): "Ask someone to pay you (a UPI collect request).",
    ("GET", "/v1/collections"): "Your collect requests.",
    ("GET", "/v1/collections/:id"): "One collect request.",
    ("GET", "/v1/events"): "Everything that happened, for polling instead of webhooks.",
    ("POST", "/v1/sandbox/accounts/:id/fund"): "Test mode only: add pretend money.",
    ("POST", "/v1/sandbox/payouts/:id/:outcome"): "Test mode only: finish a slow payout (settle or fail).",
    ("POST", "/v1/sandbox/collections/:id/:outcome"): "Test mode only: finish a slow collect request (succeed or fail).",
    ("POST", "/rails/:name/callback"): "A real bank tells us how a payment ended. Its adapter proves the message is genuine.",
    ("POST", "/admin/tenants"): "Operator: onboard a client company.",
    ("GET", "/admin/tenants"): "Operator: all clients.",
    ("GET", "/admin/tenants/:id"): "Operator: one client and its limits.",
    ("POST", "/admin/tenants/:id/status"): "Operator: suspend or reactivate a client.",
    ("PUT", "/admin/tenants/:id/webhook-url"): "Operator: set where the client's webhooks go.",
    ("POST", "/admin/tenants/:id/api-keys"): "Operator: create an API key (shown once).",
    ("GET", "/admin/tenants/:id/api-keys"): "Operator: a client's keys (never the secret part).",
    ("DELETE", "/admin/tenants/:id/api-keys/:key_id"): "Operator: revoke a key.",
    ("POST", "/admin/tenants/:id/webhook-secret/rotate"): "Operator: make a new webhook secret; the old one stops working at once.",
    ("PUT", "/admin/tenants/:id/limits"): "Operator: payout limits and request-rate cap for a client.",
    ("GET", "/admin/tenants/:id/fees"): "Operator: a client's fee schedule.",
    ("PUT", "/admin/tenants/:id/fees"): "Operator: replace a client's fee schedule.",
    ("GET", "/admin/billing"): "Operator: fees to invoice, per client.",
    ("POST", "/admin/accounts/:id/freeze"): "Operator: freeze an account (the client cannot undo it).",
    ("POST", "/admin/accounts/:id/unfreeze"): "Operator: unfreeze an account.",
    ("GET", "/admin/rails"): "Operator: which banks carry which rails, and their health.",
    ("PUT", "/admin/rails/routes"): "Operator: change a bank route (priority, limits, cost).",
    ("GET", "/admin/overview"): "Operator: the numbers on the console's front page.",
    ("GET", "/dashboard"): "The operator console web page.",
    ("GET", "/portal"): "The client portal web page.",
    ("GET", "/ui/app.css"): "Styles for both consoles.",
    ("GET", "/ui/common.js"): "Shared code for both consoles.",
    ("GET", "/ui/operator.js"): "Code of the operator console.",
    ("GET", "/ui/portal.js"): "Code of the client portal.",
}


def handlers(text):
    """name -> its source text (from `async fn name` to the next function)."""
    spots = [(m.start(), m.group(1)) for m in re.finditer(r"\basync fn (\w+)", text)]
    out = {}
    for n, (pos, name) in enumerate(spots):
        end = spots[n + 1][0] if n + 1 < len(spots) else len(text)
        out[name] = text[pos:end]
    return out


def doc_above(text, name):
    m = re.search(r"((?:[ \t]*///[^\n]*\n)+)[ \t]*(?:pub(?:\([a-z]+\))?\s+)?async fn " + name + r"\b", text)
    if not m:
        return ""
    lines = [re.sub(r"^\s*///\s?", "", l) for l in m.group(1).strip().split("\n")]
    return lines[0].strip()


def who(name, body, path):
    head = body.split("{", 1)[0]
    if "TenantAuth" in head:
        return "client API key"
    if "AuthUser" in head:
        return "signed-in customer"
    if "admin(&state" in body or "admin(&state," in body:
        return "operator token"
    if "signature" in body.lower() or "X-Signature" in body or "handle_rail_callback" in body or "handle_webhook" in body:
        return "signed by the bank or provider"
    return "public"


def main():
    rows = []
    for path in FILES:
        text = path.read_text()
        hs = handlers(text)
        for m in re.finditer(r'\.route\(\s*"([^"]+)"\s*,\s*([^\n]*?)\)\s*(?=\n\s*\.route|\n\s*\.merge|\n\s*\}|\s*$|,)', text, re.S):
            route, rest = re.sub(r"\{(\w+)\}", r":\1", m.group(1)), m.group(2)  # axum 0.8 writes {id}; the docs keep the friendlier :id
            for method, name in re.findall(r"\b(get|post|put|delete)\((\w+)\)", rest):
                body = hs.get(name, "")
                rows.append((AREA.get(path.stem, path.stem), method.upper(), route, who(name, body, path), name, str(path.relative_to(BASE.parent)), DESC.get((method.upper(), route)) or doc_above(text, name)))
            if "get(||" in rest:
                rows.append((AREA.get(path.stem, path.stem), "GET", route, "public", "(inline)", str(path.relative_to(BASE.parent)), DESC[("GET", route)]))
    out = []
    w = out.append
    w("# API cheat sheet: every endpoint")
    w("")
    w(f"*Generated on {date.today().isoformat()} by `tools/api_list.py`. {len(rows)} endpoints.*")
    w("")
    w("An **endpoint** is one web address the backend answers, such as `POST /transfers`. **Who may call** tells you what proof is needed:")
    w("")
    w("| Who | Proof they send |")
    w("|---|---|")
    w("| public | nothing |")
    w("| signed-in customer | `Authorization: Bearer <session token>` from signing in |")
    w("| client API key | `Authorization: Bearer bk_test_...` (or `bk_live_...`) |")
    w("| operator token | `Authorization: Bearer <ADMIN_TOKEN>`; every call is written to the audit log |")
    w("| signed by the bank or provider | a signature header the sender computes from the body and a shared secret |")
    w("")
    by_area = {}
    for r in rows:
        by_area.setdefault(r[0], []).append(r)
    for area, items in by_area.items():
        w(f"## {area}")
        w("")
        w("| Method | Address | Who may call | Code | What it does |")
        w("|---|---|---|---|---|")
        for _, method, route, who_, name, file, doc in items:
            w(f"| {method} | `{route}` | {who_} | `{file}` `{name}` | {doc} |")
        w("")
    counts = {}
    for r in rows:
        counts[r[3]] = counts.get(r[3], 0) + 1
    w("## Totals")
    w("")
    w("| Who may call | Endpoints |")
    w("|---|---:|")
    for k, v in sorted(counts.items(), key=lambda kv: -kv[1]):
        w(f"| {k} | {v} |")
    w("")
    print("\n".join(out))


main()
