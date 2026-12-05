#!/usr/bin/env python3
"""Generate Jobiee favicon set from code only (no downloads).

Design:
  - Rounded-square emerald (#0B6B4F) outer tile
  - Paper (#EEF1F5) inner tile (rounded square, centered)
  - Bold serif "J" in white (#FFFFFF) with a clay stroke so it stays
    visible on both clay and paper areas (contains all three brand
    colors in significant amounts).

Outputs:
  site/icons/favicon-16x16.png
  site/icons/favicon-32x32.png
  site/icons/apple-touch-icon.png (180x180)
  site/icons/icon-192.png (192x192)
  site/icons/icon-512.png (512x512, maskable: 10% padding all round)
  site/apple-touch-icon.png (copy for iOS default lookup)
  site/icons/favicon.svg
  site/site.webmanifest
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[1]
ICON_DIR = REPO / "site" / "icons"
SITE_DIR = REPO / "site"

CLAY = (0x0B, 0x6B, 0x4F)      # #0B6B4F (blueprint emerald)
PAPER = (0xEE, 0xF1, 0xF5)      # #EEF1F5 (paper)
CARD = (0xFC, 0xFD, 0xFE)       # #FCFDFE (card / paper-white highlight)
WHITE = (255, 255, 255)

MASTER = 1024

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSerifBold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSerif-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf",
]


def find_serif_bold() -> str | None:
    for p in FONT_CANDIDATES:
        if os.path.exists(p):
            return p
    return None


def rounded_tile(draw: ImageDraw.ImageDraw, box, radius: int, fill) -> None:
    draw.rounded_rectangle(box, radius=radius, fill=fill)


def render_master(size: int = MASTER) -> Image.Image:
    """Render the full-bleed icon at `size` x `size`."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # 1. Outer clay rounded square (full bleed).
    outer_radius = int(size * 0.225)
    rounded_tile(d, [0, 0, size - 1, size - 1], outer_radius, CLAY + (255,))

    # 2. Paper-white inner tile, centered (~52% of canvas).
    m = int(size * 0.24)  # margin -> inner is 52%
    inner_radius = int(size * 0.12)
    # Use PAPER fill; CARD would also be acceptable. PAPER matches theme_color.
    rounded_tile(d, [m, m, size - 1 - m, size - 1 - m], inner_radius, PAPER + (255,))

    # 3. Bold serif "J": white fill + clay stroke so it reads on both
    #    the clay ring and the paper centre. Large, optically centered.
    font_path = find_serif_bold()
    # J occupies ~62% of canvas height.
    font_size = int(size * 0.62)
    try:
        if font_path:
            font = ImageFont.truetype(font_path, font_size)
        else:
            font = ImageFont.load_default()
    except Exception:
        font = ImageFont.load_default()

    cx, cy = size / 2, size * 0.52  # slight upward optical shift
    stroke_w = max(2, int(size * 0.012))
    d.text(
        (cx, cy),
        "J",
        font=font,
        fill=WHITE + (255,),
        stroke_width=stroke_w,
        stroke_fill=CLAY + (255,),
        anchor="mm",
    )
    return img


def save_png(img: Image.Image, path: Path, size: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if img.size != (size, size):
        img = img.resize((size, size), Image.LANCZOS)
    # Favicons must be opaque; flatten alpha onto clay so corners stay clay.
    bg = Image.new("RGBA", (size, size), CLAY + (255,))
    bg.alpha_composite(img)
    bg.convert("RGB").save(path, "PNG")


def render_maskable(master_512: Image.Image) -> Image.Image:
    """Maskable variant: full-bleed clay + icon content at 80% (10% pad)."""
    size = 512
    bg = Image.new("RGBA", (size, size), CLAY + (255,))
    content_size = int(size * 0.8)  # 10% padding each side
    content = master_512.resize((content_size, content_size), Image.LANCZOS)
    xy = ((size - content_size) // 2, (size - content_size) // 2)
    bg.alpha_composite(content, xy)
    return bg


def write_svg(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512">
  <!-- Jobiee J mark: clay tile, paper inner tile, white serif J -->
  <rect x="0" y="0" width="512" height="512" rx="115" fill="#0B6B4F"/>
  <rect x="123" y="123" width="266" height="266" rx="61" fill="#EEF1F5"/>
  <text x="256" y="352" text-anchor="middle" font-family="Georgia, 'Times New Roman', serif" font-weight="700" font-size="300" fill="#FFFFFF" stroke="#0B6B4F" stroke-width="10" letter-spacing="-4">J</text>
</svg>
"""
    path.write_text(svg, encoding="utf-8")


def write_manifest(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    manifest = {
        "name": "Jobiee",
        "short_name": "Jobiee",
        "description": "The job finder that works with zero API keys.",
        "display": "standalone",
        "start_url": ".",
        "scope": ".",
        "theme_color": "#EEF1F5",
        "background_color": "#0B6B4F",
        "icons": [
            {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {
                "src": "icons/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": "icons/apple-touch-icon.png",
                "sizes": "180x180",
                "type": "image/png",
            },
            {
                "src": "icons/favicon-32x32.png",
                "sizes": "32x32",
                "type": "image/png",
            },
            {
                "src": "icons/favicon-16x16.png",
                "sizes": "16x16",
                "type": "image/png",
            },
        ],
    }
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    master = render_master(MASTER)

    save_png(master, ICON_DIR / "favicon-16x16.png", 16)
    save_png(master, ICON_DIR / "favicon-32x32.png", 32)
    save_png(master, ICON_DIR / "apple-touch-icon.png", 180)
    save_png(master, ICON_DIR / "icon-192.png", 192)

    master512 = master.resize((512, 512), Image.LANCZOS)
    maskable = render_maskable(master512)
    save_png(maskable, ICON_DIR / "icon-512.png", 512)

    # iOS default lookup location (harmless copy, not a substitute).
    save_png(master, SITE_DIR / "apple-touch-icon.png", 180)

    write_svg(ICON_DIR / "favicon.svg")
    write_manifest(SITE_DIR / "site.webmanifest")

    print("Wrote:")
    for p in [
        ICON_DIR / "favicon-16x16.png",
        ICON_DIR / "favicon-32x32.png",
        ICON_DIR / "apple-touch-icon.png",
        ICON_DIR / "icon-192.png",
        ICON_DIR / "icon-512.png",
        SITE_DIR / "apple-touch-icon.png",
        ICON_DIR / "favicon.svg",
        SITE_DIR / "site.webmanifest",
    ]:
        print(f"  {p.relative_to(REPO)}  ({p.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
