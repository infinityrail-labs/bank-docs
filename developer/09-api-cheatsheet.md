# API cheat sheet: every endpoint

*Generated on 2026-12-02 by `tools/api_list.py`. 108 endpoints.*

An **endpoint** is one web address the backend answers, such as `POST /transfers`. **Who may call** tells you what proof is needed:

| Who | Proof they send |
|---|---|
| public | nothing |
| signed-in customer | `Authorization: Bearer <session token>` from signing in |
| client API key | `Authorization: Bearer bk_test_...` (or `bk_live_...`) |
| operator token | `Authorization: Bearer <ADMIN_TOKEN>`; every call is written to the audit log |
| signed by the bank or provider | a signature header the sender computes from the body and a shared secret |

## Client companies (API key) and operator tools for clients

| Method | Address | Who may call | Code | What it does |
|---|---|---|---|---|
| GET | `/v1/me` | client API key | `src/api_v1.rs` `me` | Who is this API key? Mode (test or live), limits and pricing. |
| GET | `/v1/webhook-secret` | client API key | `src/api_v1.rs` `webhook_secret` | The secret used to sign this client's webhooks. |
| POST | `/v1/customers` | client API key | `src/api_v1.rs` `create_customer` | Create a customer (your own id goes in external_ref; repeating the call is safe). |
| GET | `/v1/customers` | client API key | `src/api_v1.rs` `find_or_list_customers` | Your customers, or just one if you pass external_ref. |
| POST | `/v1/customers/:id/kyc` | client API key | `src/api_v1.rs` `set_kyc` | Record whether the customer's identity was verified. |
| PUT | `/v1/customers/:id/limits` | client API key | `src/api_v1.rs` `set_customer_limit` |  |
| GET | `/v1/accounts` | client API key | `src/api_v1.rs` `list_all_accounts` | All your accounts. |
| POST | `/v1/accounts/:id/freeze` | client API key | `src/api_v1.rs` `freeze_account` | Stop an account from sending (it can still receive). |
| POST | `/v1/accounts/:id/unfreeze` | client API key | `src/api_v1.rs` `unfreeze_account` | Undo a freeze you made (not one the operator made). |
| PUT | `/v1/accounts/:id/limits` | client API key | `src/api_v1.rs` `set_limits` | Set per-payment and per-day limits on an account. |
| POST | `/v1/accounts/:id/close` | client API key | `src/api_v1.rs` `close_account` | Close an account for good (balance must be zero). |
| GET | `/v1/fees` | client API key | `src/api_v1.rs` `my_fees` | Your fee schedule. |
| GET | `/v1/fees/quote` | client API key | `src/api_v1.rs` `quote_fee` | What would a payment of this size cost? |
| GET | `/v1/billing` | client API key | `src/api_v1.rs` `billing` | Fees charged to you, per rail. |
| GET | `/v1/customers/:id` | client API key | `src/api_v1.rs` `get_customer` | One customer. |
| POST | `/v1/customers/:id/accounts` | client API key | `src/api_v1.rs` `create_account` | Open an account for a customer. |
| GET | `/v1/customers/:id/accounts` | client API key | `src/api_v1.rs` `list_accounts` | A customer's accounts. |
| GET | `/v1/accounts/:id` | client API key | `src/api_v1.rs` `get_account` | One account. |
| GET | `/v1/accounts/:id/transactions` | client API key | `src/api_v1.rs` `transactions` | An account's statement. |
| POST | `/v1/transfers` | client API key | `src/api_v1.rs` `transfer` | Move money between two of your accounts. |
| POST | `/v1/payouts` | client API key | `src/api_v1.rs` `create_payout` | Send money out over UPI, IMPS, NEFT or RTGS (Idempotency-Key required). |
| GET | `/v1/payouts` | client API key | `src/api_v1.rs` `list_payouts` | Your payouts. |
| GET | `/v1/payouts/:id` | client API key | `src/api_v1.rs` `get_payout` | One payout and its status. |
| POST | `/v1/collections` | client API key | `src/api_v1.rs` `create_collection` | Ask someone to pay you (a UPI collect request). |
| GET | `/v1/collections` | client API key | `src/api_v1.rs` `list_collections` | Your collect requests. |
| GET | `/v1/collections/:id` | client API key | `src/api_v1.rs` `get_collection` | One collect request. |
| GET | `/v1/events` | client API key | `src/api_v1.rs` `events` | Everything that happened, for polling instead of webhooks. |
| POST | `/v1/sandbox/accounts/:id/fund` | client API key | `src/api_v1.rs` `sandbox_fund` | Test mode only: add pretend money. |
| POST | `/v1/sandbox/payouts/:id/:outcome` | client API key | `src/api_v1.rs` `sandbox_payout` | Test mode only: finish a slow payout (settle or fail). |
| POST | `/v1/sandbox/collections/:id/:outcome` | client API key | `src/api_v1.rs` `sandbox_collection` | Test mode only: finish a slow collect request (succeed or fail). |
| POST | `/rails/:name/callback` | signed by the bank or provider | `src/api_v1.rs` `rail_callback` | A real bank tells us how a payment ended. Its adapter proves the message is genuine. |
| POST | `/admin/tenants` | operator token | `src/api_v1.rs` `create_tenant` | Operator: onboard a client company. |
| GET | `/admin/tenants` | operator token | `src/api_v1.rs` `list_tenants` | Operator: all clients. |
| GET | `/admin/tenants/:id` | operator token | `src/api_v1.rs` `get_tenant` | Operator: one client and its limits. |
| POST | `/admin/tenants/:id/status` | operator token | `src/api_v1.rs` `set_status` | Operator: suspend or reactivate a client. |
| PUT | `/admin/tenants/:id/webhook-url` | operator token | `src/api_v1.rs` `set_webhook_url` | Operator: set where the client's webhooks go. |
| POST | `/admin/tenants/:id/api-keys` | operator token | `src/api_v1.rs` `create_key` | Operator: create an API key (shown once). |
| GET | `/admin/tenants/:id/api-keys` | operator token | `src/api_v1.rs` `list_keys` | Operator: a client's keys (never the secret part). |
| DELETE | `/admin/tenants/:id/api-keys/:key_id` | operator token | `src/api_v1.rs` `revoke_key` | Operator: revoke a key. |
| POST | `/admin/tenants/:id/webhook-secret/rotate` | operator token | `src/api_v1.rs` `rotate_secret` | Operator: make a new webhook secret; the old one stops working at once. |
| PUT | `/admin/tenants/:id/limits` | operator token | `src/api_v1.rs` `set_tenant_limits` | Operator: payout limits and request-rate cap for a client. |
| GET | `/admin/tenants/:id/fees` | operator token | `src/api_v1.rs` `get_tenant_fees` | Operator: a client's fee schedule. |
| PUT | `/admin/tenants/:id/fees` | operator token | `src/api_v1.rs` `set_tenant_fees` | Operator: replace a client's fee schedule. |
| GET | `/admin/billing` | operator token | `src/api_v1.rs` `operator_billing` | Operator: fees to invoice, per client. |
| POST | `/admin/accounts/:id/freeze` | operator token | `src/api_v1.rs` `operator_freeze` | Operator: freeze an account (the client cannot undo it). |
| POST | `/admin/accounts/:id/unfreeze` | operator token | `src/api_v1.rs` `operator_unfreeze` | Operator: unfreeze an account. |
| GET | `/admin/rails` | operator token | `src/api_v1.rs` `rails` | Operator: which banks carry which rails, and their health. |
| PUT | `/admin/rails/routes` | operator token | `src/api_v1.rs` `set_route` | Operator: change a bank route (priority, limits, cost). |
| GET | `/admin/overview` | operator token | `src/api_v1.rs` `overview` | Operator: the numbers on the console's front page. |

