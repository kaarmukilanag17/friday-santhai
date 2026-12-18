"""Draw the app icons (green square with a tomato) if they are missing."""
from pathlib import Path
from PIL import Image, ImageDraw
root = Path(__file__).resolve().parent.parent
for s in (192, 512):
    p = root / f"icon-{s}.png"
    if p.exists():
        continue
    im = Image.new("RGB", (s, s), "#1d5c3a"); d = ImageDraw.Draw(im); k = s / 192
    d.ellipse([46*k, 58*k, 146*k, 158*k], fill="#e0442b")
    d.ellipse([66*k, 74*k, 90*k, 92*k], fill="#ea7a66")
    d.polygon([(96*k, 60*k), (70*k, 44*k), (92*k, 50*k), (96*k, 30*k), (100*k, 50*k), (122*k, 44*k)], fill="#7fcf5a")
    im.save(p)
    print("made", p.name)
