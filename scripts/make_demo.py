#!/usr/bin/env python3
"""Render docs/demo.mp4 — terminal-style demo using only verified outputs.

Scenes (no invented numbers):
Title card (1.5s): Jobiee big green + zero-keys job finder dim.
  1. `$ jobiee onboard` -> Full name / Target roles / Saved profile.
  2. `$ jobiee jobs --top 5` -> compact table rows (100/25/0).
  3. `$ echo ... | jobiee tailor --out tailored.md` -> Match score 85 + Saved.
  End card (3s): share copy.

Style: bg #0d1117, green prompt #3fb950, white text, monospace.
Frames: Pillow -> PNG sequence -> ffmpeg (H.264 yuv420p, 960x600, 10fps, ~21.5s).
Only touches: scripts/make_demo.py (this file) and docs/demo.mp4 / docs/demo.gif (outputs).
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("ERROR: Pillow is required: pip install pillow", file=sys.stderr)
    sys.exit(1)

# --- Config -----------------------------------------------------------------
W, H = 960, 600
FPS = 10
BG = (13, 17, 23)          # #0d1117
GREEN = (63, 185, 80)      # #3fb950
WHITE = (255, 255, 255)
DIM = (139, 148, 158)
FONT_SIZE = 20
PAD_X, PAD_Y = 48, 56
LINE_H = 34
REVEAL_S = 0.8             # seconds per revealed line

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_OUT = REPO_ROOT / "docs" / "demo.mp4"

# Each scene: (duration_seconds, lines). A line = list of (text, color) segments.
SCENES: list[tuple[float, list[list[tuple[str, tuple[int, int, int]]]]]] = [
    (5.0, [  # Scene 1
        [("$ ", GREEN), ("jobiee onboard", WHITE)],
        [("Full name [E2E User]:", WHITE)],
        [("Target roles: AI/ML Intern", WHITE)],
        [("Saved profile.", WHITE)],
    ]),
    (6.0, [  # Scene 2
        [("$ ", GREEN), ("jobiee jobs --top 5", WHITE)],
        [("100 | AI/ML Intern | Sarvam AI", WHITE)],
        [("25 | Computer Vision | Uncanny Vision", WHITE)],
        [("0 | RTL Design \u2026 | Ati Motors", WHITE)],
    ]),
    (6.0, [  # Scene 3
        [("$ ", GREEN), ('echo "Python PyTorch LLM" | jobiee tailor --out tailored.md', WHITE)],
        [("Match score: 85 (fallback)", WHITE)],
        [("Saved -> tailored.md", WHITE)],
    ]),
]
END_CARD_SECS = 3.0
TITLE_CARD_SECS = 1.5

# NOTE: Scene 2 row 3 uses the verbatim "…" from the verified output.
# DejaVuSansMono (present per spec) renders it; PIL fallback may show a box.


def load_font() -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        "DejaVuSansMono.ttf",
    ]
    for c in candidates:
        try:
            return ImageFont.truetype(c, FONT_SIZE)
        except OSError:
            continue
    return ImageFont.load_default()


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        print(f"ffmpeg source: PATH ({exe})")
        return exe
    try:
        import imageio_ffmpeg  # type: ignore

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        print(f"ffmpeg source: imageio-ffmpeg ({exe})")
        return exe
    except ImportError:
        pass
    try:
        print("ffmpeg not on PATH, trying `pip install imageio-ffmpeg` ...")
        subprocess.run(
            [sys.executable, "-m", "pip", "install", "imageio-ffmpeg"],
            check=True,
        )
        import imageio_ffmpeg  # type: ignore

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        print(f"ffmpeg source: imageio-ffmpeg (installed now: {exe})")
        return exe
    except Exception as e:
        print(
            "ERROR: ffmpeg not found on PATH and imageio-ffmpeg fallback failed.\n"
            f"  detail: {e}\n"
            "  fix: install ffmpeg (apt: sudo apt install ffmpeg) "
            "or: pip install imageio-ffmpeg",
            file=sys.stderr,
        )
        sys.exit(1)


def draw_scene_frame(lines, n_visible: int, font, show_cursor: bool) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = PAD_Y
    for i, line in enumerate(lines[:n_visible]):
        x = PAD_X
        for text, color in line:
            d.text((x, y), text, font=font, fill=color)
            # advance width using textbbox (works for both font types)
            bbox = d.textbbox((0, 0), text, font=font)
            x += bbox[2] - bbox[0]
        if show_cursor and i == n_visible - 1:
            bbox = d.textbbox((0, 0), "M", font=font)
            cw = bbox[2] - bbox[0]
            d.rectangle([x + 4, y + 2, x + 4 + cw, y + LINE_H - 8], fill=WHITE)
        y += LINE_H
    return img


def draw_title_card(font) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    title_size = 64 if W >= 960 else 48
    try:
        big = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", title_size)
    except OSError:
        big = font
    l1 = "Jobiee"
    l2 = "zero-keys job finder"
    b1 = d.textbbox((0, 0), l1, font=big)
    b2 = d.textbbox((0, 0), l2, font=font)
    d.text(((W - (b1[2] - b1[0])) / 2, H / 2 - 60), l1, font=big, fill=GREEN)
    d.text(((W - (b2[2] - b2[0])) / 2, H / 2 + 30), l2, font=font, fill=DIM)
    return img


def draw_end_card(font) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    try:
        big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 32)
    except OSError:
        big = font
    l1 = "Jobiee \u2014 zero-keys job finder"
    l2 = "Star it if it finds you a job"
    # Verbatim spec strings (em-dash in l1); DejaVuSansMono renders them.
    b1 = d.textbbox((0, 0), l1, font=big)
    b2 = d.textbbox((0, 0), l2, font=font)
    d.text(((W - (b1[2] - b1[0])) / 2, H / 2 - 50), l1, font=big, fill=GREEN)
    d.text(((W - (b2[2] - b2[0])) / 2, H / 2 + 10), l2, font=font, fill=DIM)
    return img


def frames_for_scene(duration: float, lines) -> list[int]:
    """Per-frame visible-line counts: reveal one line every REVEAL_S, then hold."""
    total = int(round(duration * FPS))
    n_lines = len(lines)
    reveal_step = max(1, int(round(REVEAL_S * FPS)))
    out = []
    for f in range(total):
        n_vis = min(n_lines, f // reveal_step + 1)
        out.append(max(1, n_vis))
    return out


def main(out_path: Path = DEFAULT_OUT, gif: bool = False) -> None:
    global W, H, FPS, FONT_SIZE, PAD_X, PAD_Y, LINE_H, REVEAL_S
    scenes = SCENES
    end_card_secs = END_CARD_SECS
    title_card_secs = TITLE_CARD_SECS
    if gif:
        W, H, FPS, FONT_SIZE = 720, 450, 5, 15
        PAD_X, PAD_Y, LINE_H, REVEAL_S = 36, 42, 26, 0.4
        scenes = [(d * 0.5, lines) for d, lines in SCENES]
        title_card_secs = 1.0
        end_card_secs = 2.0
    font = load_font()
    ffmpeg = find_ffmpeg()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    frame_count = 0

    with tempfile.TemporaryDirectory(prefix="jobiee_demo_") as td:
        pattern = str(Path(td) / "frame_%04d.png")

        def save(img: Image.Image) -> None:
            nonlocal frame_count
            frame_count += 1
            img.save(str(Path(td) / f"frame_{frame_count:04d}.png"))

        for _ in range(int(round(title_card_secs * FPS))):
            save(draw_title_card(font))
        for duration, lines in scenes:
            for n_vis in frames_for_scene(duration, lines):
                # blink cursor ~2Hz on the active line
                show_cursor = (frame_count % 10) < 5
                save(draw_scene_frame(lines, n_vis, font, show_cursor))
        for _ in range(int(round(end_card_secs * FPS))):
            save(draw_end_card(font))

        duration_s = frame_count / FPS
        print(f"frames: {frame_count}, duration: {duration_s:.1f}s @ {FPS}fps, size: {W}x{H}")

        if gif:
            from PIL import Image as _I  # noqa: F401 ( Pillow already imported as Image )

            imgs = [ _I.open(str(Path(td) / f"frame_{i:04d}.png")).convert(
                "P", palette=_I.ADAPTIVE, colors=64) for i in range(1, frame_count + 1) ]
            imgs[0].save(
                str(out_path), save_all=True, append_images=imgs[1:],
                duration=int(1000 / FPS), loop=0, optimize=True,
            )
            size = out_path.stat().st_size
            print(f"wrote {out_path} ({size / 1024:.1f} KiB, {frame_count} frames gif)")
            if size >= 5 * 1024 * 1024:
                print(f"WARNING: {out_path.name} is {size} bytes (>= 5MB)", file=sys.stderr)
            return

        cmd = [
            ffmpeg, "-y",
            "-framerate", str(FPS),
            "-i", pattern,
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-r", str(FPS),
            "-crf", "20",
            "-preset", "medium",
            str(out_path),
        ]
        subprocess.run(cmd, check=True)

    size = out_path.stat().st_size
    print(f"wrote {out_path} ({size / 1024:.1f} KiB, {frame_count} frames)")
    if size >= 5 * 1024 * 1024:
        print(f"WARNING: {out_path.name} is {size} bytes (>= 5MB)", file=sys.stderr)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--gif"]
    if "--gif" in sys.argv:
        main(Path(args[0]) if args else REPO_ROOT / "docs" / "demo.gif", gif=True)
    else:
        main(Path(args[0]) if args else DEFAULT_OUT)
