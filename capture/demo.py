"""Small helpers for driving the Flutter web app with Playwright (screenshots and screen recordings).

The app draws to a canvas, so we switch on Flutter's accessibility tree: that gives every button and field a
label we can find, exactly like a screen reader would.
"""
import json
import re
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

import narrate

APP = "http://localhost:8099"
API = "http://localhost:18080"
EMAIL = "asha@example.com"
PASSWORD = "correct horse battery staple"
MPIN = "482915"
CHROME = "/usr/bin/google-chrome"


def api(method, path, body=None, token=None):
    """Call the bank API directly (used to look up account ids)."""
    req = urllib.request.Request(API + path, method=method, data=json.dumps(body).encode() if body else None)
    req.add_header("content-type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req) as r:
        raw = r.read()
        return json.loads(raw) if raw else None


def account_ids():
    token = api("POST", "/auth/login", {"email": EMAIL, "password": PASSWORD})["token"]
    return {a["owner"]: a["id"] for a in api("GET", "/accounts", token=token)}


class Session:
    """One browser window on the app: `Session(size, dark, video_dir)`."""

    def __init__(self, pw, size, dark=False, record=False):
        self.browser = pw.chromium.launch(executable_path=CHROME, headless=True)
        options = {
            "viewport": {"width": size[0], "height": size[1]},
            "color_scheme": "dark" if dark else "light",
            "device_scale_factor": 2 if size[0] < 600 else 1,
        }
        self.context = self.browser.new_context(**options)
        self.page = self.context.new_page()
        # Recording: headless Chrome gives no video of its own here, so we photograph the page many times a second
        # while we wait (see `pause`) and stitch the photos together afterwards (see `save_video`).
        self.record = record
        self.size = size
        self.frames = []  # (file, time taken)
        self.log = []  # (time, what we did), so silent stretches can be traced back to script lines
        self.voice = []  # (time the caption appeared, spoken .wav, seconds), when narration is on
        self.speech_until = 0.0  # no new scene until the voice has finished
        self.frame_dir = Path(tempfile.mkdtemp()) if record else None

    def open(self):
        self.page.goto(APP)
        self.page.wait_for_selector("flt-semantics-placeholder", state="attached", timeout=45000)
        self.page.wait_for_timeout(1200)
        for _ in range(10):  # switch on the accessibility tree, and wait until it is really there
            self.page.evaluate("document.querySelector('flt-semantics-placeholder')?.click()")
            self.page.wait_for_timeout(500)
            if self.page.locator("flt-semantics").count() > 0:
                break
        self.page.wait_for_timeout(500)
        return self

    def reload(self):
        return self.open()

    def frame(self):
        """Take one picture of the page for the video."""
        if not self.record:
            return
        path = self.frame_dir / f"{len(self.frames):06d}.jpg"
        # A phone is drawn at 2x, which makes every picture slow to take; normal size is plenty for a phone video.
        self.page.screenshot(path=str(path), type="jpeg", quality=82, scale="css" if self.size[0] < 600 else "device")
        self.frames.append((path, time.time()))

    def pause(self, ms=700):
        """Wait; while recording, keep taking pictures so the video shows the page moving."""
        self.log.append((time.time(), f"pause {ms}"))
        if not self.record:
            self.page.wait_for_timeout(ms)
            return
        end = max(time.time() + ms / 1000, self.speech_until)
        while time.time() < end:
            self.frame()

    def mark_click(self, x, y):
        """Show a quick ring where we click, so a viewer can follow the mouse."""
        if not self.record:
            return
        self.page.evaluate(
            """([x, y]) => { const d = document.createElement('div');
                 d.style.cssText = `position:fixed;left:${x - 22}px;top:${y - 22}px;width:44px;height:44px;border-radius:50%;` +
                   'border:3px solid #2DD4BF;box-shadow:0 0 18px #7C3AED;z-index:2147483646;pointer-events:none;' +
                   'transition:transform .5s,opacity .5s;transform:scale(.5);opacity:1';
                 document.body.appendChild(d);
                 requestAnimationFrame(() => { d.style.transform = 'scale(1.3)'; d.style.opacity = '0'; });
                 setTimeout(() => d.remove(), 700); }""",
            [x, y],
        )

    # A quiet moment in the recording (the app was busy, nobody was speaking) is shown for at most this long.
    QUIET_CAP = 1.0

    def save_video(self, mp4, gif, gif_width=480):
        """Stitch the pictures into an .mp4 and a small looping .gif, each picture shown for as long as it was current.

        The recorder takes no pictures while it waits for the app, so those waits would be a frozen screen and silence.
        We shorten every such wait to QUIET_CAP seconds, EXCEPT while the voice is speaking (the picture is then held
        until the voice has finished). The spoken lines are moved earlier by exactly what was cut, so they still line up."""
        import subprocess
        speech = [(when, when + seconds) for when, _wav, seconds in self.voice]
        end_time = self.frames[-1][1] + 1.2
        starts = [t for _, t in self.frames] + [end_time]
        lines, cut_before, kept_starts = [], 0.0, []
        for i, (path, t) in enumerate(self.frames):
            a, b = t, starts[i + 1]
            gap = max(b - a, 0.04)
            spoken_until = max([min(e, b) - a for (st, e) in speech if st < b and e > a] or [0.0])
            keep = gap if gap <= self.QUIET_CAP else max(self.QUIET_CAP, spoken_until)
            kept_starts.append((a, a - cut_before, keep))
            lines.append(f"file '{path}'\nduration {keep:.3f}")
            cut_before += gap - keep
        lines.append(f"file '{self.frames[-1][0]}'")

        def moved(when):
            """Where on the shortened timeline a moment of the original recording now falls."""
            for a, new_a, keep in reversed(kept_starts):
                if when >= a:
                    return new_a + min(when - a, keep)
            return 0.0

        # Report silent stretches (no voice for 2.5 s or more) and what the script was doing in each.
        spans = sorted(speech)
        quiet_from = self.frames[0][1]
        for st, en in spans + [(end_time, end_time)]:
            if st - quiet_from >= 2.5:
                what = [f"{name}" for (when, name) in self.log if quiet_from <= when < st]
                print(f"  silent {st - quiet_from:4.1f}s at {quiet_from - self.frames[0][1]:5.1f}s: {' > '.join(what)[:150]}")
            quiet_from = max(quiet_from, en)
        first = self.frames[0][1]
        voice = [(moved(when) - moved(first), wav) for when, wav, _seconds in self.voice]
        listing = self.frame_dir / "frames.txt"
        listing.write_text("\n".join(lines))
        Path(mp4).parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing), "-vf", "fps=15,format=yuv420p",
                        "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-movflags", "+faststart", str(mp4)], check=True)
        narrate.mix_into(mp4, voice, 0.0)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4), "-vf", f"fps=6,scale={gif_width}:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
                        str(gif)], check=True)
        print("saved", mp4, f"({Path(mp4).stat().st_size // 1024} KB)", gif, f"({Path(gif).stat().st_size // 1024} KB)", f"[cut {cut_before:.0f}s of waiting]")

    def shot(self, path):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.page.screenshot(path=str(path))
        print("saved", path)

    def during(self, text, bottom=28):
        """Caption and speak `text` WITHOUT waiting: the voice runs while the next action (typing, tapping) is recorded.
        Any later pause() waits until the voice has finished, so scenes never overlap."""
        self.caption(text, bottom)

    def caption(self, text, bottom=28):
        """Show a caption bar at the bottom of the page (it ends up in the video). Empty text hides it.
        With narration on, the caption is also spoken, and the next pause waits until the voice is done."""
        if text and self.record and narrate.enabled():
            wav, seconds = narrate.speak(text)
            now = time.time()
            self.voice.append((now, wav, seconds))
            self.speech_until = now + seconds + 0.4
        self.page.evaluate(
            """([t, bottom]) => {
              let el = document.getElementById('demo-caption');
              if (!el) {
                el = document.createElement('div');
                el.id = 'demo-caption';
                el.style.cssText = 'position:fixed;left:50%;bottom:' + bottom + 'px;transform:translateX(-50%);z-index:2147483647;' +
                  'max-width:88%;padding:12px 22px;border-radius:999px;background:rgba(7,11,26,.88);color:#fff;' +
                  'font:600 18px/1.3 Roboto,Arial,sans-serif;text-align:center;box-shadow:0 8px 30px rgba(0,0,0,.4);' +
                  'border:1px solid rgba(255,255,255,.18);pointer-events:none;transition:opacity .25s';
                document.body.appendChild(el);
              }
              el.style.bottom = bottom + 'px';
              el.textContent = t; el.style.opacity = t ? '1' : '0';
            }""",
            [text, bottom],
        )

    def field(self, label):
        return self.page.get_by_label(label, exact=True).first

    def type_into(self, label, text):
        self.log.append((time.time(), f"type into {label!r}"))
        f = self.field(label)
        try:
            f.wait_for(timeout=12000)
        except Exception:
            self.shot("/tmp/field_missing.png")
            raise RuntimeError(f"field {label!r} not found; page has {self.semantics()[:12]}")
        try:  # measure before clicking: Flutter swaps the field for a real one on focus, so a later lookup can fail
            box = f.bounding_box(timeout=3000)
        except Exception:
            box = None
        f.click()
        if box:
            self.mark_click(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
        self.pause(350)  # let the field take focus, or the first letters are lost
        for i in range(0, len(text), 6):  # six letters per picture: still readable, and the typing no longer outlasts the voice
            self.page.keyboard.type(text[i : i + 6])
            self.frame() if self.record else self.page.wait_for_timeout(45)

    def press(self, key):
        self.page.keyboard.press(key)

    def _centres(self, name, exact, role="button"):
        """Centre points of the accessibility nodes whose text is `name` (or contains it when exact=False)."""
        return self.page.evaluate(
            """([name, exact, role]) => [...document.querySelectorAll(role === '*' ? '[role]' : `[role=${role}]`)]
                 .filter(e => { const t = [...new Set(e.textContent.split('\\n').map(x => x.trim()).filter(Boolean))].join(' '); return exact ? t === name : t.includes(name); })
                 .map(e => { const r = e.getBoundingClientRect(); return [r.x + r.width / 2, r.y + r.height / 2, r.width, r.height]; })
                 .filter(c => c[2] > 0 && c[3] > 0)""",
            [name, exact, role],
        )

    def tap(self, name, index=0, exact=True, role="button"):
        """Click the index-th button called `name` (waits up to 10 s for it to appear)."""
        self.log.append((time.time(), f"tap {name!r}"))
        for _ in range(40):
            found = self._centres(name, exact, role)
            if -len(found) <= index < len(found) and found:
                x, y = found[index][:2]
                self.mark_click(x, y)
                self.page.mouse.click(x, y)
                self.frame()
                return
            self.page.wait_for_timeout(250)
        raise RuntimeError(f"no {role} called {name!r}; page has: {self.semantics()[:20]}")

    def tap_where(self, name, pick, exact=True, role="button"):
        """Click the node called `name` chosen by `pick(list of [x, y, w, h])`, for names that appear twice."""
        self.log.append((time.time(), f"tap_where {name!r}"))
        for _ in range(40):
            found = self._centres(name, exact, role)
            if found:
                x, y = pick(found)[:2]
                self.mark_click(x, y)
                self.page.mouse.click(x, y)
                self.frame()
                return
            self.page.wait_for_timeout(250)
        raise RuntimeError(f"no {role} called {name!r}")

    def tap_text(self, text, index=0):
        self.tap(text, index, role="*")

    def sign_in(self, email=EMAIL, password=PASSWORD):
        self.log.append((time.time(), "sign_in"))
        self.type_into("Email", email)
        self.type_into("Password", password)
        self.press("Enter")
        self.pause(2500)

    def semantics(self):
        """Debug: what the page exposes to a screen reader."""
        return self.page.evaluate(
            """() => [...document.querySelectorAll('flt-semantics')].map(e => (e.getAttribute('role')||'') + ' | ' +
                 (e.getAttribute('aria-label') || e.innerText || '').replace(/\\n/g,' / ').slice(0,90)).filter(s => s.trim() !== '|')"""
        )

    def close(self):
        self.context.close()
        self.browser.close()
