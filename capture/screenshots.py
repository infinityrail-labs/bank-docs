"""Takes the demo screenshots: python3 capture/screenshots.py  (needs the demo server, the web app and seed.sh)."""
from pathlib import Path

from demo import *

OUT = Path(__file__).resolve().parent.parent / "images"
BILLS = account_ids()["Rent and bills"]


def scenes(s, folder, phone):
    shot = lambda n, name: s.shot(OUT / folder / f"{n:02d}-{name}.png")
    # Buttons with the same name appear twice (navigation and the page): navigation is the bottom bar on a phone,
    # the left rail on wide screens.
    nav = (lambda c: max(c, key=lambda p: p[1])) if phone else (lambda c: min(c, key=lambda p: p[0]))
    page_btn = (lambda c: min(c, key=lambda p: p[1])) if phone else (lambda c: max(c, key=lambda p: p[0]))
    go = lambda name: (s.tap_where(name, nav), s.pause(900))

    s.open()
    shot(1, "sign-in")
    s.sign_in()
    s.pause(1800)
    shot(2, "home")

    s.tap("Everyday savings", exact=False)
    s.pause(1500)
    shot(3, "statement")
    s.tap("Back", role="*") if s._centres("Back", True, "*") else s.page.go_back()
    s.pause(1000)

    go("Send")
    s.type_into("Their account id", BILLS)
    s.type_into("Amount", "1500")
    shot(4, "send-money")
    s.tap_where("Send", page_btn)
    s.pause(900)
    shot(5, "send-confirm")
    s.tap("Send", -1)
    s.pause(900)
    shot(6, "send-mpin")
    s.type_into("MPIN", MPIN)
    s.tap("Confirm")
    s.pause(2200)
    shot(7, "send-done")

    go("Add money")
    s.type_into("Amount", "500")
    s.tap("Get payment code")
    s.pause(2500)
    shot(8, "add-money-upi")

    go("Settings")
    s.pause(600)
    shot(9, "settings-security")
    s.tap("Turn on")
    s.pause(1500)
    shot(10, "two-factor-setup")
    s.tap("Cancel")
    s.pause(600)

    if phone:
        s.tap("Search", exact=False)
    else:
        s.press("Control+k")  # the keyboard shortcut people use on a computer
    s.pause(1200)
    shot(11, "command-palette")
    s.press("Escape")
    s.pause(600)

    s.reload()  # a fresh start with a saved session: the MPIN lock covers the app
    s.pause(1500)
    shot(12, "mpin-lock")


with sync_playwright() as pw:
    for folder, size, dark, phone in [
        ("desktop-dark", (1400, 860), True, False),
        ("desktop-light", (1400, 860), False, False),
        ("phone-dark", (390, 844), True, True),
        ("phone-light", (390, 844), False, True),
    ]:
        print("==", folder)
        session = Session(pw, size, dark=dark)
        try:
            scenes(session, folder, phone)
        finally:
            session.close()
