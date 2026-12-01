"""Labelled render sheet of the design alternatives (top row: top view, bottom row: underside).
The revision 5 images are SolidCraft raster renders of the decimated exported bodies, framed to match the others."""
import os
from PIL import Image, ImageDraw, ImageFont
R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "renders")
names = [("A_robust", "A: Robust layout"), ("B_hardened", "B: Hardened"), ("C_lean", "C: Lean, 3 gears"), ("rev4", "Revision 4"), ("rev5", "Revision 5 (current)")]
try:
    F = ImageFont.truetype("DejaVuSans-Bold.ttf", 22); f = ImageFont.truetype("DejaVuSans.ttf", 16)
except OSError:
    F = f = ImageFont.load_default()
ims = [[Image.open(os.path.join(R, f"alt_{n}_{v}.png")).crop((240, 90, 720, 470)) for v in ("top", "bottom")] for n, _ in names]
w, h = ims[0][0].size
s = Image.new("RGB", (w * len(names), h * 2 + 40), "white"); d = ImageDraw.Draw(s)
for i, ((t, b), (_, label)) in enumerate(zip(ims, names)):
    s.paste(t, (i * w, 40)); s.paste(b, (i * w, 40 + h))
    d.text((i * w + 14, 8), label, fill=(150, 75, 20) if "current" in label else (40, 30, 20), font=F)
    d.text((i * w + 14, 48), "top", fill=(90, 80, 70), font=f); d.text((i * w + 14, 48 + h), "underside", fill=(90, 80, 70), font=f)
s.save(os.path.join(R, "alternatives_sheet.png"))
