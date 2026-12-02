#!/usr/bin/env python3
"""The stories of Ramu, Somu and Hari: the bank explained for a layman. ONE source, two outputs:

    python3 tools/stories.py      writes  guides/ramu-somu-hari.md   (with Mermaid diagrams)
                                           latex/stories-body.tex     (TikZ storyboards; built by latex/layman-stories.tex)

THE CAST
  Ramu  an ordinary customer, using the phone app.
  Somu  a shopkeeper. His shop's computer uses the bank through the API (a "tenant" or client company).
  Hari  the bank's clerk: he is the cashier who moves money, and the staff member at the operator console.
Each story is a list of steps. A step is (from, to, short label, plain words) with a kind:
  "msg" a request, "ret" an answer, "note" something happening inside one person or place."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

ACTORS = {
    "Ramu": "Ramu (customer)", "App": "Ramu's app", "Desk": "Reception desk", "Guard": "Guard (security)",
    "Hari": "Hari (cashier)", "Book": "Ledger (database)", "Somu": "Somu's server", "Bank": "Other bank",
    "Console": "Operator console", "HariS": "Hari (staff)", "Crew": "Night crew", "Play": "Play bank (simulator)", "Out": "Copy outside the bank", "Mail": "Mail service",
}

STORIES = [
    dict(
        id="s1", title="Ramu opens an account and signs in",
        intro="Ramu has just installed the bank's app. He wants to open an account and look at his money.",
        actors=["Ramu", "App", "Desk", "Guard", "Book"],
        steps=[
            ("Ramu", "App", "email and a long password", "Ramu types his email and a password of at least 12 characters. The app is only a messenger: it decides nothing.", "msg"),
            ("App", "Desk", "register", "The app knocks on the bank's reception desk and hands over what Ramu typed. Everything travels over a secure line (HTTPS).", "msg"),
            ("Desk", "Guard", "is the password long enough?", "The reception desk does not judge passwords. It asks the guard. The guard wants 12 to 128 characters.", "msg"),
            ("Guard", "Book", "save a scrambled copy only", "The password is scrambled with Argon2, a deliberately slow scrambler. Only the scramble is saved. Even a thief who steals the cabinet cannot read Ramu's password.", "msg"),
            ("App", "Desk", "now sign in", "Ramu signs in. The desk asks the guard again.", "msg"),
            ("Guard", "Book", "make a session, keep only its fingerprint", "The guard makes a long random token (a pass for 12 hours). Only its fingerprint is saved, so a stolen cabinet cannot be used to sneak in.", "msg"),
            ("Desk", "App", "here is your pass", "The pass goes to the app, which keeps it in the phone's locked safe (secure storage). From now on every request carries it.", "ret"),
            ("App", "Ramu", "Home, with your accounts", "Ramu sees his accounts. If he types a wrong password five times in 15 minutes, the guard locks that email for a while.", "ret"),
        ],
        teaches="Passwords are never stored, only scrambles. A login gives a pass whose fingerprint is stored. Guessers are slowed down.",
        code=["Layer 2 `routes/auth.rs`", "Layer 4 `auth.rs`", "App layer B `app_state.dart`"],
    ),
    dict(
        id="s2", title="Ramu sends Rs 1,500 to Somu (and taps twice)",
        intro="Ramu owes Somu 1,500 rupees for groceries. He sends the money from the app. His signal is bad, so he taps Send twice.",
        actors=["Ramu", "App", "Desk", "Guard", "Hari", "Book"],
        steps=[
            ("Ramu", "App", "send 1500, my MPIN", "Ramu types the amount. The app asks \"Send Rs 1,500?\" and then for his MPIN (a secret 6-digit PIN).", "msg"),
            ("App", "Desk", "transfer + a unique key", "The app writes a unique code for this one attempt (the idempotency key) and sends the request. Ramu's money is a whole number of paise: 150000. No decimals, ever.", "msg"),
            ("Desk", "Guard", "who is this? is the MPIN right?", "The reception desk asks the guard to check Ramu's pass and his MPIN.", "msg"),
            ("Guard", "Desk", "yes", "If the MPIN were wrong five times, it would lock for 30 minutes.", "ret"),
            ("Desk", "Hari", "please move the money", "The desk does not touch money. It hands the job to Hari, the cashier.", "msg"),
            ("Hari", "Book", "open one all-or-nothing page", "Hari starts a database transaction: either everything he does next happens, or none of it.", "msg"),
            ("Hari", "Book", "lock both accounts", "He locks Ramu's and Somu's accounts, always in the same order, so two cashiers can never block each other.", "msg"),
            ("Hari", "Hari", "check: frozen? limit? enough money?", "He checks that the account is Ramu's, is not frozen, is within its limits, and has the money.", "note"),
            ("Hari", "Book", "change both balances, write the ledger, keep the receipt under the key", "Money leaves Ramu and arrives at Somu. Two lines go into the ledger. The receipt is saved under Ramu's unique key.", "msg"),
            ("Hari", "Desk", "receipt", "Hari commits the page. The receipt goes back through the desk to the app: \"Sent\".", "ret"),
            ("App", "Desk", "the SAME key again (Ramu tapped twice)", "The second tap sends the same unique code.", "msg"),
            ("Hari", "Desk", "same receipt, nothing moves", "Hari finds the key already used for the same request and returns the old receipt. The money moved ONCE.", "ret"),
        ],
        teaches="All or nothing. Lock, then check, then change. A repeated key gives the old answer, so retries are safe.",
        code=["Layer 3 `bank.rs` `transfer`", "Layer 4 `security.rs` `require_mpin`", "App layer D `send_money_page.dart`"],
    ),
    dict(
        id="s3", title="Ramu adds money by UPI",
        intro="Ramu wants Rs 500 in his account. He will pay from his UPI app.",
        actors=["Ramu", "App", "Desk", "Bank", "Book"],
        steps=[
            ("Ramu", "App", "add 500", "Ramu types 500 and taps Get payment code.", "msg"),
            ("App", "Desk", "start a UPI session", "The app asks the bank for a payment session for Rs 500.", "msg"),
            ("Desk", "App", "link and QR code", "The bank answers with a upi://pay link and a QR picture. The session lives 5 minutes. The app checks every 3 seconds whether the money arrived.", "ret"),
            ("Ramu", "Bank", "pays in his UPI app", "Ramu scans the QR with any UPI app and pays. This happens outside our bank's program.", "msg"),
            ("Bank", "Desk", "a SIGNED message with the bank reference", "The other bank tells our desk the payment arrived, with a signature (a seal only the real bank can make) and a 12-digit reference number.", "msg"),
            ("Desk", "Book", "amount right? reference new? then credit and mark paid, in one page", "Our program checks the seal, the amount (must match exactly) and that the reference was never used. Then it credits Ramu and marks the session paid together.", "msg"),
            ("Desk", "App", "paid", "The app's next check says paid. Ramu sees his new balance.", "ret"),
            ("Desk", "Book", "if it was late or odd, keep it anyway", "A payment that arrives after 5 minutes is still credited (Ramu really paid) and marked late. A signed message that matches nothing goes into Hari's \"needs a person\" tray. Real money is never thrown away.", "note"),
        ],
        teaches="Only a signed message from the bank adds money. Check the amount, use each reference once, and never lose real money.",
        code=["Layer 5 `payments.rs` `confirm`", "Layer 5 `upi.rs`", "App layer D `add_money_page.dart`"],
    ),
    dict(
        id="s4", title="Ramu protects his money: two-factor and the MPIN",
        intro="Ramu's friend lost his phone and an account was emptied. Ramu decides to add two locks.",
        actors=["Ramu", "App", "Desk", "Guard", "Book"],
        steps=[
            ("Ramu", "App", "set an MPIN", "Ramu opens Settings, then Security. He types his password, then 6 digits that are not obvious (123456 and 000000 are refused), twice.", "msg"),
            ("Guard", "Book", "save a scrambled MPIN", "The MPIN is scrambled like a password. From now on payments ask for it, and the app locks when he leaves and returns.", "msg"),
            ("Ramu", "App", "turn on two-factor", "The app shows a picture (QR). Ramu scans it with an authenticator app. That app now makes a new 6-digit code every 30 seconds.", "msg"),
            ("Ramu", "App", "type the first code", "Typing a valid code proves the authenticator works. The guard switches two-factor on and gives Ramu 10 recovery codes, shown once.", "msg"),
            ("App", "Desk", "next day: email and password", "The next day Ramu signs in. The password is right, but two-factor is on.", "msg"),
            ("Guard", "Desk", "a 5-minute ticket, no pass yet", "The guard does NOT give a pass. He gives a short-lived ticket instead.", "ret"),
            ("App", "Desk", "ticket + the 6-digit code", "Ramu types the code. Each code works only once, and 5 wrong codes tear up the ticket.", "msg"),
            ("Guard", "App", "now the pass", "Only now does Ramu get his pass. A thief with only the password gets nowhere.", "ret"),
            ("Ramu", "Guard", "lost phone: a recovery code", "If Ramu loses his phone, one of his 10 recovery codes signs him in once. He should keep them somewhere safe, not on the phone.", "msg"),
        ],
        teaches="A second proof and a secret PIN. Codes are single-use. Wrong tries are counted in the database so restarting the server does not reset them.",
        code=["Layer 4 `security.rs`", "App layer D `security/`", "`bank-platform/docs/CUSTOMER_SECURITY.md`"],
    ),
    dict(
        id="s5", title="Somu's shop pays a customer back (a payout)",
        intro="Somu runs an online grocery. A customer returned an order, so Somu's computer sends Rs 250 back to asha@okbank. Somu's computer talks to the bank through the API.",
        actors=["Somu", "Desk", "Hari", "Book", "Bank"],
        steps=[
            ("Somu", "Desk", "payout Rs 250, key order-1001", "Somu's server sends the request with his secret API key and his own order number as the unique key.", "msg"),
            ("Desk", "Hari", "who is this? what are his limits?", "The desk finds that the key belongs to Somu's test or live wing and passes the job to Hari.", "msg"),
            ("Hari", "Book", "take the money out FIRST, save payout as pending", "Hari sets the money aside before asking anyone, so Somu can never spend it twice. All in one all-or-nothing page.", "msg"),
            ("Hari", "Bank", "please pay asha@okbank Rs 250", "Hari asks the road to the other bank (a rail: UPI, IMPS, NEFT or RTGS).", "msg"),
            ("Bank", "Hari", "paid, accepted, refused, never reached, or no idea", "The bank's answer is one of five.", "ret"),
            ("Hari", "Book", "paid: settled", "Settled means the money arrived. The set-aside money stays gone.", "note"),
            ("Hari", "Book", "accepted: processing", "The bank has it and will confirm later by a signed callback.", "note"),
            ("Hari", "Book", "refused: failed, money back", "A clear no. The set-aside money returns to Somu's account.", "note"),
            ("Hari", "Book", "never reached: try the next bank", "If nothing ever left our side, another bank may be tried. If none is left, failed and money back.", "note"),
            ("Hari", "Book", "no idea: review, money STAYS held", "The payment may or may not have gone. Giving the money back could pay twice, so a person decides (see the next story).", "note"),
        ],
        teaches="Take the money first. Five honest answers from a bank. When unsure, hold the money and ask a person.",
        code=["Layer 6 `tenant/payouts.rs`", "Layer 7 `rails/mod.rs`", "`bank-docs/guides/tutorial-company.md`"],
    ),
    dict(
        id="s6", title="Hari decides about a stuck payout",
        intro="One of Somu's payouts is in review: the other bank never answered. The money is held. Hari, now at the operator console, has to find out what really happened.",
        actors=["HariS", "Console", "Desk", "Book", "Bank"],
        steps=[
            ("Console", "HariS", "Review: payout Rs 300, no clear answer", "The console's Review tab lists everything a person must decide. Hari sees the payout and the reason.", "ret"),
            ("HariS", "Bank", "phone the bank: did it go?", "Hari checks the real outcome with the other bank. He never guesses.", "msg"),
            ("HariS", "Console", "confirm_settled, and WHY", "The bank says it went through. Hari chooses confirm_settled. A pop-up makes him write why.", "msg"),
            ("Console", "Desk", "resolve, with the admin token", "The console sends the decision with the staff token (constant-time compared, so nobody can guess it by timing).", "msg"),
            ("Desk", "Book", "write the logbook line FIRST", "Before anything changes, one line goes into the audit logbook: who, what, which payout, why. The logbook cannot be edited.", "msg"),
            ("Desk", "Book", "now settle the payout", "Only then does the payout become settled.", "msg"),
            ("Desk", "Console", "done", "Somu gets a signed message saying the payout settled. Had the bank said no, Hari would choose mark_failed and the money would return.", "ret"),
        ],
        teaches="Staff actions are recorded before they happen, with a reason. Decisions about unclear money are made by a person who checked.",
        code=["Layer 4 `audit.rs`", "Layer 5 `review.rs`", "Console `ui/operator.js` (Review)"],
    ),
    dict(
        id="s7", title="Somu's phone rings: webhooks that are never lost",
        intro="When a payout settles, Somu's shop must update the order. The bank \"phones\" Somu's server. Even if the bank restarts at the wrong moment, the message must not be lost.",
        actors=["Book", "Crew", "Somu", "Desk"],
        steps=[
            ("Book", "Book", "ONE page: update the payout AND queue the message", "When the payout changes, the message to Somu is written in the same all-or-nothing page. Either both exist or neither does.", "note"),
            ("Crew", "Book", "every 5 seconds: anything to send?", "The night crew checks the queue every 5 seconds. If the bank restarted, the queued message is still there.", "msg"),
            ("Crew", "Somu", "the message, with a signature stamp", "The message carries a stamp: a seal made from a secret only the bank and Somu know, plus the time.", "msg"),
            ("Somu", "Somu", "is the stamp genuine and fresh?", "Somu's server checks the stamp on the RAW message. A stamp older than 5 minutes is refused, so a copied old message cannot be replayed.", "note"),
            ("Somu", "Crew", "got it (2xx)", "Somu answers with a success status. The message is marked delivered.", "ret"),
            ("Crew", "Somu", "no answer? try again later", "If Somu's server is down, the crew tries again after 30 seconds, then 1 minute, 2 minutes, and so on up to 6 hours, up to 12 tries.", "note"),
            ("Somu", "Desk", "missed one? GET /v1/events", "Somu can always read everything he missed. Because a message can arrive twice, his handler must be safe to run twice.", "msg"),
        ],
        teaches="The outbox idea: write the message in the same transaction as the change. Sign it. Retry. Let the receiver catch up.",
        code=["Layer 6 `webhooks.rs`", "Layer 8 `worker.rs`", "`bank-sdks` `verify_webhook`"],
    ),
    dict(
        id="s8", title="Somu practises with play money: test wing and live wing",
        intro="Before sending real money, Somu's developer practises. The bank gives him a play-money wing and a real-money wing, with different keys.",
        actors=["Somu", "Desk", "Hari", "Play", "Bank"],
        steps=[
            ("Somu", "Desk", "a TEST key (bk_test_...)", "Somu uses his test key. The desk notes: this is Somu's office, test wing. Every lookup is limited to that.", "msg"),
            ("Desk", "Hari", "test wing only", "He can see only his own test customers. Nothing in the test wing exists in the live wing, and the reverse.", "msg"),
            ("Hari", "Play", "pay asha@fail", "In the test wing Hari uses the play bank. The ending of the address decides its answer: @fail is refused, @pending stays processing, @timeout gives no answer, @down is unreachable.", "msg"),
            ("Play", "Hari", "answers on demand", "So Somu can see every outcome without real money, and learns what to do for each.", "ret"),
            ("Somu", "Desk", "a LIVE key (bk_live_...)", "Later Somu tries his live key.", "msg"),
            ("Desk", "Somu", "refused: no real bank connected yet", "The live wing has no real bank yet, so nothing can pretend to move real money. Today live mode moves no money at all.", "ret"),
        ],
        teaches="Two separate worlds. Mistakes while practising cannot touch real money.",
        code=["Layer 6 `tenant/mod.rs`", "Layer 7 `rails/simulator.rs`"],
    ),
    dict(
        id="s9", title="Hari tries to cheat: the chain of fingerprints",
        intro="Imagine Hari, alone at night, wants to change an old ledger page from Rs 100 to Rs 10. Can he get away with it?",
        actors=["HariS", "Book", "Crew", "Out"],
        steps=[
            ("Book", "Book", "every page carries the previous page's fingerprint", "Each page of the ledger (a block) holds a fingerprint (a hash) made from the page before it plus its own contents.", "note"),
            ("HariS", "Book", "edit page 41: Rs 100 to Rs 10", "Hari tries to change an old page.", "msg"),
            ("Book", "HariS", "refused", "The cabinet itself refuses to change or delete ledger pages (a database rule). To get around it Hari would have to remove that rule first.", "ret"),
            ("Crew", "Book", "every hour: re-check every fingerprint", "Suppose he did get around it. The changed page now has a different fingerprint, so page 42's copy of it no longer matches.", "msg"),
            ("Crew", "Book", "ALARM: page 42 does not match page 41", "The check says exactly where history was changed. The readiness page turns red and the monitoring alarm rings.", "ret"),
            ("Crew", "Out", "keeps the head fingerprint OUTSIDE the bank", "Each hour the newest fingerprint (an anchor) is copied to somewhere the bank cannot edit. Even rebuilding the whole chain would disagree with the outside copy.", "msg"),
        ],
        teaches="Tamper evidence, not tamper proof: changes show up. Anchors kept outside make cheating very hard.",
        code=["Layer 8 `chain.rs`", "`scripts/publish_anchors.py`", "`migrations/0001_init.sql` (append-only)"],
    ),
    dict(
        id="s10", title="The night crew and the alarms",
        intro="Banks do not stop at 5 pm. A crew does chores on a timer, and wall dials tell Hari when something is wrong.",
        actors=["Crew", "Book", "HariS", "Out"],
        steps=[
            ("Crew", "Book", "every 5 s: deliver queued messages", "The same crew that phones Somu's server.", "note"),
            ("Crew", "Book", "every 60 s: close unanswered UPI requests", "Requests nobody answered in time are closed.", "note"),
            ("Crew", "Book", "every hour: anchor and re-verify the chain", "The check from the last story.", "note"),
            ("Crew", "HariS", "dials on the wall (metrics)", "The program publishes numbers: requests, queue sizes, and chain_valid (1 good, 0 bad). A tool (Prometheus) reads them and rings an alarm on the bad ones.", "ret"),
            ("HariS", "Book", "hourly backup, weekly restore drill", "A backup is copied off the machine and encrypted. Once a week the team restores it into a scratch copy and runs the integrity check. A backup nobody has restored is only a hope.", "msg"),
            ("HariS", "HariS", "alarm: open the runbook", "The runbook says, for each alarm, what it means and the first thing to do.", "note"),
        ],
        teaches="Chores on a timer, numbers on a wall, backups you have actually restored.",
        code=["Layer 8 `worker.rs`, `metrics.rs`", "`bank-platform/ops/`", "`scripts/restore_drill.sh`"],
    ),
    dict(
        id="s11", title="Ramu forgets his password",
        intro="Ramu has not opened the app for a month and cannot remember his password. He taps \"Forgot password?\".",
        actors=["Ramu", "App", "Desk", "Guard", "Book", "Mail"],
        steps=[
            ("Ramu", "App", "I forgot my password", "Ramu types his email and asks for a code.", "msg"),
            ("App", "Desk", "send a code to this email", "The app hands the email to the reception desk.", "msg"),
            ("Desk", "Guard", "is there such a customer?", "The guard looks Ramu up. If there is no such email, the guard simply does nothing, and the desk gives the same answer anyway.", "msg"),
            ("Guard", "Book", "keep a fingerprint of a 6-digit code", "The guard makes a random 6-digit code and saves only its fingerprint. The code is good for 10 minutes. Asking again replaces it, and asking twice within a minute is ignored, so nobody can flood Ramu's inbox.", "msg"),
            ("Guard", "Mail", "email this code to Ramu", "The code goes to the mail service. The bank does not care which company delivers it: the delivery address is a setting.", "msg"),
            ("Desk", "App", "if that email has an account, a code is on its way", "The desk answers the same words whether or not the email exists, so a stranger cannot use this to find out who banks here.", "ret"),
            ("Ramu", "App", "the code and a new password", "Ramu reads the code in his email and types it with a new password of at least 12 characters. A too-short password is refused before the code is used up.", "msg"),
            ("Guard", "Book", "right code? change the password, end every old session", "If the code matches and is fresh, one all-or-nothing change saves the new password and signs Ramu out everywhere, so a thief who knew the old password is thrown out. Five wrong guesses burn the code.", "msg"),
            ("App", "Ramu", "Back to sign in", "Ramu signs in with the new password. If he had two-factor and an MPIN, they still protect him: a reset never switches off a second lock.", "ret"),
        ],
        teaches="A reset code is short-lived and limited to five tries, the answer never reveals who has an account, and resetting a password never removes the other locks.",
        code=["Layer 4 `reset.rs`, `notify.rs`", "Layer 2 `routes/auth.rs`", "App layer D `security/forgot_password.dart`", "Diagram 13 in the architecture page"],
    ),
]


# ---------------------------------------------------------------- Markdown
def mermaid(story):
    lines = ["```mermaid", "sequenceDiagram", "  autonumber"]
    for a in story["actors"]:
        lines.append(f"  participant {a} as {ACTORS[a].replace(';', ',')}")
    for frm, to, short, words, kind in story["steps"]:
        short = short.replace(";", ",").replace("#", "")
        if kind == "note":
            lines.append(f"  Note over {frm}: {short}" if frm == to else f"  Note over {frm},{to}: {short}")
        else:
            arrow = "-->>" if kind == "ret" else "->>"
            lines.append(f"  {frm}{arrow}{to}: {short}")
    lines.append("```")
    return "\n".join(lines)


def markdown():
    out = ["# Ramu, Somu and Hari: the bank for a layman",
           "",
           "Three people appear in every story in this handbook:",
           "",
           "| Who | Is... | In the program |",
           "|---|---|---|",
           "| **Ramu** | an ordinary customer with the phone app | the Flutter app and the customer endpoints |",
           "| **Somu** | a shopkeeper whose shop's computer uses the bank through the API | a **tenant** (client company) with API keys, payouts and webhooks |",
           "| **Hari** | the bank's clerk: the cashier who moves money, and the staff member at the operator console | the banking rules (layer 3) and the operator console |",
           "",
           "Each story has a **picture**, then the same steps in plain words, then **what it teaches** and **where to read the code**. No banking or programming knowledge is needed.",
           "",
           "> Remember: **Ramu = customer, Somu = company, Hari = bank clerk.** No real bank is connected, so live mode moves no money.",
           ""]
    for i, s in enumerate(STORIES, 1):
        out += [f"## Story {i}: {s['title']}", "", s["intro"], "", mermaid(s), "", "**In plain words**", ""]
        for n, (frm, to, short, words, kind) in enumerate(s["steps"], 1):
            who = ACTORS[frm] if frm == to else f"{ACTORS[frm]} to {ACTORS[to]}"
            out.append(f"{n}. **{who}: {short}.** {words}")
        out += ["", f"**What it teaches:** {s['teaches']}", "", "**Where to read the code:** " + "; ".join(s["code"]) + ".", ""]
    out += ["## Words to remember", "",
            "| Word | Ramu, Somu and Hari's meaning |", "|---|---|",
            "| transaction | one all-or-nothing page of work |", "| idempotency key | the unique code on a request: the same code twice means \"same request, do it once\" |",
            "| ledger | the book of every money movement, each page stamped with the previous page's fingerprint |",
            "| webhook | the bank phoning Somu's server, with a seal |", "| rail | a road money travels on between banks |",
            "| tenant | a company like Somu's shop that uses the bank |", "| review | the tray of things only a person (Hari) may decide |", ""]
    return "\n".join(out)


# ---------------------------------------------------------------- LaTeX
def tex(text):
    table = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}
    return "".join(table.get(c, c) for c in text).replace("`", "")


def latex():
    out = ["% GENERATED by tools/stories.py. Do not edit by hand: edit the stories in tools/stories.py and run it again."]
    for i, s in enumerate(STORIES, 1):
        actors = s["actors"]
        x = {a: n * 6.4 for n, a in enumerate(actors)}
        height = 1.3 + 1.15 * len(s["steps"])
        out.append(rf"\newpage\figtitle{{Story {i}: {tex(s['title'])}}}{{{tex(s['intro'])}}}")
        out.append(r"\begin{center}\adjustbox{max width=\textwidth,max height=0.46\textheight}{%")
        out.append(r"\begin{tikzpicture}")
        for a in actors:
            out.append(rf"  \node[part, minimum width=30mm] at ({x[a]},0) {{{tex(ACTORS[a])}}};")
        out.append(rf"  \lifelines{{{','.join(str(x[a]) for a in actors)}}}{{-0.6}}{{{-height}}}")
        y = 1.4
        for n, (frm, to, short, words, kind) in enumerate(s["steps"], 1):
            label = tex(f"{n}. {short}")
            if kind == "note":
                x0, x1 = min(x[frm], x[to]), max(x[frm], x[to])
                cx = (x0 + x1) / 2
                width = max(x1 - x0 + 4.4, 4.6)
                out.append(rf"  \node[note, fill=softamber, draw=orange!80!black, text width={width * 10 - 6:.0f}mm, minimum width={width * 10:.0f}mm] at ({cx},{-y}) {{{label}}};")
            elif frm == to:
                out.append(rf"  \node[note, text width=52mm] at ({x[frm] + 0.0},{-y}) {{{label}}};")
            elif kind == "ret":
                out.append(rf"  \ret{{{x[frm]}}}{{{x[to]}}}{{{-y}}}{{{label}}}")
            else:
                out.append(rf"  \msg{{{x[frm]}}}{{{x[to]}}}{{{-y}}}{{{label}}}")
            y += 1.15
        out.append(r"\end{tikzpicture}}\end{center}")
        out.append(r"\vspace{2mm}{\small\textbf{In plain words}}\par\vspace{1mm}")
        out.append(r"\begin{enumerate}\setlength\itemsep{0pt}\small")
        for n, (frm, to, short, words, kind) in enumerate(s["steps"], 1):
            out.append(rf"\item \textbf{{{tex(ACTORS[frm] if frm == to else ACTORS[frm] + ' to ' + ACTORS[to])}.}} {tex(words)}")
        out.append(r"\end{enumerate}")
        out.append(rf"\noindent\fcolorbox{{teal}}{{softteal}}{{\parbox{{0.97\textwidth}}{{\small\textbf{{What it teaches:}} {tex(s['teaches'])}\\ \textbf{{Where to read the code:}} {tex('; '.join(s['code']))}.}}}}")
    return "\n".join(out) + "\n"


def check():
    """Every actor a step uses must be listed in its story (so each is drawn)."""
    for s in STORIES:
        for frm, to, *_ in s["steps"]:
            for a in (frm, to):
                assert a in s["actors"], f"story {s['id']}: actor {a} is used but not listed"


if __name__ == "__main__":
    check()
    (ROOT / "guides" / "ramu-somu-hari.md").write_text(markdown())
    (ROOT / "latex" / "stories-body.tex").write_text(latex())
    print(f"{len(STORIES)} stories, {sum(len(s['steps']) for s in STORIES)} steps -> guides/ramu-somu-hari.md and latex/stories-body.tex")
