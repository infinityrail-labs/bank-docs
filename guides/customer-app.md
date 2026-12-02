# The customer app: a walkthrough

One app, one codebase, on **Android, iOS, web, Windows, macOS and Linux**. It only ever *asks* the bank and *shows* the
answer; every money decision is made by the server.

<p><img src="../images/phone-dark/02-home.png" width="260" alt="Home on a phone"> <img src="../images/phone-light/02-home.png" width="260" alt="Home in light mode"></p>

## Sign in
Email and password. If you turned on two-factor, a second screen asks for the 6-digit code from your authenticator app
(or a recovery code).

<img src="../images/desktop-dark/01-sign-in.png" width="640" alt="Sign in">

## Home
Your total balance, your accounts as swipeable bank cards, quick buttons (Send, Add money, Statement, New account), a
seven-day money in/out chart and your latest activity. Press **Ctrl+K** (Cmd+K on a Mac), or tap the search icon, to jump
anywhere.

<img src="../images/desktop-dark/02-home.png" width="760" alt="Home on a computer">

## Statement
Tap a card to see every transaction, newest first, grouped by day, with the balance after each one.

<img src="../images/phone-dark/03-statement.png" width="260" alt="Statement">

## Send money
Pick the account to send from, enter the other account's id and an amount, then confirm. If you set an MPIN, you type it
before anything leaves.

If your connection drops and you tap Send again, the app sends the **same unique key**, so the bank knows it is a retry and
the money moves **once**.

<p><img src="../images/phone-dark/04-send-money.png" width="220"> <img src="../images/phone-dark/05-send-confirm.png" width="220"> <img src="../images/phone-dark/06-send-mpin.png" width="220"> <img src="../images/phone-dark/07-send-done.png" width="220"></p>

## Add money by UPI
Enter an amount to get a UPI QR code. Scan it with any UPI app (or tap *Open UPI app* on a phone). The screen updates when
the bank confirms the payment.

<img src="../images/phone-dark/08-add-money-upi.png" width="260" alt="UPI QR code">

## Security (Settings)
| Feature | What it does |
|---|---|
| **Two-factor sign-in** | After the password, sign-in needs a 6-digit code from an authenticator app. Ten one-time recovery codes are shown once. |
| **Fingerprint or face unlock** | Optional (Settings > Security, only if your phone has one set up and you have an MPIN). It opens the app instead of typing the MPIN. **Sending money still asks for your MPIN.** |
| **MPIN** | 6 digits. Asked before sending money, and when the app opens or returns from the background. Five wrong tries lock it for 30 minutes. |
| **Sign out everywhere** | Ends your session on every device. |

<p><img src="../images/phone-dark/09-settings-security.png" width="220"> <img src="../images/phone-dark/10-two-factor-setup.png" width="220"> <img src="../images/phone-dark/12-mpin-lock.png" width="220"></p>

## Light and dark
It follows your phone or computer, or you choose in Settings (or with the sun/moon button).

<p><img src="../images/desktop-light/02-home.png" width="480"> <img src="../images/desktop-dark/02-home.png" width="480"></p>

## Not built yet (honest list)
Password reset works by an emailed code (**Forgot password?** on the sign-in screen). Fingerprint/face unlock exists but has only been tested with a fake sensor, not a real phone. No SMS codes, no push notifications, no certificate pinning. Sending to
someone else needs their full account id (a real product would add names or phone/UPI aliases).