## Customer accounts and money

| Method | Address | Who may call | Code | What it does |
|---|---|---|---|---|
| POST | `/accounts` | signed-in customer | `src/routes/accounts.rs` `open_account` | Open a new account in a chosen currency. |
| GET | `/accounts` | signed-in customer | `src/routes/accounts.rs` `list_accounts` | List my accounts. |
| GET | `/accounts/:id` | signed-in customer | `src/routes/accounts.rs` `get_account` | One of my accounts (someone else's looks like "not found"). |
| POST | `/accounts/:id/deposit` | operator token | `src/routes/accounts.rs` `deposit` | Operator only: put money into an account. Customers cannot create money. |
| POST | `/accounts/:id/withdraw` | signed-in customer | `src/routes/accounts.rs` `withdraw` | Take money out of my account (needs the MPIN if one is set). |
| GET | `/accounts/:id/transactions` | signed-in customer | `src/routes/accounts.rs` `history` | The statement: newest first, in pages. |
| GET | `/accounts/:id/statement.pdf` | signed-in customer | `src/routes/accounts.rs` `statement_pdf` | The statement as a PDF file: the latest transactions (up to 200), newest first. |
| GET | `/rates` | public | `src/routes/accounts.rs` `list_rates` | Exchange rates (units per 1 USD). |
| PUT | `/rates/:code` | operator token | `src/routes/accounts.rs` `set_rate` | Operator only: set an exchange rate. |
| POST | `/transfers` | signed-in customer | `src/routes/accounts.rs` `transfer` | Move money between accounts, with a retry-safe key (needs the MPIN if one is set). |

## Operator: refunds, review, owed money, settlements, audit

| Method | Address | Who may call | Code | What it does |
|---|---|---|---|---|
| POST | `/admin/card-payments/:id/refund` | operator token | `src/routes/admin.rs` `refund_card_payment` | Operator: send money back to a customer's card (all of it, or part). |
| GET | `/admin/card-report` | operator token | `src/routes/admin.rs` `card_report` | Operator: totals per currency for the finance team. |
| GET | `/admin/review` | operator token | `src/routes/admin.rs` `review_items` | Operator: everything waiting for a person to decide. |
| POST | `/admin/review/:kind/:id/resolve` | operator token | `src/routes/admin.rs` `resolve_review` | Operator: decide one waiting item, with a reason that goes in the audit log. |
| GET | `/admin/receivables` | operator token | `src/routes/admin.rs` `list_receivables` | Operator: money customers owe the bank. |
| POST | `/admin/receivables/:id/collect` | operator token | `src/routes/admin.rs` `collect_receivable` | Operator: take what the customer's balance allows. |
| POST | `/admin/receivables/:id/write-off` | operator token | `src/routes/admin.rs` `write_off_receivable` | Operator: forgive a debt, with a reason. |
| POST | `/admin/disputes/:provider_id/contest` | operator token | `src/routes/admin.rs` `contest_dispute` | Operator: fight a card chargeback. |
| POST | `/admin/settlements/import` | operator token | `src/routes/admin.rs` `import_settlement` | Operator: load the provider's settlement report to check it against our records. |
| GET | `/admin/settlements/discrepancies` | operator token | `src/routes/admin.rs` `settlement_discrepancies` | Operator: where the provider's report and our records disagree. |
| GET | `/admin/audit` | operator token | `src/routes/admin.rs` `audit_log` | Operator: the record of everything staff did. |
| GET | `/admin/me` | operator token | `src/routes/admin.rs` `whoami` | Who am I, and what may I do? Any operator key works, including the owner's `ADMIN_TOKEN`. |
| POST | `/admin/operators` | operator token | `src/routes/admin.rs` `create_operator` | Admin only. The new operator's token is in the answer ONCE and is never stored, only its hash. |
| GET | `/admin/operators` | operator token | `src/routes/admin.rs` `list_operators` |  |
| POST | `/admin/operators/:id/disable` | operator token | `src/routes/admin.rs` `disable_operator` | Admin only. The operator's token stops working on their next request. |

## Customer sign-in and security

| Method | Address | Who may call | Code | What it does |
|---|---|---|---|---|
| POST | `/auth/register` | public | `src/routes/auth.rs` `register` | Create a customer login (email and a password of 12 to 128 characters). |
| POST | `/auth/login` | public | `src/routes/auth.rs` `login` | Check email and password. Returns a session token, or (if two-factor is on) a 5-minute ticket asking for the code. |
| POST | `/auth/password-reset/request` | public | `src/routes/auth.rs` `password_reset_request` | Always answers 202, whether or not the email has an account, so this cannot be used to find out who is a customer. |
| POST | `/auth/password-reset/confirm` | public | `src/routes/auth.rs` `password_reset_confirm` |  |
| POST | `/auth/logout` | signed-in customer | `src/routes/auth.rs` `logout` | End this session. |
| POST | `/auth/logout-all` | signed-in customer | `src/routes/auth.rs` `logout_all` | End every session of this customer, on every device. |
| POST | `/auth/login/2fa` | public | `src/routes/auth.rs` `login_two_factor` | Finish signing in with the 6-digit code (or a recovery code) and the ticket from the step before. |
| GET | `/auth/security` | signed-in customer | `src/routes/auth.rs` `security_status` | Is two-factor on? Is an MPIN set? How many recovery codes are left? |
| POST | `/auth/2fa/setup` | signed-in customer | `src/routes/auth.rs` `two_factor_setup` | Start two-factor: returns the secret and the link for an authenticator app. Nothing changes yet. |
| POST | `/auth/2fa/enable` | signed-in customer | `src/routes/auth.rs` `two_factor_enable` | Prove the authenticator works by typing a code; turns two-factor on and returns 10 one-time recovery codes. |
| POST | `/auth/2fa/disable` | signed-in customer | `src/routes/auth.rs` `two_factor_disable` | Turn two-factor off. Needs the password and a current code. |
| PUT | `/auth/mpin` | signed-in customer | `src/routes/auth.rs` `set_mpin` | Set or change the 6-digit MPIN. Needs the account password. |
| POST | `/auth/mpin/verify` | signed-in customer | `src/routes/auth.rs` `verify_mpin` | Check the MPIN (the app uses this for its lock screen). Five wrong tries lock it for 30 minutes. |
| GET | `/me` | signed-in customer | `src/routes/auth.rs` `me` | Who am I? Returns the signed-in customer. |

## Card payments

| Method | Address | Who may call | Code | What it does |
|---|---|---|---|---|
| POST | `/card/orders` | signed-in customer | `src/routes/cards.rs` `create_card_order` | Start a card payment: returns what the checkout page needs. |
| GET | `/card/orders/:id` | signed-in customer | `src/routes/cards.rs` `get_card_order` | Status of my card payment. |
| POST | `/card/webhook` | signed by the bank or provider | `src/routes/cards.rs` `card_webhook` | The card provider tells us what happened. Signed. |

## The tamper-evident ledger

| Method | Address | Who may call | Code | What it does |
|---|---|---|---|---|
| POST | `/admin/chain/anchor` | operator token | `src/routes/chain.rs` `record_anchor` | Operator: record the ledger's fingerprint now. |
| GET | `/chain` | operator token | `src/routes/chain.rs` `chain_blocks` | Read blocks of the tamper-evident ledger. |
| GET | `/chain/verify` | operator token | `src/routes/chain.rs` `chain_verify` | Check the whole ledger has not been altered. |
| GET | `/chain/anchors` | public | `src/routes/chain.rs` `list_anchors` | Published fingerprints of the ledger. Public on purpose, so outsiders can keep copies. |

## Health and monitoring

| Method | Address | Who may call | Code | What it does |
|---|---|---|---|---|
| GET | `/health` | public | `src/routes/health.rs` `(inline)` | Says "ok" while the program is running. Used by the host to restart it if it stops. |
| GET | `/ready` | public | `src/routes/health.rs` `ready` | Ready only if the database answers AND the ledger was last found intact. |
| GET | `/metrics` | operator token | `src/routes/health.rs` `metrics_text` | Numbers for monitoring tools (Prometheus): requests, payouts, queue sizes. |

## Adding money by UPI

| Method | Address | Who may call | Code | What it does |
|---|---|---|---|---|
| POST | `/upi/sessions` | signed-in customer | `src/routes/upi.rs` `create_session` | Start adding money by UPI: returns the payment link and details for the QR code. |
| GET | `/upi/sessions/:id` | public | `src/routes/upi.rs` `get_session` | Has the UPI payment arrived yet? (the id is an unguessable link) |
| GET | `/upi/sessions/:id/qr` | signed by the bank or provider | `src/routes/upi.rs` `session_qr` | The QR code as an SVG picture. |
| POST | `/upi/confirmations` | signed by the bank or provider | `src/routes/upi.rs` `confirm_payment` | The bank tells us a UPI payment arrived. Signed, so we know it is genuine. |

## The two web consoles

| Method | Address | Who may call | Code | What it does |
|---|---|---|---|---|
| GET | `/dashboard` | public | `src/ui.rs` `(inline)` | The operator console web page. |
| GET | `/portal` | public | `src/ui.rs` `(inline)` | The client portal web page. |
| GET | `/ui/app.css` | public | `src/ui.rs` `(inline)` | Styles for both consoles. |
| GET | `/ui/common.js` | public | `src/ui.rs` `(inline)` | Shared code for both consoles. |
| GET | `/ui/operator.js` | public | `src/ui.rs` `(inline)` | Code of the operator console. |
| GET | `/ui/portal.js` | public | `src/ui.rs` `(inline)` | Code of the client portal. |

## Totals

| Who may call | Endpoints |
|---|---:|
| operator token | 39 |
| client API key | 30 |
| signed-in customer | 19 |
| public | 16 |
| signed by the bank or provider | 4 |

