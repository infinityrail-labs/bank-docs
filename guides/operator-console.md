# For the bank's team: the operator console

Open `/dashboard` and paste the **admin token**. Keep it reachable only from your office or VPN (the `Caddyfile` does
this with `ADMIN_ALLOWED_CIDRS`). Every action you take is written to the audit log **before** it happens.

| Tab | What it is for |
|---|---|
| **Overview** | Health at a glance, payouts in the last 24 hours, and a button to verify the whole ledger. |
| **Clients** | Onboard a company, create keys, set limits, fees and webhook URL, suspend. |
| **Review** | Anything the bank was unsure about waits here for a person. Check the real outcome with the bank *before* choosing. |
| **Owed** | Money customers owe (for example after a lost chargeback). |
| **Banks** | Which bank carries which rail, their health, and the routing order. |
| **Billing** | Fees earned, to invoice. |
| **Accounts** | Freeze or unfreeze an account. |
| **Audit** | The record of everything staff did. |
| **Ledger** | The tamper-evident hash chain and published anchors. |

<img src="../images/consoles/operator-01-overview.png" width="760" alt="Operator overview">
<img src="../images/consoles/operator-03-review.png" width="760" alt="Operator review queue">

## Handling a payout in "review"
The bank gave no clear answer, so the money stays held. Ask the bank what really happened. Then choose
`confirm_settled` (it went through) or `mark_failed` (it did not; the money returns). Never guess.

## Routine jobs
Weekly reconciliation, backups and the restore drill, anchoring the ledger head hash somewhere outside the bank, and
rotating secrets: see `bank-platform/docs/RUNBOOK.md`.
