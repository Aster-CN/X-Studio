"""Render the X Studio application icon from its geometric brand mark.

This is an asset-authoring tool, not part of the compiler or the runtime UI.
It uses Pillow only to draw the artwork and to encode the multi-size ICO.

Usage (from the repository root):
    D:\\Dev\\Python\\python.exe -B -X utf8 tools/make_xstudio_icon.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
ICON = ASSETS / "xstudio.ico"
PREVIEW = ASSETS / "xstudio-256.png"

# The GUI header uses Tailwind teal-400 (#2DD4BF) with a white X.  Keep that
# identity, add a controlled dark-to-light diagonal for depth, and make the
# mark legible at 16 px by keeping it bold and geometric.
TEAL_LIGHT = (45, 212, 191)
TEAL_DEEP = (15, 118, 110)
MARK_WHITE = (248, 250, 252)
SHADOW = (6, 55, 65, 90)
SIZES = (16, 24, 32, 48, 64, 128, 256)


def gradient(size: int) -> Image.Image:
    """Return a smooth teal-to-deep-teal diagonal RGBA gradient."""
    small = Image.new("RGB", (256, 256))
    pixels = small.load()
    for y in range(256):
        for x in range(256):
            t = (x + y) / 510
            pixels[x, y] = tuple(
                round(light + (deep - light) * t)
                for light, deep in zip(TEAL_LIGHT, TEAL_DEEP)
            )
    return small.resize((size, size), Image.Resampling.BICUBIC).convert("RGBA")


def capsule(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int],
            width: int, fill: tuple[int, ...]) -> None:
    """Draw a round-capped stroke without depending on a system font."""
    radius = width // 2
    draw.line((start, end), fill=fill, width=width)
    for x, y in (start, end):
        draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill)


def render_master() -> Image.Image:
    """Draw at 2048 px, then return the 1024 px master used for downsampling."""
    side = 2048
    scale = 2

    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    mask = Image.new("L", (side, side), 0)
    ImageDraw.Draw(mask).rounded_rectangle(
        (80, 72, 1968, 1976), radius=410, fill=255
    )
    canvas.paste(gradient(side), (0, 0), mask)

    # Soft offset shadow adds separation against bright desktops.
    shadow = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    tl, tr = (284 * scale, 282 * scale), (754 * scale, 282 * scale)
    bl, br = (284 * scale, 754 * scale), (754 * scale, 754 * scale)
    stroke = 116 * scale
    for start, end in ((tl, br), (tr, bl)):
        capsule(sd, (start[0], start[1] + 16 * scale),
                (end[0], end[1] + 16 * scale), stroke, SHADOW)
    canvas = Image.alpha_composite(canvas, shadow)

    # White crossing strokes, round caps, centered visually in the tile.
    mark = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    md = ImageDraw.Draw(mark)
    for start, end in ((tl, br), (tr, bl)):
        capsule(md, start, end, stroke, MARK_WHITE + (255,))
    canvas = Image.alpha_composite(canvas, mark)
    return canvas.resize((side // 2, side // 2), Image.Resampling.LANCZOS)


def main() -> int:
    ASSETS.mkdir(parents=True, exist_ok=True)
    master = render_master()
    preview = master.resize((256, 256), Image.Resampling.LANCZOS)
    preview.save(PREVIEW, format="PNG", optimize=True)
    # Pillow encodes every requested frame from the high-resolution master;
    # the 256 px frame is PNG-compressed inside the ICO as Windows expects.
    master.resize((256, 256), Image.Resampling.LANCZOS).save(
        ICON, format="ICO", sizes=[(s, s) for s in SIZES]
    )
    print(f"wrote {ICON} ({ICON.stat().st_size} bytes; sizes {SIZES})")
    print(f"wrote {PREVIEW} ({PREVIEW.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
