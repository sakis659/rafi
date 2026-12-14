"""
make_og.py: φτιάχνει το og.png (1200x630), την εικόνα που φαίνεται όταν κάποιος στέλνει το link του site.

Τρέχει μόνο όταν αλλάξει το όνομα ή το μότο στο content.json:  python3 tools/make_og.py
Θέλει το Pillow (pip install pillow) και μια γραμματοσειρά με ελληνικά.
Το φόντο, tools/og-fonto.webp, είναι βγαλμένο από το 3D ράφι της αρχικής.
"""
import json
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(ROOT, "content.json"), encoding="utf-8") as fh:
    C = json.load(fh)

# Δοκιμάζει με τη σειρά Windows, Linux και Mac, και κρατά την πρώτη γραμματοσειρά που υπάρχει.
BOLD = [r"C:\Windows\Fonts\segoeuib.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"]
PLAIN = [r"C:\Windows\Fonts\segoeui.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"]


def font(files, size):
    return ImageFont.truetype(next(f for f in files if os.path.exists(f)), size)


image = Image.open(os.path.join(ROOT, "tools", "og-fonto.webp")).convert("RGB")
draw = ImageDraw.Draw(image)
draw.text((64, 120), C["name"], font=font(BOLD, 124), fill="#ffffff")

# Σπάει το μότο σε γραμμές, ώστε να χωρά αριστερά από το ράφι.
small = font(PLAIN, 40)
lines, line = [], ""
for word in C["ui"][C["languages"][0]]["tagline"].split():
    longer = (line + " " + word).strip()
    if draw.textlength(longer, font=small) > 370:
        lines.append(line)
        line = word
    else:
        line = longer
lines.append(line)
for i, text in enumerate(lines):
    draw.text((68, 290 + i * 54), text, font=small, fill="#d5e5dd")

image.save(os.path.join(ROOT, "og.png"), optimize=True)
print("og.png OK")
