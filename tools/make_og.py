"""Φτιάχνει το og.png (1200x630) για τις κάρτες κοινοποίησης. Τρέχει μόνο όταν αλλάξει το όνομα:
python3 tools/make_og.py  (θέλει Pillow και μια γραμματοσειρά με ελληνικά)"""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C = json.load(open(os.path.join(ROOT, "content.json"), encoding="utf-8"))
FONTS = [r"C:\Windows\Fonts\segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
FONTS_R = [r"C:\Windows\Fonts\segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]
font = lambda fs, size: ImageFont.truetype(next(f for f in fs if os.path.exists(f)), size)
W, H = 1200, 630
im = Image.new("RGB", (W, H), "#fffaf4"); d = ImageDraw.Draw(im)
d.rectangle([0, 520, W, H], fill="#6b4a2c"); d.rectangle([0, 520, W, 534], fill="#8b6542")
for x, h in ((820, 300), (960, 220)):  # δύο κεχριμπαρένια μπουκαλάκια στο ράφι
    top = 520 - h
    d.rounded_rectangle([x, top, x + 110, 520], 26, fill="#b4600f")
    d.rounded_rectangle([x + 30, top - 40, x + 80, top + 4], 8, fill="#1c1814")
    d.rounded_rectangle([x + 14, top + 60, x + 96, top + 140], 6, fill="#ffffff")
d.rounded_rectangle([1090, 400, 1170, 520], 16, fill="#e9e2d8"); d.rounded_rectangle([1084, 384, 1176, 408], 8, fill="#7fb7d8")
d.text((80, 150), C["name"], font=font(FONTS, 128), fill="#1c1814")
tag = C["ui"][C["languages"][0]]["tagline"]
words, lines, cur = tag.split(), [], ""
for w in words:
    t = (cur + " " + w).strip()
    if d.textlength(t, font=font(FONTS_R, 44)) > 640: lines.append(cur); cur = w
    else: cur = t
lines.append(cur)
for i, ln in enumerate(lines): d.text((84, 320 + i * 58), ln, font=font(FONTS_R, 44), fill="#5d544b")
im.save(os.path.join(ROOT, "og.png"), optimize=True); print("og.png OK")
