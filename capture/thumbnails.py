"""Makes YouTube thumbnails (1280x720) from the real screenshots in images/.

Plain flat colour, one short headline, a real screenshot. No gradients or glow.
Run: python3 capture/thumbnails.py
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images"
OUT = ROOT / "videos" / "thumbnails"
W, H = 1280, 720
FD = "/usr/share/fonts/opentype/inter/"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"


def font(name, size):
    return ImageFont.truetype(FD + name, size)


def shot(path, box_w, box_h, crop_top=0, anchor="top"):
    im = Image.open(path).convert("RGB")
    im = im.crop((0, crop_top, im.width, im.height))
    scale = max(box_w / im.width, box_h / im.height)
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    return im.crop((0, 0, box_w, box_h))


def fit(path, w, h):
    im = Image.open(path).convert("RGB")
    k = min((w - 30) / im.width, (h - 30) / im.height)
    im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    bg = Image.new("RGB", (w, h), (255, 255, 255))
    bg.paste(im, ((w - im.width) // 2, (h - im.height) // 2))
    return bg


def architecture_panel(w, h):
    """A big, readable version of the architecture: apps -> platform -> database and bank rails."""
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FD + "Inter-SemiBold.otf", 24)
    small = ImageFont.truetype(FD + "Inter-Medium.otf", 21)

    def box(x, y, bw, bh, text, fill, ink=(20, 22, 40), sub=None):
        d.rounded_rectangle((x, y, x + bw, y + bh), 16, fill=fill)
        ty = y + (bh - 34) // 2 - (12 if sub else 0)
        d.text((x + bw / 2, ty + 17), text, font=f, fill=ink, anchor="mm")
        if sub:
            d.text((x + bw / 2, ty + 52), sub, font=small, fill=ink, anchor="mm")

    def arrow(x1, y1, x2, y2):
        import math
        d.line((x1, y1, x2, y2), fill=(110, 116, 140), width=4)
        ang = math.atan2(y2 - y1, x2 - x1)
        pts = [(x2, y2)] + [(x2 - 16 * math.cos(ang + k), y2 - 16 * math.sin(ang + k)) for k in (0.45, -0.45)]
        d.polygon(pts, fill=(110, 116, 140))

    box(20, 30, 170, 80, "App", (226, 230, 255))
    box(20, 150, 170, 80, "Company API", (226, 230, 255))
    box(20, 270, 170, 80, "Staff console", (226, 230, 255))
    box(240, 125, 140, 130, "Rust", (91, 63, 220), (255, 255, 255), "platform")
    box(w - 176, 60, 156, 80, "PostgreSQL", (214, 244, 228))
    box(w - 176, 240, 156, 80, "Bank rails", (255, 238, 205), sub=None)
    for y in (70, 190, 310):
        arrow(190, y, 238, 190 if y == 190 else (150 if y == 70 else 230))
    arrow(380, 160, w - 180, 100)
    arrow(380, 220, w - 180, 280)
    return im


def paste_card(base, im, xy, radius=22):
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, *im.size), radius, fill=255)
    shadow = Image.new("RGBA", (im.width + 80, im.height + 80), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((40, 52, im.width + 40, im.height + 52), radius, fill=(0, 0, 0, 120))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    base.paste(shadow, (xy[0] - 40, xy[1] - 40), shadow)
    base.paste(im, xy, mask)


def code_panel(lines, w, h):
    im = Image.new("RGB", (w, h), (17, 20, 30))
    d = ImageDraw.Draw(im)
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse((22 + i * 28, 20, 38 + i * 28, 36), fill=c)
    f = ImageFont.truetype(MONO, 25)
    y = 70
    for text, col in lines:
        d.text((28, y), text, font=f, fill=col)
        y += 40
    return im


def card(name, bg, kicker, headline, accent, art, art_pos, tag=None):
    base = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(base)
    paste_card(base, art, art_pos)
    d.text((60, 64), kicker.upper(), font=font("Inter-Bold.otf", 30), fill=accent)
    y = 118
    for line in headline:
        d.text((60, y), line, font=font("Inter-ExtraBold.otf", 86), fill=(255, 255, 255))
        y += 96
    if tag:
        f = font("Inter-SemiBold.otf", 32)
        tw = d.textlength(tag, font=f)
        d.rounded_rectangle((60, H - 110, 60 + tw + 44, H - 52), 12, fill=accent)
        d.text((82, H - 104), tag, font=f, fill=bg)
    base.save(OUT / f"{name}.png", optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    INK = (14, 16, 26)
    card("customer-app-tour", INK, "Banking app demo", ["Send money,", "safely"], (140, 150, 255),
         shot(IMG / "desktop-dark/04-send-money.png", 620, 420), (620, 200), "Test mode, no real money")
    card("customer-phone-tour", (20, 18, 40), "Phone app tour", ["Banking on", "your phone"], (190, 150, 255),
         shot(IMG / "phone-dark/02-home.png", 330, 600, crop_top=0), (820, 60), "Test mode, no real money")
    card("console-tour", (244, 245, 250), "For shops and banks", ["The staff", "console"], (91, 63, 220),
         shot(IMG / "consoles/operator-01-overview.png", 620, 420), (620, 200), "Operator + company portal")
    # text colour on the light card must be dark
    img = Image.open(OUT / "console-tour.png")
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 600, 480), fill=(244, 245, 250))
    y = 118
    d.text((60, 64), "FOR SHOPS AND BANKS", font=font("Inter-Bold.otf", 30), fill=(91, 63, 220))
    for line in ["The staff", "console"]:
        d.text((60, y), line, font=font("Inter-ExtraBold.otf", 86), fill=(20, 22, 40)); y += 96
    f = font("Inter-SemiBold.otf", 32)
    tag = "Operator + company portal"
    tw = d.textlength(tag, font=f)
    d.rounded_rectangle((60, H - 110, 60 + tw + 44, H - 52), 12, fill=(91, 63, 220))
    d.text((82, H - 104), tag, font=f, fill=(255, 255, 255))
    img.save(OUT / "console-tour.png", optimize=True)

    W_, G_, B_, Y_ = (230, 237, 243), (126, 231, 135), (121, 192, 255), (255, 123, 114)
    card("dev-quickstart", (10, 14, 22), "Developers", ["Run it in", "2 minutes"], (80, 220, 190),
         code_panel([("$ git clone infinityrail-labs/", W_), ("    bank-platform", W_), ("$ docker compose up", W_),
                     ("", W_), ("> listening on :8080", G_), ("> migrations applied", G_),
                     ("> mode: test", B_)], 640, 380), (620, 170), "Open source, MIT")
    card("dev-api-walkthrough", (12, 12, 24), "Developers", ["The API,", "call by call"], (255, 190, 90),
         code_panel([("POST /v1/payouts", B_), ("Idempotency-Key: 7f3a", W_), ("", W_), ("{", W_),
                     ('  "amount": 150000,', G_), ('  "currency": "INR"', G_), ("}", W_), ("", W_),
                     ("202 Accepted", Y_)], 640, 440), (620, 150), "Python, JS, Dart SDKs")
    card("dev-architecture", (14, 20, 18), "Developers", ["How it is", "built"], (110, 220, 150),
         architecture_panel(620, 380), (620, 170), "Rust + PostgreSQL")


if __name__ == "__main__":
    main()
