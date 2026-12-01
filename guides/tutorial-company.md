# Tutorial for companies: send your first payout in 15 minutes

You are a developer at a company that wants to pay people (refunds, salaries, winnings) or collect money, over UPI, IMPS, NEFT or RTGS, **without building a bank**.
You will use **test mode**: fake money and a pretend bank. Nothing real can happen.

**You need:** an API key from the bank's operator (`bk_test_...`), and the address of the server.
Pick your language: **curl** (any), **Python**, **JavaScript**, or **Dart** (see `bank-sdks`).

> **Golden rule:** call the API from **your server**. Never put the key in a phone app or a web page.

## Step 1. Check your key works
```bash
export KEY=bk_test_...
export BASE=https://api.your-bank.example
curl -s $BASE/v1/me -H "Authorization: Bearer $KEY"
```
You see your company name, `"livemode": false`, and your limits.

## Step 2. Make a customer and an account
```python
# pip install nothing: bank_client.py is one file with no dependencies
from bank_client import BankClient
bank = BankClient("bk_test_...", base_url="https://api.your-bank.example")

customer = bank.create_customer("user-42", "Asha Rao")     # "user-42" is YOUR id for her. Safe to repeat.
account = bank.create_account(customer["id"], "INR")
bank.sandbox_fund(account["id"], 1_000_000)                # test mode only: Rs 10,000.00 of pretend money
```
Money is always a **whole number of the smallest unit**: `1_000_000` paise = INR 10,000.00.

## Step 3. Send a payout
```python
payout = bank.create_payout(account["id"], 25_000, "upi", {"vpa": "asha@okbank"}, "order-1001")
print(payout["status"])     # "settled"
```
The last argument, `"order-1001"`, is the **idempotency key**. Use **your own order id**. If your server crashes and sends the same payout again, the bank sees the same key and **does not pay twice**: it returns the same payout.

## Step 4. Make every outcome happen on purpose
The pretend bank answers according to the UPI address:

| Address ends with | What happens | Status |
|---|---|---|
| `@okbank` (anything else) | works at once | `settled` |
| `@fail` | the bank refuses; money goes back to the account | `failed` |
| `@pending` | accepted, final answer later | `processing` |
| `@timeout` | no answer at all | `review` |
| `@down` | the pretend bank could not be reached and **nothing was sent** (safe to try another bank) | `failed` (the money returns) |

Try each one. For a `processing` payout, finish it yourself: `POST /v1/sandbox/payouts/<id>/settle` or `/fail`.

## Step 5. Know what to do with each status
| Status | Meaning | Your server should |
|---|---|---|
| `settled` | The money reached the person. | Mark the order paid. |
| `processing` | The bank has it; final answer coming. | Wait for the webhook (below). |
| `failed` | The bank refused; the money is back. | Tell your user; offer a retry with a **new** key. |
| `review` | **Unclear. It may have been sent.** The money stays held. You get a `payout.review` event. | **Do NOT retry.** The bank's staff check and resolve it; you then get `payout.settled` or `payout.failed`. |

## Step 6. Listen for webhooks (the bank calls you)
When a payout ends, the bank sends `POST` to your webhook URL (the operator sets it) with a signature in the `X-Bank-Signature` header. **Check the signature before trusting the message.**

```python
# webhook_server.py: a tiny receiver using only the standard library
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from bank_client import verify_webhook

SECRET = "<your webhook secret>"     # from GET /v1/webhook-secret

class Hook(BaseHTTPRequestHandler):
    def do_POST(self):
        raw = self.rfile.read(int(self.headers["Content-Length"]))          # the RAW bytes, before parsing
        if not verify_webhook(SECRET, self.headers.get("X-Bank-Signature", ""), raw):
            self.send_response(400); self.end_headers(); return             # not from the bank, or too old
        event = json.loads(raw)
        print("verified:", event["type"])                                   # payout.settled, payout.failed or payout.review
        self.send_response(200); self.end_headers()                         # answer 2xx quickly, or we retry

HTTPServer(("", 9000), Hook).serve_forever()
```
- Answer with a **2xx** status. Anything else (or no answer) is retried with growing delays, then marked failed. You can always read what you missed: `GET /v1/events`.
- The same event can arrive twice. **Make your handler safe to run twice.**
- The signature is checked against the exact body bytes and the time, so a copied old message is refused.

```javascript
// JavaScript version
import { BankClient, verifyWebhook } from "./bank-client.mjs";
// in your web handler, with the raw body:
if (!verifyWebhook(secret, req.headers["x-bank-signature"], rawBody)) return res.sendStatus(400);
```

## Step 7. Collect money (a UPI collect request)
```bash
curl -s -X POST $BASE/v1/collections -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
     -H 'Idempotency-Key: invoice-77' \
     -d '{"account_id":"<account id>","amount_minor":50000,"payer_vpa":"buyer@okbank"}'
```
In test mode, finish it with `POST /v1/sandbox/collections/<id>/succeed` or `/fail`.

## Step 8. Your limits and fees
`GET /v1/me` shows the limits the operator set (largest payout, per-day total, requests per minute). `GET /v1/fees/quote?rail=upi&amount_minor=50000` tells you what a payment would cost **before** you send it. Too many requests returns `429`: slow down.

## Step 9. Handle errors
Every failure is `{"error": "a sentence"}` with a status:
| Status | Usually means |
|---|---|
| 400 | Something in your request is wrong (read the sentence). |
| 401 | Missing or wrong key. |
| 403 | Not allowed right now: the account is frozen, or the customer's identity (KYC) is not verified for this amount. |
| 404 | Not found (or not yours). |
| 409 | The same idempotency key was used for a **different** request. |
| 422 | Not enough money, a limit would be exceeded, or the amount cannot be converted. |
| 429 | Too many requests. |
| 5xx | The bank had trouble. **Retry with the same key**: it is safe. |

## Step 10. Going live
Live keys (`bk_live_...`) only work once the operator has connected a **licensed partner bank**. Until then, live mode refuses requests and moves nothing. When it is time: use a **new** key, keep your webhook handler idempotent, and start with small amounts.

## Where to go next
- Every endpoint: [API cheat sheet](../developer/09-api-cheatsheet.md).
- Libraries: `bank-sdks` (Python, JavaScript, Dart).
- The web portal at `/portal` shows the same data with your key.

<img src="../images/consoles/portal-04-payouts.png" width="760" alt="The client portal">
