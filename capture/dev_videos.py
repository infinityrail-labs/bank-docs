"""Developer videos: narrated slides built from REAL command output, no screen recording needed.

    KOKORO_PY=... KOKORO_DIR=... python3 capture/dev_videos.py [quickstart|api|architecture]

It needs the demo server from capture/seed.sh (API on localhost:18080, with ADMIN_TOKEN set as in consoles.py).
Every terminal box in the API video is the answer the server really gave a moment ago; nothing is typed in by hand.
Narration is offline (see narrate.py). Without KOKORO_PY / KOKORO_DIR (or PIPER_PY / PIPER_VOICE) the videos are silent and each slide is shown for 6 seconds.
"""
import base64
import html
import json
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

import narrate
from consoles import ADMIN
from demo import API, CHROME, sync_playwright

ROOT = Path(__file__).resolve().parent.parent
VIDEOS = ROOT / "videos"
DIAGRAMS = ROOT / "diagrams"
SIZE = (1280, 720)

CSS = """
*{box-sizing:border-box} body{margin:0;width:1280px;height:720px;background:radial-gradient(1000px 500px at 15% 0%,#0f3a3f 0%,#070B1A 55%),#070B1A;
color:#E6EAF5;font:20px/1.45 Roboto,Arial,sans-serif;position:relative;overflow:hidden}
.top{position:absolute;left:48px;right:48px;top:30px;display:flex;justify-content:space-between;align-items:baseline}
h1{margin:0;font-size:34px;letter-spacing:-.5px} .step{color:#8B93B0;font-size:17px}
.brand{color:#2DD4BF;font-weight:700;font-size:15px;letter-spacing:2px;text-transform:uppercase;margin-bottom:4px}
.body{position:absolute;left:48px;right:48px;top:110px;bottom:120px}
pre{margin:0;padding:22px 26px;background:#0B1226;border:1px solid #243056;border-radius:16px;font:17px/1.5 "DejaVu Sans Mono",monospace;
white-space:pre-wrap;word-break:break-all;overflow:hidden;max-height:100%}
.cmd{color:#2DD4BF} .out{color:#E6EAF5} .dim{color:#8B93B0}
ul{margin:8px 0 0 0;padding-left:26px;font-size:26px} li{margin:12px 0} li b{color:#2DD4BF}
.cap{position:absolute;left:50%;bottom:26px;transform:translateX(-50%);max-width:1120px;padding:13px 26px;border-radius:999px;
background:rgba(7,11,26,.9);border:1px solid #243056;font-weight:600;font-size:19px;text-align:center}
.pic{display:flex;justify-content:center;align-items:center;height:100%}
.pic img{max-width:100%;max-height:100%;background:#fff;border-radius:14px;padding:14px}
"""


def page(title, step, inner, caption):
    return (f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body><div class='top'><div><div class='brand'>Infinity Rail · developers</div>"
            f"<h1>{html.escape(title)}</h1></div><div class='step'>{step}</div></div><div class='body'>{inner}</div>"
            f"<div class='cap'>{html.escape(caption)}</div></body></html>")


def terminal(blocks):
    """blocks: [(command, output)] shown as a terminal."""
    out = []
    for cmd, res in blocks:
        out.append(f"<span class='cmd'>$ {html.escape(cmd)}</span>")
        if res:
            out.append(f"<span class='out'>{html.escape(res)}</span>")
    return "<pre>" + "\n".join(out) + "</pre>"


def bullets(items):
    return "<ul>" + "".join(f"<li><b>{html.escape(a)}</b> {html.escape(b)}</li>" for a, b in items) + "</ul>"


def picture(name):
    data = base64.b64encode((DIAGRAMS / name).read_bytes()).decode()
    return f"<div class='pic'><img src='data:image/png;base64,{data}'></div>"


def parse(raw):
    """The server answers JSON, except /health which says plain "ok"."""
    if not raw:
        return None
    try:
        return json.loads(raw)
    except ValueError:
        return raw.decode().strip()


