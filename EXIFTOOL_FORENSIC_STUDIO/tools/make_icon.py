"""Generate assets/icons/app.ico and app.png (dev tool; needs `pip install pillow`)."""
from pathlib import Path

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parent.parent / "assets" / "icons"
S = 1024
BG, BORDER, NEON, NEON2 = "#080D0A", "#24452B", "#39FF14", "#00FF88"


def build() -> Image.Image:
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((24, 24, S - 24, S - 24), radius=210, fill=BG, outline=BORDER, width=14)
    cx, cy, r = 450, 450, 290
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=NEON, width=58)
    d.ellipse((cx - 150, cy - 150, cx + 150, cy + 150), outline=NEON2, width=22)
    d.ellipse((cx - 62, cy - 62, cx + 62, cy + 62), fill=NEON2)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):          # crosshair ticks
        d.line((cx + dx * 175, cy + dy * 175, cx + dx * 255, cy + dy * 255), fill=NEON, width=22)
    hx0, hy0, hx1, hy1 = 660, 660, 860, 860                     # magnifier handle
    d.line((hx0, hy0, hx1, hy1), fill=NEON, width=84)
    for x, y in ((hx0, hy0), (hx1, hy1)):
        d.ellipse((x - 42, y - 42, x + 42, y + 42), fill=NEON)
    return img


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    big = build()
    big.resize((512, 512), Image.LANCZOS).save(OUT / "app.png")
    big.save(OUT / "app.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("written:", OUT / "app.ico")
