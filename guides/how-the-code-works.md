# How the code works: a tour for non-programmers

You do not need to know how to program to follow this. Think of the whole system as **a bank branch**.

## The three buildings (the three repos)

| Building | Like a... | What it does |
|---|---|---|
| **bank-platform** | the vault and the back office | Keeps the money records. Decides what is allowed. Talks to the real banks. |
| **bank-app** | the counter where customers stand | The screens people tap on (phone, tablet, computer, web). It never decides anything about money; it only asks the back office and shows the answer. |
| **bank-sdks** | a ready-made form for other companies | Lets another company's software talk to the back office without learning all the details. |

## Inside the back office (`bank-platform/src`)

| Folder or file | The everyday idea |
|---|---|
| `routes/` | **The reception desk.** Each file handles one kind of visitor: `auth` (signing in), `accounts` (balances and transfers), `upi` (adding money), `cards`, `admin` (staff only), `chain`, `health`. A request arrives here and is passed to the right person. |
| `bank.rs` | **The cashier.** Moves money between accounts, one careful step at a time. |
| `models.rs`, `currency.rs` | **The forms and the exchange counter.** What an account looks like, and how rupees turn into dollars without rounding mistakes. |
| `auth.rs`, `security.rs` | **The security guard.** Checks passwords, the 6-digit code from your phone, and the MPIN. |
| `chain.rs` | **A tamper-proof diary.** Every transaction is written down and linked to the one before it, so if anyone changes an old entry, it shows. |
| `controls.rs` | **The rulebook.** Who may send money, how much per day, which accounts are frozen. |
| `tenant/` | **The business customers' department.** Companies that use the bank through the API (they are called "tenants"). |
| `rails/` | **The roads to other banks.** UPI, IMPS, NEFT, RTGS. For testing there is a pretend bank that answers on demand. |
| `webhooks.rs` | **The phone calls to tell a company "your payment arrived".** Signed so they know it is really us. |
| `migrations/` | **The blueprints of the filing cabinets** (the database tables). |

## Three stories, step by step

### 1. A customer sends money
1. They type an amount and tap **Send** (`send_money_page.dart`).
2. The app asks "Send ₹1,500?" and, if they set an MPIN, asks for it.
3. The app sends the request with a **unique ticket number**. If the internet drops and they tap again, the same ticket is used, so the bank knows it is a retry and **never pays twice**.
4. The reception desk (`routes/accounts.rs`) checks the MPIN with the guard (`security.rs`), then hands the job to the cashier (`bank.rs`).
5. The cashier **locks both accounts**, checks the sender owns the money, is allowed to send, and has enough. Then it takes the money from one and adds it to the other, writes it in the tamper-proof diary, and hands back a receipt. If anything goes wrong in the middle, **nothing changes at all**.
6. The app shows "Sent".

### 2. A customer signs in with two-factor on
1. Email and password go to the guard (`auth.rs`).
2. Right password, but two-factor is on, so the guard does **not** let them in yet. It gives a short-lived ticket.
3. The app asks for the 6-digit code from the authenticator app. The code changes every 30 seconds and works only once (`security.rs`).
4. Right code: the guard hands over a session token. Five wrong codes: the ticket is torn up and they start again.

### 3. A company pays one of its users
1. The company's server calls `POST /v1/payouts` with its secret API key (`tenant/payouts.rs`).
2. The back office checks the company's limits and the customer's account, takes the fee, and holds the money.
3. It sends the payment down a road to a bank (`rails/`). In test mode that is the pretend bank.
4. The answer comes back: **paid**, **refused** (money returns), or **no answer** (a person must check, the money stays held so nothing is lost or paid twice).
5. The company is told by a signed phone call (webhook).

## Why the code looks the way it does
- **Money is always a whole number of the smallest unit** (paise, cents). Never decimals, because computers make tiny rounding mistakes with decimals, and a bank cannot.
- **Retrying is safe** everywhere money moves (the unique ticket idea).
- **All or nothing**: money changes happen inside one database transaction.
- **Every staff action is written in an audit log before it happens.**
- **Test mode and live mode are separate worlds**, so a mistake in testing cannot touch real money.

## How to read a file
Every file starts with a line or two in plain words saying what it is for. Big steps (like `transfer`) have a numbered list in plain words above them and matching numbers inside. If you find a place that is still hard to follow, that is a bug in the comments: tell us and we will rewrite it.

## What is NOT built (honest list)
No real bank is connected, so live mode moves no real money. Real UPI, cards and bank transfers need a licensed partner bank. Password reset by emailed code is built (it needs an email gateway to send real mail); SMS codes and biometric unlock are not. See `bank-platform/README.md` for the full list.
