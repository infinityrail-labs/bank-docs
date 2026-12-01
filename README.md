# Infinity Rail: pictures, videos and guides

Banking software you can hand to other companies, plus a customer app on every platform.

| Repo | What it is |
|---|---|
| [bank-platform](https://github.com/infinityrail-labs/bank-platform) | The Rust service: accounts, payouts, collections, UPI, cards, the ledger, the consoles. |
| [bank-app](https://github.com/infinityrail-labs/bank-app) | The customer app in Flutter (Android, iOS, web, Windows, macOS, Linux). |
| [bank-sdks](https://github.com/infinityrail-labs/bank-sdks) | Client libraries for companies: Python, JavaScript, Dart. |
| **bank-docs** (this one) | Pictures, videos, guides, and the scripts that make them. |

## Watch
| Video | |
|---|---|
| [Customer app on a computer](videos/customer-app-tour.mp4) | Sign in, send money with an MPIN, add money by UPI, security, search, the lock screen. |
| [Customer app on a phone](videos/customer-phone-tour.mp4) | The same on a phone. |
| [Company portal and operator console](videos/console-tour.mp4) | A payout from a company's side, then the bank team's console. |

![Customer app tour](videos/customer-app-tour.gif)

## Read
| Guide | For |
|---|---|
| [The customer app](guides/customer-app.md) | Customers, and anyone who wants to see what they get. |
| [Use the bank through the API](guides/client-integration.md) | A company's developers. |
| [The operator console](guides/operator-console.md) | The bank's own team. |
| [How the code works](guides/how-the-code-works.md) | Anyone, no programming needed. |

## Pictures
<p>
<img src="images/phone-dark/02-home.png" width="200"> <img src="images/phone-dark/08-add-money-upi.png" width="200"> <img src="images/phone-light/02-home.png" width="200"> <img src="images/phone-dark/12-mpin-lock.png" width="200">
</p>

Every screen is in `images/` for phone and desktop, light and dark (`phone-dark`, `phone-light`, `desktop-dark`,
`desktop-light`), and the two web consoles are in `images/consoles/`.

## Make them again
The pictures and videos are made by scripts, so they can be refreshed after the app changes.
```bash
# 1. Start bank-platform (with PLATFORM_MASTER_KEY and UPI_VPA set) and serve the bank-app web build on :8099.
# 2. Fill it with demo data:
bash capture/seed.sh
# 3. Take the pictures and videos (needs: pip install playwright, and Google Chrome):
python3 capture/screenshots.py
python3 capture/consoles.py
python3 capture/videos.py all
```
The demo data is fake. **Nothing here moves real money**: no real bank is connected, and live mode refuses requests until
a licensed partner bank is.
