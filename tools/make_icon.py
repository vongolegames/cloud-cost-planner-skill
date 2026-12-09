#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow>=10"]
# ///
"""Draw the plugin icon (plugins/cloud-cost-planner/.claude-plugin/icon.png, 1024px square PNG) in code.

    uv run --script tools/make_icon.py

A cloud holding three bars of different heights (the cost of the three options). Drawn at 4× and scaled
down for smooth edges. Colors come from the workbook header (1F3A5F) and the dashboard palette.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 1024
SCALE = 4
S = SIZE * SCALE

BG = (31, 58, 95)          # #1F3A5F
CLOUD = (247, 248, 250)
BARS = [(46, 107, 217), (42, 157, 143), (224, 123, 57)]   # blue, teal, orange
SHADOW = (24, 45, 74)
OX, OY = -0.02, 0.055      # shift that centers the whole drawing


def px(v: float) -> int:
    return round(v * S)


def X(v: float) -> int:
    return px(v + OX)


def Y(v: float) -> int:
    return px(v + OY)


def cloud(d: ImageDraw.ImageDraw, dx: float, dy: float, fill) -> None:
    """Cloud in 0–1 coordinates: three circles + a rounded base."""
    def circle(cx, cy, r):
        d.ellipse([X(cx - r + dx), Y(cy - r + dy), X(cx + r + dx), Y(cy + r + dy)], fill=fill)
    circle(0.36, 0.50, 0.17)
    circle(0.56, 0.42, 0.21)
    circle(0.72, 0.54, 0.13)
    # Sides must drop straight from the outermost (vertical tangent) points of the side circles, or they kink:
    # left circle (0.36, 0.50, r 0.17) → x 0.19 from y 0.50; right circle (0.72, 0.54, r 0.13) → x 0.85 from y 0.54
    d.rounded_rectangle([X(0.19 + dx), Y(0.54 + dy), X(0.85 + dx), Y(0.67 + dy)], radius=px(0.085), fill=fill,
                        corners=(False, False, True, True))
    d.rectangle([X(0.19 + dx), Y(0.50 + dy), X(0.60 + dx), Y(0.60 + dy)], fill=fill)
    d.rectangle([X(0.30 + dx), Y(0.45 + dy), X(0.75 + dx), Y(0.60 + dy)], fill=fill)


def main() -> None:
    img = Image.new("RGB", (S, S), BG)
    d = ImageDraw.Draw(img)

    cloud(d, 0.0, 0.025, SHADOW)   # shadow just below
    cloud(d, 0.0, 0.0, CLOUD)

    # three bars rising from the base line (low → high)
    base = 0.62
    width = 0.085
    gap = 0.035
    heights = [0.11, 0.18, 0.26]
    left = 0.52 - (3 * width + 2 * gap) / 2
    for i, (h, color) in enumerate(zip(heights, BARS)):
        x0 = left + i * (width + gap)
        d.rounded_rectangle([X(x0), Y(base - h), X(x0 + width), Y(base)], radius=px(0.018), fill=color)

    # base line
    d.rounded_rectangle([X(left - 0.03), Y(base + 0.012), X(left + 3 * width + 2 * gap + 0.03), Y(base + 0.03)],
                        radius=px(0.009), fill=BG)

    out = Path(__file__).resolve().parents[1] / "plugins" / "cloud-cost-planner" / ".claude-plugin" / "icon.png"
    img.resize((SIZE, SIZE), Image.LANCZOS).save(out, optimize=True)
    print(f"saved: {out}")


if __name__ == "__main__":
    main()
