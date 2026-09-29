"""Draw the app icon (sound → text: waveform bars turning into note lines) → src/lecturehub/ui/assets/app.ico + app.png.

Chosen by the user on 2026-09-29 (candidate "A · 소리→글"): cream waveform on deep green, amber lines.
Drawn on a 256-unit grid at 4x and downsampled per size. Requires Pillow (dev tool only).
Usage: .venv\\Scripts\\python.exe tools\\make_icon.py
"""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[1] / "src" / "lecturehub" / "ui" / "assets"
K = 4  # px per grid unit (256-unit grid → 1024 px)
S = 256 * K
GREEN, CREAM, AMBER = (31, 77, 58, 255), (245, 240, 232, 255), (232, 176, 74, 255)
BARS = ((44, 112, 32), (68, 86, 84), (92, 62, 132), (116, 96, 64))  # x, y, height; width 14
LINES = ((148, 84, 64), (148, 121, 52), (148, 158, 60))  # x, y, width; height 14
SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)


def draw() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([8 * K, 8 * K, 248 * K, 248 * K], radius=56 * K, fill=GREEN)
    for x, y, h in BARS:
        d.rounded_rectangle([x * K, y * K, (x + 14) * K, (y + h) * K], radius=7 * K, fill=CREAM)
    for x, y, w in LINES:
        d.rounded_rectangle([x * K, y * K, (x + w) * K, (y + 14) * K], radius=7 * K, fill=AMBER)
    return img


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    big = draw()
    big.resize((256, 256), Image.LANCZOS).save(OUT / "app.png")
    frames = [big.resize((n, n), Image.LANCZOS) for n in SIZES]  # each size straight from the large drawing
    frames[-1].save(OUT / "app.ico", sizes=[(n, n) for n in SIZES], append_images=frames[:-1])
    print(OUT / "app.ico")


if __name__ == "__main__":
    main()
