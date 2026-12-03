# YouTube titles and descriptions

Ready to paste when uploading. Thumbnails are in `thumbnails/` (same file name as the video). Every video is the **test world**: demo data, a simulated bank, no real money. Source code: https://github.com/infinityrail-labs (MIT licence).

Suggested playlist: **Infinity Rail: open-source banking platform**. Suggested tags for all: open source banking, Rust, Flutter, PostgreSQL, payments API, UPI.

---

## 1. customer-app-tour
**Title:** Banking app demo: send money, add money by UPI, security (test mode)

**Description:**
Meet Ramu, a customer. This tour of the Flutter banking app shows signing in, accounts as cards, sending money with an MPIN, adding money by UPI, two-factor and the lock screen.

Everything here is demo data with a simulated bank. No real bank is connected and no real money moves.

Code and docs: https://github.com/infinityrail-labs

---

## 2. customer-phone-tour
**Title:** The banking app on a phone: the same tour at phone size (test mode)

**Description:**
The same customer journey as the computer tour, at phone width: sign in, send money, add money by UPI, security settings.

Demo data only, simulated bank, no real money. Code: https://github.com/infinityrail-labs

---

## 3. console-tour
**Title:** Company portal and bank operator console: a payout, review and audit log

**Description:**
Somu runs a shop whose company uses the bank through its API. Hari is the bank's clerk. This video shows a payout from the company's portal, then the bank team's console: review queue, banks, billing and the audit log.

Demo data only, simulated bank, no real money. Code: https://github.com/infinityrail-labs

---

## 4. dev-quickstart
**Title:** Run an open-source banking platform in 2 minutes (Rust + PostgreSQL + Docker)

**Description:**
Clone, set secrets, copy the example settings and start the service with Docker Compose. Then the health and ready checks, three ideas to know first (money in the smallest unit, test mode by default, the server always decides) and how to run the tests.

No real bank is connected yet. Code (MIT): https://github.com/infinityrail-labs/bank-platform

---

## 5. dev-api-walkthrough
**Title:** A banking API, call by call: register, deposit, transfer, safe retry, ledger check

**Description:**
Every answer on screen is what a running server really returned. Register and sign in, open accounts, deposit, transfer, retry safely with the same idempotency key, read a statement and verify the ledger.

SDKs for Python, JavaScript and Dart: https://github.com/infinityrail-labs/bank-sdks

---

## 6. dev-architecture
**Title:** How an open-source banking platform is built: layers, a transfer and the hash chain

**Description:**
The big picture, the road every request takes, what happens in a transfer, and the hash-chained ledger that makes tampering visible.

Docs: https://github.com/infinityrail-labs/bank-docs
