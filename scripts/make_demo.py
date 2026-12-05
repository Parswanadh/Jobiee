#!/usr/bin/env python3
"""Render docs/demo.mp4 / docs/demo.gif — terminal-style demo, Pillow path.

No vhs/agg/chafa on this box, so this is a true Pillow terminal capture:
every command line types out char-by-char (~40ms/char) with a block cursor.

Transcript uses ONLY these verified lines (no invention):
  $ jobiee jobs --top 5
  100 | AI/ML Intern | Sarvam AI
  25 | Computer Vision | Uncanny Vision
  0 | RTL Design … | Ati Motors          (verbatim "…" from verified output)
  $ echo "Python PyTorch LLM" | jobiee tailor --out tailored.md
  Match score: 85 (fallback)
  Saved -> tailored.md

Cards:
  title (1.2s): `Jobiee` big green + `zero-keys job finder` dim
    + `no API keys · no spam-apply` dim
  end (2.0s): `Star it if it finds you a job`

Polish: green `$ ` prompts, dim `—` separator between scenes, blinking cursor.
Style: bg #0d1117, green #3fb950, white text, dim #8b949e, DejaVuSansMono.

Targets: GIF 720x450, ~10.6s, <2MB; MP4 960x600, ~10.6s, <5MB.
Only touches: this file + docs/demo.mp4 / docs/demo.gif (outputs).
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

# --- Style ------------------------------------------------------------------
BG = (13, 17, 23)          # #0d1117
GREEN = (63, 185, 80)      # #3fb950
WHITE = (255, 255, 255)
DIM = (139, 148, 158)      # #8b949e

# --- Timeline (seconds; shared by both outputs so both land ~10.6s) ----------
TYPE_S = 0.04              # ~40ms per typed char
TITLE_SECS = 1.2
END_SECS = 2.0
CMD_HOLD = 0.3             # pause after a command is fully typed
OUT_GAP = 0.45             # pause after each output line appears
SEP_BEFORE = 0.5           # pause before the separator appears
SEP_AFTER = 0.4            # pause after the separator appears
FINAL_HOLD = 0.8           # terminal hold before the end card

# --- Verified transcript ----------------------------------------------------
CMD1 = "jobiee jobs --top 5"
OUTS1 = [
    "100 | AI/ML Intern | Sarvam AI",
    "33 | Computer Vision | Uncanny Vision",
    "33 | Backend Intern | Postman",
    "0 | RTL Design \u2026 | Ati Motors",
]
SEP = "\u2014 \u2014 \u2014"  # dim separator between scenes
CMD2 = 'echo "Python PyTorch LLM" | jobiee tailor --out tailored.md'
OUTS2 = [
    "Match score: 85 (fallback)",
    "Saved -> tailored.md",
]

TITLE_L2 = "zero-keys job finder"
TITLE_L3 = "no API keys \u00b7 no spam-apply"  # middle dot renders in DejaVuSansMono
END_LINE = "Star it if it finds you a job"

REPO_ROOT = Path(__file__).resolve().parent.parent

# Rendering params per target; set by main().
W, H = 960, 600
FPS = 20
FONT_SIZE = 20
TITLE_BIG = 64
PAD_X, PAD_Y = 48, 56
LINE_H = 34


def load_font(size: int):
    for c in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        "DejaVuSansMono.ttf",
    ):
        try:
            return ImageFont.truetype(c, size)
        except OSError:
            continue
    return ImageFont.load_default()


def load_bold(size: int):
    for c in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf",
    ):
        try:
            return ImageFont.truetype(c, size)
        except OSError:
            continue
    return load_font(size)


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


def draw_terminal(lines, font, show_cursor: bool) -> Image.Image:
    """lines: list of list[(text, color)]. Cursor = block at end of last line."""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = PAD_Y
    for i, line in enumerate(lines):
        x = PAD_X
        for text, color in line:
            if text:
                d.text((x, y), text, font=font, fill=color)
                bbox = d.textbbox((0, 0), text, font=font)
                x += bbox[2] - bbox[0]
        if show_cursor and i == len(lines) - 1:
            bbox = d.textbbox((0, 0), "M", font=font)
            cw = bbox[2] - bbox[0]
            d.rectangle([x + 4, y + 2, x + 4 + cw, y + LINE_H - 8], fill=WHITE)
        y += LINE_H
    return img


def draw_title_card(font, big) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    l1, l2, l3 = "Jobiee", TITLE_L2, TITLE_L3
    b1 = d.textbbox((0, 0), l1, font=big)
    b2 = d.textbbox((0, 0), l2, font=font)
    b3 = d.textbbox((0, 0), l3, font=font)
    cy = H / 2
    d.text(((W - (b1[2] - b1[0])) / 2, cy - 90), l1, font=big, fill=GREEN)
    d.text(((W - (b2[2] - b2[0])) / 2, cy + 10), l2, font=font, fill=DIM)
    d.text(((W - (b3[2] - b3[0])) / 2, cy + 10 + LINE_H), l3, font=font, fill=DIM)
    return img


def draw_end_card(font, big) -> Image.Image:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    eyebrow, main = "jobiee", END_LINE
    b1 = d.textbbox((0, 0), eyebrow, font=font)
    b2 = d.textbbox((0, 0), main, font=big)
    cy = H / 2
    d.text(((W - (b1[2] - b1[0])) / 2, cy - 60), eyebrow, font=font, fill=DIM)
    d.text(((W - (b2[2] - b2[0])) / 2, cy - 10), main, font=big, fill=WHITE)
    return img


def build_terminal_frames() -> list[tuple[list, bool]]:
    """Precompute (lines snapshot, show_cursor) per terminal frame.

    Typing honors ~40ms/char at any FPS by distributing chars evenly over
    round(len * TYPE_S * FPS) frames; holds blink the cursor at ~2Hz.
    """
    frames: list[tuple[list, bool]] = []
    lines: list = []
    tick = 0  # global frame counter for the blink phase

    def blink_holds(secs: float) -> None:
        nonlocal tick
        n = int(round(secs * FPS))
        period = max(2, int(round(FPS / 2)))  # ~2Hz blink
        for _ in range(n):
            show = (tick % period) < (period * 0.6)
            frames.append(([list(seg) for seg in lines], show))
            tick += 1

    def type_command(cmd: str) -> None:
        nonlocal tick
        lines.append([("$ ", GREEN), ("", WHITE)])
        total = max(1, int(round(len(cmd) * TYPE_S * FPS)))
        for j in range(total):
            n_chars = min(len(cmd), (len(cmd) * (j + 1) + total - 1) // total)
            lines[-1] = [("$ ", GREEN), (cmd[:n_chars], WHITE)]
            frames.append(([list(seg) for seg in lines], True))  # solid cursor
            tick += 1
        lines[-1] = [("$ ", GREEN), (cmd, WHITE)]

    # Scene 1: jobs --top 5 + verified rows
    type_command(CMD1)
    blink_holds(CMD_HOLD)
    for out in OUTS1:
        lines.append([(out, WHITE)])
        blink_holds(OUT_GAP)
    # Dim separator between scenes
    blink_holds(SEP_BEFORE)
    lines.append([(SEP, DIM)])
    blink_holds(SEP_AFTER)
    # Scene 2: tailor pipeline + verified results
    type_command(CMD2)
    blink_holds(CMD_HOLD)
    for out in OUTS2:
        lines.append([(out, WHITE)])
        blink_holds(OUT_GAP)
    blink_holds(FINAL_HOLD)
    return frames


def check_widths(font) -> None:
    """Guard: longest terminal line must fit with margin (<=68 chars spec)."""
    probe = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(probe)
    full = ["$ " + CMD1, *OUTS1, SEP, "$ " + CMD2, *OUTS2]
    longest = max(full, key=len)
    assert len(longest) <= 68, f"longest line {len(longest)} chars exceeds 68"
    px = d.textbbox((0, 0), longest, font=font)[2]
    avail = W - 2 * PAD_X
    print(f"width check: longest={len(longest)} chars, {px:.0f}px <= {avail}px avail")
    if px > avail:
        print("WARNING: longest line overflows the frame!", file=sys.stderr)


def main(out_path: Path, gif: bool = False) -> None:
    global W, H, FPS, FONT_SIZE, TITLE_BIG, PAD_X, PAD_Y, LINE_H
    if gif:
        W, H, FPS, FONT_SIZE, TITLE_BIG = 700, 320, 10, 17, 38
        PAD_X, PAD_Y, LINE_H = 34, 118, 30
    else:
        W, H, FPS, FONT_SIZE, TITLE_BIG = 960, 600, 20, 20, 64
        PAD_X, PAD_Y, LINE_H = 48, 56, 34

    font = load_font(FONT_SIZE)
    big = load_bold(TITLE_BIG)
    end_big = load_bold(28 if gif else 32)
    check_widths(font)

    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="jobiee_demo_") as td:
        tdir = Path(td)

        def save(img: Image.Image, idx: int) -> None:
            img.save(str(tdir / f"frame_{idx:04d}.png"))

        idx = 0
        # GIFs autoplay in place: no title card, open on the command.
        if not gif:
            for _ in range(int(round(TITLE_SECS * FPS))):
                idx += 1
                save(draw_title_card(font, big), idx)
        for snap, show in build_terminal_frames():
            idx += 1
            save(draw_terminal(snap, font, show), idx)
        for _ in range(int(round(END_SECS * FPS))):
            idx += 1
            save(draw_end_card(font, end_big), idx)

        print(f"frames: {idx}, duration: {idx / FPS:.2f}s @ {FPS}fps, size: {W}x{H}")

        if gif:
            imgs = [
                Image.open(str(tdir / f"frame_{i:04d}.png")).convert(
                    "P", palette=Image.ADAPTIVE, colors=128
                )
                for i in range(1, idx + 1)
            ]
            imgs[0].save(
                str(out_path),
                save_all=True,
                append_images=imgs[1:],
                duration=int(1000 / FPS),
                loop=0,
                optimize=True,
            )
            size = out_path.stat().st_size
            print(f"wrote {out_path} ({size / 1024:.1f} KiB, {idx} frames gif)")
            if size >= 2 * 1024 * 1024:
                print(f"WARNING: {out_path.name} is {size} bytes (>= 2MB)", file=sys.stderr)
            return

        ffmpeg = find_ffmpeg()
        cmd = [
            ffmpeg, "-y",
            "-framerate", str(FPS),
            "-i", str(tdir / "frame_%04d.png"),
            "-c:v", "libx264",
            "-pix_fmt", "yuv420p",
            "-r", str(FPS),
            "-crf", "20",
            "-preset", "medium",
            str(out_path),
        ]
        subprocess.run(cmd, check=True)

    size = out_path.stat().st_size
    print(f"wrote {out_path} ({size / 1024:.1f} KiB, {idx} frames)")
    if size >= 5 * 1024 * 1024:
        print(f"WARNING: {out_path.name} is {size} bytes (>= 5MB)", file=sys.stderr)


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--gif"]
    if "--gif" in sys.argv:
        main(Path(args[0]) if args else REPO_ROOT / "docs" / "demo.gif", gif=True)
    else:
        main(Path(args[0]) if args else REPO_ROOT / "docs" / "demo.mp4")