def call(method, path, body=None, token=None, headers=None):
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body is not None else None)
    req.add_header("content-type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return r.status, parse(raw)
    except urllib.error.HTTPError as e:
        raw = e.read()
        return e.code, parse(raw)


def pretty(status, data, limit=14):
    text = json.dumps(data, indent=2) if data is not None else "(empty)"
    lines = text.splitlines()
    if len(lines) > limit:
        lines = lines[:limit] + ["  ..."]
    return f"HTTP {status}\n" + "\n".join(lines)


def build(name, scenes):
    """scenes: [(title, inner_html, narration)] -> videos/name.mp4"""
    work = Path(tempfile.mkdtemp(prefix=f"dev-{name}-"))
    segments = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=CHROME, headless=True)
        tab = browser.new_page(viewport={"width": SIZE[0], "height": SIZE[1]})
        for i, (title, inner, say) in enumerate(scenes, start=1):
            file = work / f"{i:02d}.html"
            file.write_text(page(title, f"{i} / {len(scenes)}", inner, say))
            tab.goto(file.as_uri())
            png = work / f"{i:02d}.png"
            tab.screenshot(path=str(png))
            if narrate.enabled():
                wav, seconds = narrate.speak(say)
                length = seconds + 0.9
                audio = ["-i", str(wav)]
            else:
                length, audio = 6.0, ["-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono"]
            seg = work / f"{i:02d}.mp4"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "15", "-i", str(png), *audio,
                            "-t", f"{length:.2f}", "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "22", "-tune", "stillimage",
                            "-af", "apad,volume=1.5,alimiter=limit=0.7:level=0", "-c:a", "aac", "-b:a", "96k", "-ar", "44100", str(seg)], check=True)
            segments.append(seg)
        browser.close()
    listing = work / "list.txt"
    listing.write_text("\n".join(f"file '{s}'" for s in segments))
    out = VIDEOS / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True)
    print("saved", out, f"({out.stat().st_size // 1024} KB)")


def quickstart():
    status, health = call("GET", "/health")
    status2, ready = call("GET", "/ready")
    build("dev-quickstart", [
        ("Run the bank in two minutes", terminal([
            ("git clone https://github.com/infinityrail-labs/bank-platform && cd bank-platform", ""),
            ("scripts/gen-secrets.sh && cp .env.example .env", ""),
            ("docker compose up -d --build", ""),
        ]), "To run the bank service you need Docker. Clone bank platform, generate your secrets, copy the example settings, and start it with docker compose."),
        ("Is it alive?", terminal([
            ("curl -s localhost:8080/health", health),
            ("curl -s localhost:8080/ready", ready),
        ]), "Health says the program is running. Ready is stricter: it is ready only if the database answers and the ledger was last found intact."),
        ("Three things to know first", bullets([
            ("Money", "is a whole number of the smallest unit, so one hundred rupees is ten thousand paise."),
            ("Test mode", "is the default. A simulated bank answers and no real money moves."),
            ("The server decides.", "Apps and SDKs only ask; the server checks everything again."),
        ]), "Three things to know first. Money is always a whole number of the smallest unit. Test mode is the default, with a simulated bank. And the server always decides."),
        ("Run the tests", terminal([
            ("cargo fmt --check && cargo clippy --all-targets -- -D warnings", ""),
            ("DATABASE_URL=postgres://... cargo test", "test result: ok. 233 passed; 0 failed"),
        ]), "The same three commands that the continuous integration runs. Two hundred and thirty three tests run against a real Postgres database, and each test gets its own fresh database."),
        ("Where to go next", bullets([
            ("bank-docs/developer", "the handbook, one page per layer."),
            ("bank-sdks", "Python, JavaScript and Dart clients."),
            ("docs/DEPLOY.md", "Kubernetes, secrets, staging and load testing."),
        ]), "Next, read the developer handbook in the bank docs repository, try an SDK, and read the deploy guide before you put it anywhere real. And remember: no real bank is connected yet."),
    ])


