"""Seeds a demo client company and photographs the operator console and the client portal.

   python3 capture/consoles.py       (needs the server started with PLATFORM_MASTER_KEY)
"""
import json
import urllib.request
from pathlib import Path

from demo import API, CHROME, sync_playwright

ADMIN = "aaaaaaaaaaaaaaaabbbbbbbbbbbbbbbb"
import os
OUT = Path(os.environ.get("OUT_DIR") or (Path(__file__).resolve().parent.parent / "images" / "consoles"))


def call(method, path, body=None, token=ADMIN, key=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None)
    req.add_header("content-type", "application/json")
    req.add_header("Authorization", f"Bearer {token}")
    if key:
        req.add_header("Idempotency-Key", key)
    with urllib.request.urlopen(req) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


def seed_client(name="Acme Foods", other="Swift Cabs"):
    """A client company with customers, accounts, and a mix of payout outcomes. Returns its test API key."""
    tenant = call("POST", "/admin/tenants", {"name": name, "webhook_url": None})
    key = call("POST", f"/admin/tenants/{tenant['id']}/api-keys", {"name": "backend server", "mode": "test"})
    secret = key.get("key") or key.get("secret") or key.get("api_key")
    if other:
        call("POST", "/admin/tenants", {"name": other, "webhook_url": None})
    k = lambda method, path, body=None, idem=None: call(method, path, body, token=secret, key=idem)
    accounts = []
    for ref, name in [("user-1", "Asha Rao"), ("user-2", "Ravi Kumar"), ("user-3", "Meera Shah")]:
        c = k("POST", "/v1/customers", {"external_ref": ref, "name": name})
        a = k("POST", f"/v1/customers/{c['id']}/accounts", {"currency": "INR"})
        k("POST", f"/v1/sandbox/accounts/{a['id']}/fund", {"amount_minor": 5_000_000})
        accounts.append(a["id"])
    for n, (vpa, amount) in enumerate([("asha@okbank", 25_000), ("ravi@okbank", 120_000), ("bad@fail", 9_900), ("slow@pending", 45_000), ("lost@timeout", 30_000)]):
        k("POST", "/v1/payouts", {"account_id": accounts[n % 3], "amount_minor": amount, "rail": "upi", "destination": {"vpa": vpa}}, idem=f"demo-{n}")
    k("POST", "/v1/collections", {"account_id": accounts[0], "amount_minor": 75_000, "rail": "upi", "payer_vpa": "buyer@okbank"}, idem="demo-c1")
    return secret


def sign_in(page, url, token):
    page.goto(url)
    page.wait_for_selector("input[type=password]")
    page.fill("input[type=password]", token)
    page.keyboard.press("Enter")
    page.wait_for_timeout(1200)


def snap(page, name):
    OUT.mkdir(parents=True, exist_ok=True)
    page.wait_for_timeout(900)
    page.screenshot(path=str(OUT / name))
    print("saved", name)


if __name__ == "__main__":
    secret = seed_client()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, headless=True)
        page = browser.new_context(viewport={"width": 1360, "height": 820}, color_scheme="light").new_page()
        sign_in(page, f"{API}/dashboard", ADMIN)
        for n, tab in enumerate(["Overview", "Clients", "Review", "Banks", "Billing", "Accounts", "Audit", "Ledger"], 1):
            page.goto(f"{API}/dashboard#{tab}")
            snap(page, f"operator-{n:02d}-{tab.lower()}.png")
        page = browser.new_context(viewport={"width": 1360, "height": 820}, color_scheme="light").new_page()
        sign_in(page, f"{API}/portal", secret)
        for n, tab in enumerate(["Overview", "Customers", "Accounts", "Payouts", "Collections", "Events", "Developers", "Billing"], 1):
            page.goto(f"{API}/portal#{tab}")
            snap(page, f"portal-{n:02d}-{tab.lower()}.png")
        browser.close()
