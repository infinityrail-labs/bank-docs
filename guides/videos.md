# The videos: what each one shows, and how they are made

All six videos have a spoken voiceover. The voice is made **offline** on the computer that builds the videos (Kokoro, an open-source voice model under the Apache-2.0 licence, voice "af_heart"). Nothing is sent to an online service. Each spoken sentence is also shown as a caption.

> Everything on screen is the **test world**: demo data, a simulated bank, no real money.

## For customers and bank staff (screen recordings)
| Video | Length | Who it is for | What you see |
|---|---|---|---|
| [Customer app on a computer](../videos/customer-app-tour.mp4) | about 2 min 20 s | Ramu, the customer | Sign in, accounts, send money with an MPIN, add money by UPI, security settings, search, the lock screen |
| [Customer app on a phone](../videos/customer-phone-tour.mp4) | about 2 min 30 s | Ramu, on a small screen | The same tour at phone width |
| [Company portal and operator console](../videos/console-tour.mp4) | about 1 min 55 s | Somu (a company) and Hari (the bank's staff) | A payout from the company's side, then the bank team's console: review, banks, the audit log |

## For developers (slides built from real command output)
| Video | Length | What you see |
|---|---|---|
| [Run it in two minutes](../videos/dev-quickstart.mp4) | about 55 s | Start the service, check it is alive and ready, three things to know, run the tests |
| [The API, call by call](../videos/dev-api-walkthrough.mp4) | about 93 s | Register, sign in, open accounts, deposit, transfer, a safe retry with the same key, statement, ledger check. **Every answer on screen is what a running server really returned.** |
| [The architecture](../videos/dev-architecture.mp4) | about 60 s | The big picture, the road every request takes, a transfer, the hash chain |

## Honest notes
- The narration now starts *before* each action and keeps talking while the app types and loads. Measured quiet stretches (no voice for 2.5 s or more): console 2 (longest 3.2 s), computer app 7 (longest 5.1 s), phone app 7 (longest 5.3 s). They are mostly the app itself working (signing in, typing a long account number). Nobody has listened to the voice start to finish yet.
- The developer videos are slides, not a screen recording of a terminal. The command output inside them is real, but the commands are shown with placeholders such as `$TOKEN`, and the session token is shortened.
- The quick-start video shows `docker compose` commands without running them: they need your own secrets. The `200 passed` line is the result of the real test run when it was made, not a live run.
- A video shows the app and the docs as they were on the day it was made. Re-make them after big changes (below).

## Make them again
```bash
python3 capture/videos.py all        # the three tours (needs the demo server, the web build and Chrome)
python3 capture/dev_videos.py        # the three developer videos (needs the demo server)
```
Add `KOKORO_PY=... KOKORO_DIR=... KOKORO_VOICE=af_heart` in front of either command for the voiceover (Piper still works as a fallback with `PIPER_PY` and `PIPER_VOICE`). The setup steps are at the top of `capture/narrate.py`. Without them the videos are silent.
Seed the demo server with `capture/seed.sh` first, so the data is the same every time.

## For someone who cannot watch
The same material is in writing: [how the code works](how-the-code-works.md), the [customer app guide](customer-app.md), the [company tutorial](tutorial-company.md), the [operator tutorial](tutorial-operator.md) and the [developer handbook](../developer/README.md).
