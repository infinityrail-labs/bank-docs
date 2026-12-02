# Ramu, Somu and Hari: the bank for a layman

Three people appear in every story in this handbook:

| Who | Is... | In the program |
|---|---|---|
| **Ramu** | an ordinary customer with the phone app | the Flutter app and the customer endpoints |
| **Somu** | a shopkeeper whose shop's computer uses the bank through the API | a **tenant** (client company) with API keys, payouts and webhooks |
| **Hari** | the bank's clerk: the cashier who moves money, and the staff member at the operator console | the banking rules (layer 3) and the operator console |

Each story has a **picture**, then the same steps in plain words, then **what it teaches** and **where to read the code**. No banking or programming knowledge is needed.

> Remember: **Ramu = customer, Somu = company, Hari = bank clerk.** No real bank is connected, so live mode moves no money.

## Story 1: Ramu opens an account and signs in

Ramu has just installed the bank's app. He wants to open an account and look at his money.

![Story 1: Ramu opens an account and signs in](../diagrams/story-01.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Ramu as Ramu (customer)
  participant App as Ramu's app
  participant Desk as Reception desk
  participant Guard as Guard (security)
  participant Book as Ledger (database)
  Ramu->>App: email and a long password
  App->>Desk: register
  Desk->>Guard: is the password long enough?
  Guard->>Book: save a scrambled copy only
  App->>Desk: now sign in
  Guard->>Book: make a session, keep only its fingerprint
  Desk-->>App: here is your pass
  App-->>Ramu: Home, with your accounts
```

</details>

**In plain words**

1. **Ramu (customer) to Ramu's app: email and a long password.** Ramu types his email and a password of at least 12 characters. The app is only a messenger: it decides nothing.
2. **Ramu's app to Reception desk: register.** The app knocks on the bank's reception desk and hands over what Ramu typed. Everything travels over a secure line (HTTPS).
3. **Reception desk to Guard (security): is the password long enough?.** The reception desk does not judge passwords. It asks the guard. The guard wants 12 to 128 characters.
4. **Guard (security) to Ledger (database): save a scrambled copy only.** The password is scrambled with Argon2, a deliberately slow scrambler. Only the scramble is saved. Even a thief who steals the cabinet cannot read Ramu's password.
5. **Ramu's app to Reception desk: now sign in.** Ramu signs in. The desk asks the guard again.
6. **Guard (security) to Ledger (database): make a session, keep only its fingerprint.** The guard makes a long random token (a pass for 12 hours). Only its fingerprint is saved, so a stolen cabinet cannot be used to sneak in.
7. **Reception desk to Ramu's app: here is your pass.** The pass goes to the app, which keeps it in the phone's locked safe (secure storage). From now on every request carries it.
8. **Ramu's app to Ramu (customer): Home, with your accounts.** Ramu sees his accounts. If he types a wrong password five times in 15 minutes, the guard locks that email for a while.

**What it teaches:** Passwords are never stored, only scrambles. A login gives a pass whose fingerprint is stored. Guessers are slowed down.

**Where to read the code:** Layer 2 `routes/auth.rs`; Layer 4 `auth.rs`; App layer B `app_state.dart`.

## Story 2: Ramu sends Rs 1,500 to Somu (and taps twice)

Ramu owes Somu 1,500 rupees for groceries. He sends the money from the app. His signal is bad, so he taps Send twice.

![Story 2: Ramu sends Rs 1,500 to Somu (and taps twice)](../diagrams/story-02.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Ramu as Ramu (customer)
  participant App as Ramu's app
  participant Desk as Reception desk
  participant Guard as Guard (security)
  participant Hari as Hari (cashier)
  participant Book as Ledger (database)
  Ramu->>App: send 1500, my MPIN
  App->>Desk: transfer + a unique key
  Desk->>Guard: who is this? is the MPIN right?
  Guard-->>Desk: yes
  Desk->>Hari: please move the money
  Hari->>Book: open one all-or-nothing page
  Hari->>Book: lock both accounts
  Note over Hari: check: frozen? limit? enough money?
  Hari->>Book: change both balances, write the ledger, keep the receipt under the key
  Hari-->>Desk: receipt
  App->>Desk: the SAME key again (Ramu tapped twice)
  Hari-->>Desk: same receipt, nothing moves
```

</details>

**In plain words**

1. **Ramu (customer) to Ramu's app: send 1500, my MPIN.** Ramu types the amount. The app asks "Send Rs 1,500?" and then for his MPIN (a secret 6-digit PIN).
2. **Ramu's app to Reception desk: transfer + a unique key.** The app writes a unique code for this one attempt (the idempotency key) and sends the request. Ramu's money is a whole number of paise: 150000. No decimals, ever.
3. **Reception desk to Guard (security): who is this? is the MPIN right?.** The reception desk asks the guard to check Ramu's pass and his MPIN.
4. **Guard (security) to Reception desk: yes.** If the MPIN were wrong five times, it would lock for 30 minutes.
5. **Reception desk to Hari (cashier): please move the money.** The desk does not touch money. It hands the job to Hari, the cashier.
6. **Hari (cashier) to Ledger (database): open one all-or-nothing page.** Hari starts a database transaction: either everything he does next happens, or none of it.
7. **Hari (cashier) to Ledger (database): lock both accounts.** He locks Ramu's and Somu's accounts, always in the same order, so two cashiers can never block each other.
8. **Hari (cashier): check: frozen? limit? enough money?.** He checks that the account is Ramu's, is not frozen, is within its limits, and has the money.
9. **Hari (cashier) to Ledger (database): change both balances, write the ledger, keep the receipt under the key.** Money leaves Ramu and arrives at Somu. Two lines go into the ledger. The receipt is saved under Ramu's unique key.
10. **Hari (cashier) to Reception desk: receipt.** Hari commits the page. The receipt goes back through the desk to the app: "Sent".
11. **Ramu's app to Reception desk: the SAME key again (Ramu tapped twice).** The second tap sends the same unique code.
12. **Hari (cashier) to Reception desk: same receipt, nothing moves.** Hari finds the key already used for the same request and returns the old receipt. The money moved ONCE.

**What it teaches:** All or nothing. Lock, then check, then change. A repeated key gives the old answer, so retries are safe.

**Where to read the code:** Layer 3 `bank.rs` `transfer`; Layer 4 `security.rs` `require_mpin`; App layer D `send_money_page.dart`.

## Story 3: Ramu adds money by UPI

Ramu wants Rs 500 in his account. He will pay from his UPI app.

![Story 3: Ramu adds money by UPI](../diagrams/story-03.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Ramu as Ramu (customer)
  participant App as Ramu's app
  participant Desk as Reception desk
  participant Bank as Other bank
  participant Book as Ledger (database)
  Ramu->>App: add 500
  App->>Desk: start a UPI session
  Desk-->>App: link and QR code
  Ramu->>Bank: pays in his UPI app
  Bank->>Desk: a SIGNED message with the bank reference
  Desk->>Book: amount right? reference new? then credit and mark paid, in one page
  Desk-->>App: paid
  Note over Desk,Book: if it was late or odd, keep it anyway
```

</details>

**In plain words**

1. **Ramu (customer) to Ramu's app: add 500.** Ramu types 500 and taps Get payment code.
2. **Ramu's app to Reception desk: start a UPI session.** The app asks the bank for a payment session for Rs 500.
3. **Reception desk to Ramu's app: link and QR code.** The bank answers with a upi://pay link and a QR picture. The session lives 5 minutes. The app checks every 3 seconds whether the money arrived.
4. **Ramu (customer) to Other bank: pays in his UPI app.** Ramu scans the QR with any UPI app and pays. This happens outside our bank's program.
5. **Other bank to Reception desk: a SIGNED message with the bank reference.** The other bank tells our desk the payment arrived, with a signature (a seal only the real bank can make) and a 12-digit reference number.
6. **Reception desk to Ledger (database): amount right? reference new? then credit and mark paid, in one page.** Our program checks the seal, the amount (must match exactly) and that the reference was never used. Then it credits Ramu and marks the session paid together.
7. **Reception desk to Ramu's app: paid.** The app's next check says paid. Ramu sees his new balance.
8. **Reception desk to Ledger (database): if it was late or odd, keep it anyway.** A payment that arrives after 5 minutes is still credited (Ramu really paid) and marked late. A signed message that matches nothing goes into Hari's "needs a person" tray. Real money is never thrown away.

**What it teaches:** Only a signed message from the bank adds money. Check the amount, use each reference once, and never lose real money.

**Where to read the code:** Layer 5 `payments.rs` `confirm`; Layer 5 `upi.rs`; App layer D `add_money_page.dart`.

## Story 4: Ramu protects his money: two-factor and the MPIN

Ramu's friend lost his phone and an account was emptied. Ramu decides to add two locks.

![Story 4: Ramu protects his money: two-factor and the MPIN](../diagrams/story-04.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Ramu as Ramu (customer)
  participant App as Ramu's app
  participant Desk as Reception desk
  participant Guard as Guard (security)
  participant Book as Ledger (database)
  Ramu->>App: set an MPIN
  Guard->>Book: save a scrambled MPIN
  Ramu->>App: turn on two-factor
  Ramu->>App: type the first code
  App->>Desk: next day: email and password
  Guard-->>Desk: a 5-minute ticket, no pass yet
  App->>Desk: ticket + the 6-digit code
  Guard-->>App: now the pass
  Ramu->>Guard: lost phone: a recovery code
```

</details>

**In plain words**

1. **Ramu (customer) to Ramu's app: set an MPIN.** Ramu opens Settings, then Security. He types his password, then 6 digits that are not obvious (123456 and 000000 are refused), twice.
2. **Guard (security) to Ledger (database): save a scrambled MPIN.** The MPIN is scrambled like a password. From now on payments ask for it, and the app locks when he leaves and returns.
3. **Ramu (customer) to Ramu's app: turn on two-factor.** The app shows a picture (QR). Ramu scans it with an authenticator app. That app now makes a new 6-digit code every 30 seconds.
4. **Ramu (customer) to Ramu's app: type the first code.** Typing a valid code proves the authenticator works. The guard switches two-factor on and gives Ramu 10 recovery codes, shown once.
5. **Ramu's app to Reception desk: next day: email and password.** The next day Ramu signs in. The password is right, but two-factor is on.
6. **Guard (security) to Reception desk: a 5-minute ticket, no pass yet.** The guard does NOT give a pass. He gives a short-lived ticket instead.
7. **Ramu's app to Reception desk: ticket + the 6-digit code.** Ramu types the code. Each code works only once, and 5 wrong codes tear up the ticket.
8. **Guard (security) to Ramu's app: now the pass.** Only now does Ramu get his pass. A thief with only the password gets nowhere.
9. **Ramu (customer) to Guard (security): lost phone: a recovery code.** If Ramu loses his phone, one of his 10 recovery codes signs him in once. He should keep them somewhere safe, not on the phone.

**What it teaches:** A second proof and a secret PIN. Codes are single-use. Wrong tries are counted in the database so restarting the server does not reset them.

**Where to read the code:** Layer 4 `security.rs`; App layer D `security/`; `bank-platform/docs/CUSTOMER_SECURITY.md`.

## Story 5: Somu's shop pays a customer back (a payout)

Somu runs an online grocery. A customer returned an order, so Somu's computer sends Rs 250 back to asha@okbank. Somu's computer talks to the bank through the API.

![Story 5: Somu's shop pays a customer back (a payout)](../diagrams/story-05.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Somu as Somu's server
  participant Desk as Reception desk
  participant Hari as Hari (cashier)
  participant Book as Ledger (database)
  participant Bank as Other bank
  Somu->>Desk: payout Rs 250, key order-1001
  Desk->>Hari: who is this? what are his limits?
  Hari->>Book: take the money out FIRST, save payout as pending
  Hari->>Bank: please pay asha@okbank Rs 250
  Bank-->>Hari: paid, accepted, refused, never reached, or no idea
  Note over Hari,Book: paid: settled
  Note over Hari,Book: accepted: processing
  Note over Hari,Book: refused: failed, money back
  Note over Hari,Book: never reached: try the next bank
  Note over Hari,Book: no idea: review, money STAYS held
```

</details>

**In plain words**

1. **Somu's server to Reception desk: payout Rs 250, key order-1001.** Somu's server sends the request with his secret API key and his own order number as the unique key.
2. **Reception desk to Hari (cashier): who is this? what are his limits?.** The desk finds that the key belongs to Somu's test or live wing and passes the job to Hari.
3. **Hari (cashier) to Ledger (database): take the money out FIRST, save payout as pending.** Hari sets the money aside before asking anyone, so Somu can never spend it twice. All in one all-or-nothing page.
4. **Hari (cashier) to Other bank: please pay asha@okbank Rs 250.** Hari asks the road to the other bank (a rail: UPI, IMPS, NEFT or RTGS).
5. **Other bank to Hari (cashier): paid, accepted, refused, never reached, or no idea.** The bank's answer is one of five.
6. **Hari (cashier) to Ledger (database): paid: settled.** Settled means the money arrived. The set-aside money stays gone.
7. **Hari (cashier) to Ledger (database): accepted: processing.** The bank has it and will confirm later by a signed callback.
8. **Hari (cashier) to Ledger (database): refused: failed, money back.** A clear no. The set-aside money returns to Somu's account.
9. **Hari (cashier) to Ledger (database): never reached: try the next bank.** If nothing ever left our side, another bank may be tried. If none is left, failed and money back.
10. **Hari (cashier) to Ledger (database): no idea: review, money STAYS held.** The payment may or may not have gone. Giving the money back could pay twice, so a person decides (see the next story).

**What it teaches:** Take the money first. Five honest answers from a bank. When unsure, hold the money and ask a person.

**Where to read the code:** Layer 6 `tenant/payouts.rs`; Layer 7 `rails/mod.rs`; `bank-docs/guides/tutorial-company.md`.

## Story 6: Hari decides about a stuck payout

One of Somu's payouts is in review: the other bank never answered. The money is held. Hari, now at the operator console, has to find out what really happened.

![Story 6: Hari decides about a stuck payout](../diagrams/story-06.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant HariS as Hari (staff)
  participant Console as Operator console
  participant Desk as Reception desk
  participant Book as Ledger (database)
  participant Bank as Other bank
  Console-->>HariS: Review: payout Rs 300, no clear answer
  HariS->>Bank: phone the bank: did it go?
  HariS->>Console: confirm_settled, and WHY
  Console->>Desk: resolve, with the admin token
  Desk->>Book: write the logbook line FIRST
  Desk->>Book: now settle the payout
  Desk-->>Console: done
```

</details>

**In plain words**

1. **Operator console to Hari (staff): Review: payout Rs 300, no clear answer.** The console's Review tab lists everything a person must decide. Hari sees the payout and the reason.
2. **Hari (staff) to Other bank: phone the bank: did it go?.** Hari checks the real outcome with the other bank. He never guesses.
3. **Hari (staff) to Operator console: confirm_settled, and WHY.** The bank says it went through. Hari chooses confirm_settled. A pop-up makes him write why.
4. **Operator console to Reception desk: resolve, with the admin token.** The console sends the decision with the staff token (constant-time compared, so nobody can guess it by timing).
5. **Reception desk to Ledger (database): write the logbook line FIRST.** Before anything changes, one line goes into the audit logbook: who, what, which payout, why. The logbook cannot be edited.
6. **Reception desk to Ledger (database): now settle the payout.** Only then does the payout become settled.
7. **Reception desk to Operator console: done.** Somu gets a signed message saying the payout settled. Had the bank said no, Hari would choose mark_failed and the money would return.

**What it teaches:** Staff actions are recorded before they happen, with a reason. Decisions about unclear money are made by a person who checked.

**Where to read the code:** Layer 4 `audit.rs`; Layer 5 `review.rs`; Console `ui/operator.js` (Review).

## Story 7: Somu's phone rings: webhooks that are never lost

When a payout settles, Somu's shop must update the order. The bank "phones" Somu's server. Even if the bank restarts at the wrong moment, the message must not be lost.

![Story 7: Somu's phone rings: webhooks that are never lost](../diagrams/story-07.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Book as Ledger (database)
  participant Crew as Night crew
  participant Somu as Somu's server
  participant Desk as Reception desk
  Note over Book: ONE page: update the payout AND queue the message
  Crew->>Book: every 5 seconds: anything to send?
  Crew->>Somu: the message, with a signature stamp
  Note over Somu: is the stamp genuine and fresh?
  Somu-->>Crew: got it (2xx)
  Note over Crew,Somu: no answer? try again later
  Somu->>Desk: missed one? GET /v1/events
```

</details>

**In plain words**

1. **Ledger (database): ONE page: update the payout AND queue the message.** When the payout changes, the message to Somu is written in the same all-or-nothing page. Either both exist or neither does.
2. **Night crew to Ledger (database): every 5 seconds: anything to send?.** The night crew checks the queue every 5 seconds. If the bank restarted, the queued message is still there.
3. **Night crew to Somu's server: the message, with a signature stamp.** The message carries a stamp: a seal made from a secret only the bank and Somu know, plus the time.
4. **Somu's server: is the stamp genuine and fresh?.** Somu's server checks the stamp on the RAW message. A stamp older than 5 minutes is refused, so a copied old message cannot be replayed.
5. **Somu's server to Night crew: got it (2xx).** Somu answers with a success status. The message is marked delivered.
6. **Night crew to Somu's server: no answer? try again later.** If Somu's server is down, the crew tries again after 30 seconds, then 1 minute, 2 minutes, and so on up to 6 hours, up to 12 tries.
7. **Somu's server to Reception desk: missed one? GET /v1/events.** Somu can always read everything he missed. Because a message can arrive twice, his handler must be safe to run twice.

**What it teaches:** The outbox idea: write the message in the same transaction as the change. Sign it. Retry. Let the receiver catch up.

**Where to read the code:** Layer 6 `webhooks.rs`; Layer 8 `worker.rs`; `bank-sdks` `verify_webhook`.

## Story 8: Somu practises with play money: test wing and live wing

Before sending real money, Somu's developer practises. The bank gives him a play-money wing and a real-money wing, with different keys.

![Story 8: Somu practises with play money: test wing and live wing](../diagrams/story-08.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Somu as Somu's server
  participant Desk as Reception desk
  participant Hari as Hari (cashier)
  participant Play as Play bank (simulator)
  participant Bank as Other bank
  Somu->>Desk: a TEST key (bk_test_...)
  Desk->>Hari: test wing only
  Hari->>Play: pay asha@fail
  Play-->>Hari: answers on demand
  Somu->>Desk: a LIVE key (bk_live_...)
  Desk-->>Somu: refused: no real bank connected yet
```

</details>

**In plain words**

1. **Somu's server to Reception desk: a TEST key (bk_test_...).** Somu uses his test key. The desk notes: this is Somu's office, test wing. Every lookup is limited to that.
2. **Reception desk to Hari (cashier): test wing only.** He can see only his own test customers. Nothing in the test wing exists in the live wing, and the reverse.
3. **Hari (cashier) to Play bank (simulator): pay asha@fail.** In the test wing Hari uses the play bank. The ending of the address decides its answer: @fail is refused, @pending stays processing, @timeout gives no answer, @down is unreachable.
4. **Play bank (simulator) to Hari (cashier): answers on demand.** So Somu can see every outcome without real money, and learns what to do for each.
5. **Somu's server to Reception desk: a LIVE key (bk_live_...).** Later Somu tries his live key.
6. **Reception desk to Somu's server: refused: no real bank connected yet.** The live wing has no real bank yet, so nothing can pretend to move real money. Today live mode moves no money at all.

**What it teaches:** Two separate worlds. Mistakes while practising cannot touch real money.

**Where to read the code:** Layer 6 `tenant/mod.rs`; Layer 7 `rails/simulator.rs`.

## Story 9: Hari tries to cheat: the chain of fingerprints

Imagine Hari, alone at night, wants to change an old ledger page from Rs 100 to Rs 10. Can he get away with it?

![Story 9: Hari tries to cheat: the chain of fingerprints](../diagrams/story-09.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant HariS as Hari (staff)
  participant Book as Ledger (database)
  participant Crew as Night crew
  participant Out as Copy outside the bank
  Note over Book: every page carries the previous page's fingerprint
  HariS->>Book: edit page 41: Rs 100 to Rs 10
  Book-->>HariS: refused
  Crew->>Book: every hour: re-check every fingerprint
  Crew-->>Book: ALARM: page 42 does not match page 41
  Crew->>Out: keeps the head fingerprint OUTSIDE the bank
```

</details>

**In plain words**

1. **Ledger (database): every page carries the previous page's fingerprint.** Each page of the ledger (a block) holds a fingerprint (a hash) made from the page before it plus its own contents.
2. **Hari (staff) to Ledger (database): edit page 41: Rs 100 to Rs 10.** Hari tries to change an old page.
3. **Ledger (database) to Hari (staff): refused.** The cabinet itself refuses to change or delete ledger pages (a database rule). To get around it Hari would have to remove that rule first.
4. **Night crew to Ledger (database): every hour: re-check every fingerprint.** Suppose he did get around it. The changed page now has a different fingerprint, so page 42's copy of it no longer matches.
5. **Night crew to Ledger (database): ALARM: page 42 does not match page 41.** The check says exactly where history was changed. The readiness page turns red and the monitoring alarm rings.
6. **Night crew to Copy outside the bank: keeps the head fingerprint OUTSIDE the bank.** Each hour the newest fingerprint (an anchor) is copied to somewhere the bank cannot edit. Even rebuilding the whole chain would disagree with the outside copy.

**What it teaches:** Tamper evidence, not tamper proof: changes show up. Anchors kept outside make cheating very hard.

**Where to read the code:** Layer 8 `chain.rs`; `scripts/publish_anchors.py`; `migrations/0001_init.sql` (append-only).

## Story 10: The night crew and the alarms

Banks do not stop at 5 pm. A crew does chores on a timer, and wall dials tell Hari when something is wrong.

![Story 10: The night crew and the alarms](../diagrams/story-10.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Crew as Night crew
  participant Book as Ledger (database)
  participant HariS as Hari (staff)
  participant Out as Copy outside the bank
  Note over Crew,Book: every 5 s: deliver queued messages
  Note over Crew,Book: every 60 s: close unanswered UPI requests
  Note over Crew,Book: every hour: anchor and re-verify the chain
  Crew-->>HariS: dials on the wall (metrics)
  HariS->>Book: hourly backup, weekly restore drill
  Note over HariS: alarm: open the runbook
```

</details>

**In plain words**

1. **Night crew to Ledger (database): every 5 s: deliver queued messages.** The same crew that phones Somu's server.
2. **Night crew to Ledger (database): every 60 s: close unanswered UPI requests.** Requests nobody answered in time are closed.
3. **Night crew to Ledger (database): every hour: anchor and re-verify the chain.** The check from the last story.
4. **Night crew to Hari (staff): dials on the wall (metrics).** The program publishes numbers: requests, queue sizes, and chain_valid (1 good, 0 bad). A tool (Prometheus) reads them and rings an alarm on the bad ones.
5. **Hari (staff) to Ledger (database): hourly backup, weekly restore drill.** A backup is copied off the machine and encrypted. Once a week the team restores it into a scratch copy and runs the integrity check. A backup nobody has restored is only a hope.
6. **Hari (staff): alarm: open the runbook.** The runbook says, for each alarm, what it means and the first thing to do.

**What it teaches:** Chores on a timer, numbers on a wall, backups you have actually restored.

**Where to read the code:** Layer 8 `worker.rs`, `metrics.rs`; `bank-platform/ops/`; `scripts/restore_drill.sh`.

## Story 11: Ramu forgets his password

Ramu has not opened the app for a month and cannot remember his password. He taps "Forgot password?".

![Story 11: Ramu forgets his password](../diagrams/story-11.png)

<details><summary>Diagram source (Mermaid)</summary>

```mermaid
sequenceDiagram
  autonumber
  participant Ramu as Ramu (customer)
  participant App as Ramu's app
  participant Desk as Reception desk
  participant Guard as Guard (security)
  participant Book as Ledger (database)
  participant Mail as Mail service
  Ramu->>App: I forgot my password
  App->>Desk: send a code to this email
  Desk->>Guard: is there such a customer?
  Guard->>Book: keep a fingerprint of a 6-digit code
  Guard->>Mail: email this code to Ramu
  Desk-->>App: if that email has an account, a code is on its way
  Ramu->>App: the code and a new password
  Guard->>Book: right code? change the password, end every old session
  App-->>Ramu: Back to sign in
```

</details>

**In plain words**

1. **Ramu (customer) to Ramu's app: I forgot my password.** Ramu types his email and asks for a code.
2. **Ramu's app to Reception desk: send a code to this email.** The app hands the email to the reception desk.
3. **Reception desk to Guard (security): is there such a customer?.** The guard looks Ramu up. If there is no such email, the guard simply does nothing, and the desk gives the same answer anyway.
4. **Guard (security) to Ledger (database): keep a fingerprint of a 6-digit code.** The guard makes a random 6-digit code and saves only its fingerprint. The code is good for 10 minutes. Asking again replaces it, and asking twice within a minute is ignored, so nobody can flood Ramu's inbox.
5. **Guard (security) to Mail service: email this code to Ramu.** The code goes to the mail service. The bank does not care which company delivers it: the delivery address is a setting.
6. **Reception desk to Ramu's app: if that email has an account, a code is on its way.** The desk answers the same words whether or not the email exists, so a stranger cannot use this to find out who banks here.
7. **Ramu (customer) to Ramu's app: the code and a new password.** Ramu reads the code in his email and types it with a new password of at least 12 characters. A too-short password is refused before the code is used up.
8. **Guard (security) to Ledger (database): right code? change the password, end every old session.** If the code matches and is fresh, one all-or-nothing change saves the new password and signs Ramu out everywhere, so a thief who knew the old password is thrown out. Five wrong guesses burn the code.
9. **Ramu's app to Ramu (customer): Back to sign in.** Ramu signs in with the new password. If he had two-factor and an MPIN, they still protect him: a reset never switches off a second lock.

**What it teaches:** A reset code is short-lived and limited to five tries, the answer never reveals who has an account, and resetting a password never removes the other locks.

**Where to read the code:** Layer 4 `reset.rs`, `notify.rs`; Layer 2 `routes/auth.rs`; App layer D `security/forgot_password.dart`; Diagram 13 in the architecture page.

## Words to remember

| Word | Ramu, Somu and Hari's meaning |
|---|---|
| transaction | one all-or-nothing page of work |
| idempotency key | the unique code on a request: the same code twice means "same request, do it once" |
| ledger | the book of every money movement, each page stamped with the previous page's fingerprint |
| webhook | the bank phoning Somu's server, with a seal |
| rail | a road money travels on between banks |
| tenant | a company like Somu's shop that uses the bank |
| review | the tray of things only a person (Hari) may decide |
