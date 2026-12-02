# The SDKs: client libraries for companies (`bank-sdks`)

*Python, JavaScript and Dart. Files measured on 2026-12-02.*

## In one sentence
Three small libraries that let a **company's server** use the bank's API in a few lines, with the **safe habits built in**: retries that cannot pay twice, and webhook signature checking.

## An everyday picture
A **pre-printed form pad** for dealing with the bank. Instead of working out how to phrase every request, the company's developer fills in a few boxes. The form already includes the safety stamps (the idempotency key, the signature check).

## Ramu, Somu and Hari
Somu's developer does not write every request by hand. The SDK is a pre-printed form pad: fill in a few boxes, and the safety stamps (the unique code, the seal check on the phone call back) are already there.

*The full stories (Ramu is the customer, Somu the shopkeeper, Hari the bank clerk): [Ramu, Somu and Hari](../../guides/ramu-somu-hari.md), stories 5 and 7.*

## Where it sits
![Where it sits](../../diagrams/layer-s1-sdks-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
flowchart LR
  Co["Company's own server<br/>(never a phone app)"] --> SDK["SDK: Python / JS / Dart"]
  SDK -->|"HTTPS + JSON, Bearer bk_..."| API["bank-platform /v1/..."]
  API -->|"signed webhook"| Hook["Company's webhook handler<br/>verify_webhook(...)"]
```

</details>

## The files
| File | Lines |
|---|---:|
| `.github/ISSUE_TEMPLATE/bug_report.md` | 12 |
| `.github/ISSUE_TEMPLATE/feature_request.md` | 8 |
| `.github/copilot-instructions.md` | 2 |
| `.github/dependabot.yml` | 11 |
| `.github/pull_request_template.md` | 10 |
| `.github/workflows/ci.yml` | 29 |
| `.gitignore` | 6 |
| `AGENTS.md` | 32 |
| `CHANGELOG.md` | 13 |
| `CLAUDE.md` | 6 |
| `CONTRIBUTING.md` | 72 |
| `GEMINI.md` | 4 |
| `LICENSE` | 22 |
| `README.md` | 32 |
| `SECURITY.md` | 35 |
| `dart/lib/bank_client.dart` | 207 |
| `dart/pubspec.lock` | 390 |
| `dart/pubspec.yaml` | 15 |
| `dart/test/bank_client_test.dart` | 65 |
| `js/bank-client.mjs` | 179 |
| `js/package.json` | 11 |
| `js/test.mjs` | 64 |
| `python/bank_client.py` | 198 |

Each language is **one small file with no dependencies** (Python: standard library only; JavaScript: built-in `fetch`, Node 18+; Dart: `http` and `crypto`), plus its tests.

## What every SDK offers
| Group | Methods (Python names) |
|---|---|
| Who am I | `me`, `webhook_secret` |
| Customers | `create_customer(external_ref, name)`, `find_customer`, `list_customers`, `set_kyc` |
| Accounts | `create_account(customer_id, currency)`, `get_account`, `list_accounts`, `freeze_account`, `unfreeze_account`, `set_limits`, `close_account`, `transactions` |
| Money | `transfer`, `create_payout(account_id, amount_minor, rail, destination, idempotency_key)`, `get_payout`, `list_payouts`, `create_collection`, `get_collection`, `list_collections` |
| Fees | `fee_schedule`, `quote_fee`, `billing` |
| Events | `events(limit, before)` |
| Test mode only | `sandbox_fund`, `sandbox_finish_payout`, `sandbox_finish_collection` |
| Webhooks | **`verify_webhook(secret, signature_header, raw_body)`** |

JavaScript and Dart use the same names in their own style (`createPayout`, `verifyWebhook`).

## The safe habits built in
1. **Retries that cannot pay twice.** A payout or collection always carries an **idempotency key** (yours, such as your order id; or a random one if you give none). The SDK retries only these calls, and only on network errors or `5xx`, with growing waits (0.5 s, 1 s, 2 s ...) for up to 3 attempts. The server sees the same key and returns the **same** payout.
2. **Plain errors.** Any refusal becomes a `BankError(status, message)` with the server's own sentence.
3. **Webhook checking.** `verify_webhook` takes the **raw bytes** of the request, the `X-Bank-Signature` header (`t=<seconds>,v1=<hex HMAC-SHA256 of "<t>.<raw body>">`) and your secret, rejects a timestamp **more than 5 minutes old** (replay protection), and compares the signature in **constant time**. The same scheme in every language; a signature made by one SDK verifies in the others (a test proves it).
4. **Whole-number money.** Amounts are integers in the smallest unit (`25_000` paise = INR 250.00).

## Tests
- **Offline (run in CI):** signature checks (right secret, fresh, untouched body; replay, changed body and wrong secret all refused) and the cross-language signature test.
- **Live (opt in):** with `BANK_BASE` and `BANK_TEST_KEY` set, the JavaScript test runs a full flow against a real server: customers, accounts, payouts (settled, failed, repeated with the same key), limits, freezing, fee quotes, pages, events, and a wrong-key `401`.
```bash
node --test js/test.mjs                                   # offline
BANK_BASE=http://127.0.0.1:8080 BANK_TEST_KEY=bk_test_... node --test js/test.mjs   # plus live
cd dart && dart test
```

## How to change it
- **A new endpoint:** add the method to **all three** SDKs with the same name in each language's style, add it to the table above, and add a live test line.
- **The API contract:** `openapi.yaml` in `bank-platform` is the source of truth; keep the SDKs in step with it.

## Common mistakes
- Using an SDK in a mobile or web app. **An API key must never be shipped to a customer's device.**
- Parsing the webhook JSON before verifying: verify the **raw** body first.
- Making a new idempotency key on every retry (then a retry can pay twice).

**Back to** [the developer handbook](../README.md)
