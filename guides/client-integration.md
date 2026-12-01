# For companies: use the bank through the API

You run a company. You want to hold customer money, send payouts and collect payments over UPI / IMPS / NEFT / RTGS
**without building a banking core**. You call this API from **your own servers**. Never put your API key in a mobile or
web app.

<video src="../videos/console-tour.mp4" controls width="720"></video>

[Watch the console tour (mp4)](../videos/console-tour.mp4)

## 1. Get your keys
The operator creates your company in the operator console and gives you a **test key** (`bk_test_...`). It is shown once.
Test mode is a pretend bank with fake money: nothing real can happen.

## 2. Your first payout (2 minutes)
```bash
export KEY=bk_test_...   BASE=https://api.your-bank.example

# a customer (your own id for them goes in external_ref; repeating the call is safe)
curl -s -X POST $BASE/v1/customers -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
     -d '{"external_ref":"user-42","name":"Asha Rao"}'

# an account for them, with pretend money (test mode only)
curl -s -X POST $BASE/v1/customers/<customer id>/accounts -H "Authorization: Bearer $KEY" -H 'content-type: application/json' -d '{"currency":"INR"}'
curl -s -X POST $BASE/v1/sandbox/accounts/<account id>/fund -H "Authorization: Bearer $KEY" -H 'content-type: application/json' -d '{"amount_minor":100000}'

# send Rs 250.00 to a UPI address. The Idempotency-Key makes retries safe: use YOUR order id.
curl -s -X POST $BASE/v1/payouts -H "Authorization: Bearer $KEY" -H 'content-type: application/json' \
     -H 'Idempotency-Key: order-1001' \
     -d '{"account_id":"<account id>","amount_minor":25000,"rail":"upi","destination":{"vpa":"asha@okbank"}}'
```
Money is always a whole number of the smallest unit: `25000` paise = INR 250.00.

## 3. Make every outcome happen on demand
| UPI address ends with | Result |
|---|---|
| `@fail` | the bank refuses; the payout is `failed` and the money returns |
| `@pending` | accepted but not finished (`processing`) until you settle it |
| `@timeout` | no answer: the payout goes to `review` and the money stays held |
| anything else | succeeds at once |

## 4. What each status means
| Status | Meaning | You |
|---|---|---|
| `settled` | The money reached the person. | Mark the order paid. |
| `processing` | The bank has it, no final answer yet. | Wait for the webhook. |
| `failed` | The bank refused. The money is back. | Tell your user; retry with a NEW key. |
| `review` | No clear answer. It may have been sent. | **Do not retry.** The operator checks with the bank. |

## 5. Webhooks
We POST each event to your URL, signed. Verify the signature before trusting it (the SDKs have `verify_webhook`).

## 6. The portal
Your team can also use the web portal (`/portal`) with the same key: customers, accounts, payouts, collections, events,
developer info and billing.

<img src="../images/consoles/portal-04-payouts.png" width="760" alt="Client portal: payouts">

## 7. Going live
Live keys only work once the operator has connected a **licensed partner bank**. Until then, live mode refuses requests and
moves nothing. See `bank-platform/docs/INTEGRATION.md` and `docs/RAILS.md`.

Client libraries (Python, JavaScript, Dart): the **bank-sdks** repo.
