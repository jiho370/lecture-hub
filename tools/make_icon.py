"""Draw the app icon (microphone on sage) → src/lecturehub/ui/assets/app.ico + app.png.

The glyph follows the mockup's #i-mic line icon; colours are the mockup tokens
(--accent #3c6e47, --accent-soft #e3ece2). Requires Pillow (dev tool only).
Usage: .venv\\Scripts\\python.exe tools\\make_icon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "src" / "lecturehub" / "ui" / "assets"
S = 1024  # draw large, downsample for smooth edges
SAGE, CREAM = (60, 110, 71, 255), (251, 247, 241, 255)


def draw() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    pad = 40
    d.rounded_rectangle([pad, pad, S - pad, S - pad], radius=230, fill=SAGE)
    # mockup i-mic: capsule x9..15 y3..14, arc "M5 11a7 7 0 0 0 14 0", stem 18..21 (24-unit grid)
    u = 30  # px per grid unit; glyph spans ~16 units → centred
    ox, oy = S / 2 - 12 * u, S / 2 - 12.4 * u
    w = int(1.9 * u)
    d.rounded_rectangle([ox + 9 * u, oy + 3 * u, ox + 15 * u, oy + 14 * u], radius=3 * u, outline=CREAM, width=w)
    d.arc([ox + 5 * u, oy + 4 * u, ox + 19 * u, oy + 18 * u], start=0, end=180, fill=CREAM, width=w)
    d.line([ox + 12 * u, oy + 18 * u, ox + 12 * u, oy + 21 * u], fill=CREAM, width=w)
    d.line([ox + 8.5 * u, oy + 21 * u, ox + 15.5 * u, oy + 21 * u], fill=CREAM, width=w)
    for x, y in ((ox + 8.5 * u, oy + 21 * u), (ox + 15.5 * u, oy + 21 * u), (ox + 12 * u, oy + 18 * u)):
        r = w / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=CREAM)  # round caps
    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    big = draw()
    big.resize((256, 256), Image.LANCZOS).save(OUT / "app.png")
    big.resize((256, 256), Image.LANCZOS).save(
        OUT / "app.ico", sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48), (64, 64), (128, 128), (256, 256)])
    print(OUT / "app.ico")


if __name__ == "__main__":
    main()
