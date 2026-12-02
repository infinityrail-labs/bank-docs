# Tutorial for the bank's staff: running the operator console

Open `/dashboard` and paste your **operator token**. (Each clerk should have their own, with a role: `viewer` looks, `support` can also freeze accounts, `finance` can also decide about money, `admin` can do everything. Ask your administrator. The owner's `ADMIN_TOKEN` also works and can do everything.) Keep this page reachable only from your office or VPN. **Every action you take is written to the audit log before it happens.**

<img src="../images/consoles/operator-01-overview.png" width="760" alt="Operator overview">

## Your first day: a 10-minute tour
1. **Overview:** the cards show what needs attention (red). Press **Verify the whole ledger now**: it should say `VALID`.
2. **Clients:** every company using the bank.
3. **Review:** anything waiting for a person. Empty is good.
4. **Banks:** which banks carry which payments. With no live bank connected, you see the message saying only the sandbox works.
5. **Audit:** the diary of everything staff did.

## Task 1. Onboard a client company
1. **Clients**, then **Onboard a client**. Type the company name. Add a webhook URL (https) now or later. Tap **Create client**.
2. Tap **Manage** on the new row. Under **API keys**, name a key ("backend") and choose **test**, then **Create key**.
3. **Copy the key now** (use the Copy button). It is shown **once** and cannot be recovered.
4. Send the key to the client's developer by a safe channel. Point them to the [company tutorial](tutorial-company.md).
5. Set **Limits** (largest payout, per-day total, rate) and **Fees** (none, deduct, or invoice). Amounts are in the smallest unit (paise).

## Task 2. Decide a payout that needs a person
A payout in **Review** means the bank gave no clear answer. It may have been sent.
1. Open **Review**. Find the payout.
2. **Contact the bank and learn what really happened.** Never guess.
3. Tap **confirm_settled** if it went through, or **mark_failed** if it did not (the money returns to the account).
4. A pop-up asks **why**. Write it clearly: it is kept in the audit log.

<img src="../images/consoles/operator-03-review.png" width="760" alt="Review queue">

## Task 3. Freeze an account
**Accounts**, type the account id and a reason, tap **Freeze**. A frozen account can still receive money but sends none. What you freeze here, the client **cannot** unfreeze. Use **Unfreeze** to undo.

## Task 4. Rotate a client's webhook secret
**Clients, Manage, Rotate webhook secret.** The old secret stops working **at once**. Give the new one to the client (it is shown once). Do this when a secret may have leaked.

## Task 5. Revoke a key
**Clients, Manage, API keys, Revoke.** The key stops working immediately.

## Task 6. Change how payments are routed
**Banks, Change a route.** Choose the rail, the bank's adapter name, its priority (low goes first), limits and what the bank charges. Payments go to the cheapest healthy bank that accepts the amount; the next bank is tried **only** when the first provably did not receive the payment.

## Task 7. Money customers owe
**Owed** lists debts (for example after a lost chargeback). **Collect now** takes what the balance allows. **Write off** forgives it and asks why.

## Task 8. Fees to invoice
**Billing** shows live fees per client and rail for the last 7, 30 or 90 days.

## Routine (see `bank-platform/docs/RUNBOOK.md`)
| When | What |
|---|---|
| Every day | Look at Overview and Review. |
| Every week | Reconcile with the provider's report; check the restore drill. |
| When a secret may have leaked | Rotate it. |
| Always | Keep copies of the ledger **anchors** outside the bank (`scripts/publish_anchors.py`). |

## Safety reminders
- Decisions in Review **cannot be undone**. Check with the bank first.
- Never share your token. If a screen says "your operator role is not allowed to do this", ask an administrator: it is your role, not a fault.
- Never share the admin token. It is not stored anywhere except this browser tab, and is cleared on sign out.
- No real bank is connected, so live mode moves no money.
