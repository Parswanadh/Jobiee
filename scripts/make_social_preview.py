"""Generate docs/social-preview.png (1280x640) for GitHub Settings > Social preview."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 640
BG = (244, 242, 235)
INK = (28, 27, 25)
MUTED = (111, 106, 98)
ACCENT = (215, 123, 87)
CARD = (253, 252, 249)
BORDER = (229, 224, 213)

FD = "/usr/share/fonts/truetype/dejavu/"


def font(name: str, size: int):
    return ImageFont.truetype(FD + name, size)


img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)

# Card
d.rounded_rectangle([70, 60, W - 70, H - 60], radius=28, fill=CARD, outline=BORDER, width=2)

# Wordmark (serif-ish -> DejaVuSerif Bold) + tagline
f_big = font("DejaVuSerif-Bold.ttf", 120)
f_sub = font("DejaVuSans.ttf", 34)
f_mono = font("DejaVuSansMono.ttf", 30)
f_pill = font("De-codingSans-Bold.ttf".replace("coding", "code"), 26) if False else font("DejaVuSans-Bold.ttf", 26)

t = "Jobiee"
bb = d.textbbox((0, 0), t, font=f_big)
d.text(((W - (bb[2] - bb[0])) / 2, 130), t, font=f_big, fill=INK)
s = "zero-keys job finder — tell it about yourself, get ranked jobs"
bb = d.textbbox((0, 0), s, font=f_sub)
d.text(((W - (bb[2] - bb[0])) / 2, 300), s, font=f_sub, fill=MUTED)

# Pills
pills = ["Python 3.11+", "offline-first", "no keys", "MIT"]
f_tmp = font("DejaVuSans-Bold.ttf", 26)
widths = [d.textbbox((0, 0), p, font=f_tmp)[2] + 56 for p in pills]
x = (W - (sum(widths) + 20 * (len(pills) - 1))) / 2
y = 375
for p, w in zip(pills, widths):
    d.rounded_rectangle([x, y, x + w, y + 52], radius=26, outline=ACCENT, width=3)
    bb = d.textbbox((0, 0), p, font=f_tmp)
    d.text((x + (w - (bb[2] - bb[0])) / 2, y + 8), p, font=f_tmp, fill=ACCENT)
    x += w + 20

# Terminal line
term = "$ jobiee jobs --top 20   # ranked jobs, zero keys needed"
bb = d.textbbox((0, 0), term, font=f_mono)
d.text(((W - (bb[2] - bb[0])) / 2, 470), term, font=f_mono, fill=(60, 58, 54))

out = Path(__file__).parent.parent / "docs" / "social-preview.png"
out.parent.mkdir(exist_ok=True)
img.save(out)
print(f"wrote {out} ({out.stat().st_size // 1024} KiB)")
assert out.stat().st_size < 1024 * 1024
