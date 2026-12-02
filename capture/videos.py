"""Records the demo videos (captioned screen recordings) as .mp4 and .gif:  python3 capture/videos.py [app|phone|consoles]"""
import subprocess
import sys
import tempfile
from pathlib import Path

from consoles import ADMIN, seed_client, sign_in
from demo import *

VIDEOS = Path(__file__).resolve().parent.parent / "videos"
BILLS = account_ids()["Rent and bills"]


def finish(session, name, gif_width=480):
    """Stitch the recorded pictures into name.mp4 and name.gif."""
    session.save_video(VIDEOS / f"{name}.mp4", VIDEOS / f"{name}.gif", gif_width)
    session.close()


def customer_tour(pw, name, size, phone):
    s = Session(pw, size, dark=True, record=True).open()
    low = 100 if phone else 28
    say = lambda text, ms=2200: (s.caption(text, low), s.pause(ms))
    during = lambda text: s.during(text, low)  # spoken while the next action (typing) is recorded
    nav = (lambda c: max(c, key=lambda p: p[1])) if phone else (lambda c: min(c, key=lambda p: p[0]))
    page_btn = (lambda c: min(c, key=lambda p: p[1])) if phone else (lambda c: max(c, key=lambda p: p[0]))

    during("Meet Ramu. He signs in with his email and his password. The app only passes them to the bank, and the bank decides everything. If he has turned on two-factor, the bank also asks for a code from his phone.")
    s.sign_in()
    say("Home: your balance, your accounts as cards, and your latest activity", 3200)

    during("Each account is a card. Tapping one opens its full list of transactions, newest first, so Ramu can check every rupee that came in or went out.")
    s.tap("Everyday savings", exact=False)
    s.pause(1800)
    s.tap("Back", role="*")
    s.pause(600)

    during("Now Ramu pays his rent. He opens Send money, then types the other account's number and the amount. Today you paste the full account id; saved payees are planned. The bank will check his balance before anything moves.")
    s.tap_where("Send", nav)
    s.pause(600)
    s.type_into("Their account id", BILLS)
    s.type_into("Amount", "1500")
    s.pause(600)
    say("Then tap Send, and check it once more before it goes", 2000)
    during("Before the money moves, the bank asks for Ramu's secret M pin. Even a stolen phone that is already unlocked cannot send money without it. Ramu types it, and confirms.")
    s.tap_where("Send", page_btn)
    s.pause(500)
    s.tap("Send", -1)
    s.type_into("MPIN", MPIN)
    s.tap("Confirm")
    s.pause(800)
    say("Sent. If the internet drops, retrying never pays twice", 3200)

    during("To add money, Ramu types an amount and asks for a payment code. He then scans the code with any U P I app on his phone.")
    s.tap_where("Add money", nav)
    s.pause(600)
    s.type_into("Amount", "500")
    s.tap("Get payment code")
    say("Add money by UPI: scan the code with any UPI app", 3500)

    during("In Settings, Ramu can protect his money with a second step: two-factor sign-in, an M pin, and a button that signs him out of every device at once.")
    s.tap_where("Settings", nav)
    s.pause(1500)
    s.tap("Turn on")
    say("Scan this with an authenticator app, then type the 6-digit code", 3500)
    during("Nothing changes until the code is confirmed, so Ramu cancels for now.")
    s.tap("Cancel")
    s.pause(500)

    during("Search jumps anywhere in the app. On a computer, press control K.")
    if phone:
        s.tap("Search", exact=False)
    else:
        s.press("Control+k")
    s.pause(2500)
    s.press("Escape")
    s.pause(400)

    during("Come back later, and the app is locked until Ramu enters his M pin. That is how it protects him if he leaves his phone on a table.")
    s.reload()
    s.pause(2500)
    finish(s, name, 280 if phone else 480)


def console_tour(pw):
    """The company portal, then the operator console, as one captioned recording."""
    secret = seed_client("Bright Mart", None)
    s = Session(pw, (1280, 720), dark=False, record=True)
    page = s.page
    say = lambda text, ms=2400: (s.caption(text), s.pause(ms))
    during = lambda text: s.during(text)  # spoken while the next action is recorded
    click = lambda locator: (s.mark_click(*centre(locator)), locator.click(), s.frame())

    def centre(locator):
        box = locator.bounding_box()
        return (box["x"] + box["width"] / 2, box["y"] + box["height"] / 2) if box else (0, 0)

    def sign_in_with(token):
        page.wait_for_selector("input[type=password]")
        page.fill("input[type=password]", token)
        page.keyboard.press("Enter")
        s.pause(1500)

    page.goto(f"{API}/portal")
    s.pause(600)
    say("For a company that integrates: the client portal", 2400)
    during("Somu's company signs in to its portal with a secret A P I key. That key opens only his own company's data, and nobody else's.")
    sign_in_with(secret)
    say("Test mode: fake money and a simulated bank. Nothing here is real.", 3000)
    for tab, text in [("Customers", "Your customers, and whether their identity is verified"), ("Accounts", "Their accounts and balances"),
                      ("Developers", "Your API keys, docs links and webhook secret")]:
        page.goto(f"{API}/portal#{tab}")
        say(text, 2600)
    page.goto(f"{API}/portal#Payouts")
    say("Send a payout over UPI, IMPS, NEFT or RTGS", 2400)
    boxes = page.locator("input")
    during("Somu sends a payout: he types an amount and the U P I address of the person he is paying.")
    boxes.nth(0).fill("250.00")
    boxes.nth(1).fill("asha@okbank")
    s.pause(600)
    click(page.get_by_role("button", name="Send payout"))
    s.pause(1500)
    say("Settled. The sandbox bank answers on demand: @fail, @pending, @timeout", 3600)
    click(page.get_by_role("button", name="Switch light or dark").first)
    say("Light or dark: your choice, and it is remembered", 2600)
    click(page.get_by_role("button", name="Switch light or dark").first)
    s.pause(500)

    page.goto(f"{API}/dashboard")
    s.pause(600)
    say("For the bank's own team: the operator console", 2400)
    during("Hari, the bank's clerk, signs in with his own operator token. What he may do depends on his role: look, freeze accounts, decide about money, or administer.")
    sign_in_with(ADMIN)
    for tab, text in [("Overview", "Everything at a glance, and one button to verify the whole ledger"), ("Clients", "Onboard clients, keys, limits and fees")]:
        page.goto(f"{API}/dashboard#{tab}")
        say(text, 2800)
    page.goto(f"{API}/dashboard#Review")
    say("Anything the bank was unsure about waits here for a person", 2800)
    click(page.get_by_role("button", name="mark_failed").first)
    say("A person must say why. It goes in the audit log.", 3000)
    click(page.get_by_role("button", name="Cancel"))
    s.pause(400)
    for tab, text in [("Banks", "Which banks carry which payments, and their health"), ("Audit", "Every action staff take is recorded here, before it happens")]:
        page.goto(f"{API}/dashboard#{tab}")
        say(text, 2800)
    s.save_video(VIDEOS / "console-tour.mp4", VIDEOS / "console-tour.gif")
    s.close()


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    with sync_playwright() as pw:
        if which in ("app", "all"):
            customer_tour(pw, "customer-app-tour", (1280, 720), phone=False)
        if which in ("phone", "all"):
            customer_tour(pw, "customer-phone-tour", (390, 844), phone=True)
        if which in ("consoles", "all"):
            console_tour(pw)