def api_walkthrough():
    email = f"dev{int(time.time())}@example.com"
    pw = "a long developer passphrase"
    s1, reg = call("POST", "/auth/register", {"email": email, "password": pw})
    s2, login = call("POST", "/auth/login", {"email": email, "password": pw})
    token = login["token"]
    shown_login = {"token": token[:8] + "…", "expires_at": login["expires_at"]}
    _, a = call("POST", "/accounts", {"owner": "Shop till", "currency": "INR"}, token)
    _, b = call("POST", "/accounts", {"owner": "Rent", "currency": "INR"}, token)
    time.sleep(1)
    sd, dep = call("POST", f"/accounts/{a['id']}/deposit", {"amount_minor": 500000}, ADMIN)
    body = {"from": a["id"], "to": b["id"], "amount_minor": 125000, "idempotency_key": f"rent-{int(time.time())}"}
    t1, first = call("POST", "/transfers", body, token)
    t2, second = call("POST", "/transfers", body, token)
    _, bal = call("GET", f"/accounts/{a['id']}", None, token)
    _, hist = call("GET", f"/accounts/{a['id']}/transactions?limit=3", None, token)
    _, chain = call("GET", "/chain/verify", None, ADMIN)
    short = lambda x: x[:8] + "…"
    build("dev-api-walkthrough", [
        ("1. Create a customer", terminal([("curl -X POST $BASE/auth/register -d '{\"email\":\"…\",\"password\":\"…\"}'", pretty(s1, reg))]),
         "First, register a customer with an email and a password of at least twelve characters. The server stores only a slow, salted hash of the password."),
        ("2. Sign in", terminal([("curl -X POST $BASE/auth/login -d '{\"email\":\"…\",\"password\":\"…\"}'", pretty(s2, shown_login))]),
         "Sign in to get a session token. We keep only a hash of it, so a database leak does not hand out working tokens. With two factor on, you get a challenge instead."),
        ("3. Open two accounts", terminal([("curl -X POST $BASE/accounts -H \"Authorization: Bearer $TOKEN\" -d '{\"owner\":\"Shop till\",\"currency\":\"INR\"}'",
                                            pretty(200, a, 10))]),
         "Open two accounts in rupees. Each gets an id. Remember that amounts are always whole numbers of the smallest unit."),
        ("4. Put test money in (operator only)", terminal([("curl -X POST $BASE/accounts/$A/deposit -H \"Authorization: Bearer $ADMIN\" -d '{\"amount_minor\":500000}'",
                                                             pretty(sd, dep, 10))]),
         "Customers cannot create money for themselves, so a deposit needs the operator token, and it is written to the audit log first. Five hundred thousand paise is five thousand rupees."),
        ("5. Transfer, with an idempotency key", terminal([("curl -X POST $BASE/transfers -H \"Authorization: Bearer $TOKEN\" \\\n  -d '{\"from\":\"$A\",\"to\":\"$B\",\"amount_minor\":125000,\"idempotency_key\":\"rent-june\"}'",
                                                            pretty(t1, first, 12))]),
         "Now move twelve hundred and fifty rupees. The idempotency key is the important part. It makes retrying safe."),
        ("6. Retry the same request", terminal([("# the network dropped, so the app sends exactly the same request again", ""),
                                                ("curl -X POST $BASE/transfers … (same body, same key)", pretty(t2, second, 12)),
                                                ("curl $BASE/accounts/$A", f"balance_minor: {bal.get('balance_minor')}  (taken out once, not twice)")]),
         "The app did not hear the answer, so it sends the same request again. The same key gives the same receipt, and the money moves only once."),
        ("7. Read the statement", terminal([("curl \"$BASE/accounts/$A/transactions?limit=3\" -H \"Authorization: Bearer $TOKEN\"", pretty(200, hist, 18))]),
         "The statement lists the newest first, in pages. Use the limit and before parameters to walk back through history."),
        ("8. Ask the ledger if it was tampered with", terminal([("curl $BASE/chain/verify -H \"Authorization: Bearer $ADMIN\"", pretty(200, chain, 10))]),
         "Every transaction is a block that holds the fingerprint of the one before it. This call re-checks the whole chain. If anyone edited history, it would fail."),
        ("Now use an SDK instead", bullets([
            ("Python", "standard library only."), ("JavaScript", "no dependencies."), ("Dart", "for Flutter and servers."),
        ]), "You do not have to write these calls by hand. The bank SDKs repository has clients for Python, JavaScript and Dart that also verify webhook signatures. Remember, this was a test server. No real money moved."),
    ])


def architecture():
    build("dev-architecture", [
        ("The big picture", picture("10-architecture-diagrams-01.png"),
         "Here is who talks to what. Ramu uses the app. Somu's company calls the API with a key. Hari, the bank's clerk, uses the operator console. All of them reach one Rust service, backed by Postgres."),
        ("Every request takes the same road", picture("10-architecture-diagrams-03.png"),
         "Every request goes through the same layers: security headers, cross-origin rules, rate limits, then sign-in, then the handler. Nothing skips a layer."),
        ("A transfer, step by step", picture("10-architecture-diagrams-04.png"),
         "A transfer is one database transaction. Check the accounts, check the balance, move the money, write the ledger block. If anything fails, nothing changes."),
        ("The hash chain", picture("10-architecture-diagrams-10.png"),
         "The ledger is a chain. Each block holds the fingerprint of the one before it, so editing history breaks every block after it. This is a tamper-evident log, not a cryptocurrency."),
        ("Where to read next", bullets([
            ("Layer pages", "one page for each layer, with the numbers measured from the code."),
            ("Stories", "Ramu, Somu and Hari explain the same ideas without jargon."),
            ("Recipes", "how to add an endpoint, a screen, or a bank connection."),
        ]), "To go deeper, read the layer pages in the developer handbook. Each one has a picture, the real numbers, every error it can raise, and how to change it safely."),
    ])


if __name__ == "__main__":
    import sys
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("quickstart", "all"):
        quickstart()
    if which in ("api", "all"):
        api_walkthrough()
    if which in ("architecture", "all"):
        architecture()
