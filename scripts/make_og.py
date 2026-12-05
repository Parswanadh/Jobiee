"""Generate site/og.png (1200x630) in the Jobiee blueprint palette."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630
PAPER = (238, 241, 245)
INK = (11, 18, 32)
MUTED = (86, 98, 116)
ACCENT = (11, 107, 79)
LINE = (211, 219, 230)
SURFACE = (252, 253, 254)

FD = "/usr/share/fonts/truetype/dejavu/"


def f(name: str, size: int):
    return ImageFont.truetype(FD + name, size)


img = Image.new("RGB", (W, H), PAPER)
d = ImageDraw.Draw(img)

# Accent bar on the left edge
d.rectangle([0, 0, 10, H], fill=ACCENT)

# Wordmark
f_brand = f("DejaVuSans-Bold.ttf", 26)
d.text((72, 58), "Jobiee", font=f_brand, fill=INK)

# Headline
f_h1 = f("DejaVuSans-Bold.ttf", 62)
lines = ["Ranked Bangalore jobs.", "Tailored resumes."]
y = 150
for ln in lines:
    d.text((72, y), ln, font=f_h1, fill=INK)
    y += 78

# Sub
f_sub = f("DejaVuSans.ttf", 28)
d.text((72, y + 22), "A Python CLI that runs the whole loop offline.", font=f_sub, fill=MUTED)

# Terminal card (right side)
card_x0, card_y0, card_x1, card_y1 = 72, 384, W - 72, H - 44
d.rounded_rectangle([card_x0, card_y0, card_x1, card_y1], radius=14, fill=INK)

f_mono = f("DejaVuSansMono.ttf", 23)
rows = [
    ("$ ", ACCENT, "jobiee jobs --top 5"),
    ("", (232, 238, 246), "100  AI/ML Intern         Sarvam AI"),
    ("", (232, 238, 246), " 33  Computer Vision      Uncanny Vision"),
    ("", (232, 238, 246), "  0  RTL Design Intern    Ati Motors"),
]
yy = card_y0 + 22
for prompt, pcol, text in rows:
    x = card_x0 + 26
    if prompt:
        d.text((x, yy), prompt, font=f_mono, fill=pcol)
        x += d.textbbox((0, 0), prompt, font=f_mono)[2] + 2
    d.text((x, yy), text, font=f_mono, fill=pcol if prompt else (223, 231, 241))
    yy += 36

out = Path(__file__).resolve().parent.parent / "site" / "og.png"
img.save(out)
print(f"wrote {out} ({out.stat().st_size // 1024} KiB, {img.size[0]}x{img.size[1]})")
