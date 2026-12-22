"""Annotated engineering figures: callouts on the SolidCraft renders + an exact layout diagram.

usage: python annotate.py <section.png> out_dir
"""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely import affinity
from shapely.geometry import Point

sys.path.insert(0, os.path.dirname(__file__))
from gearprofile import ext_poly
from wdtsim import Planet, resolve, NR
from build_cad import P, gear_phases, web_edges, web_outline, web_outline6, fin_polygons

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
try:
    FONT = ImageFont.truetype("DejaVuSans.ttf", 15)
    FONT_B = ImageFont.truetype("DejaVuSans-Bold.ttf", 17)
except OSError:
    FONT = FONT_B = ImageFont.load_default()
ACCENT = (176, 90, 30)


def callouts(src, dst, title, notes, size=(1240, 640), offset=(140, 20)):
    """notes: [(target_xy_in_src, label_xy_in_canvas, text)]"""
    im = Image.open(src).convert("RGB")
    canvas = Image.new("RGB", size, (246, 244, 240))
    canvas.paste(im, offset)
    d = ImageDraw.Draw(canvas)
    d.text((16, 12), title, fill=(40, 30, 20), font=FONT_B)
    for (tx, ty), (lx, ly), text in notes:
        tx, ty = tx + offset[0], ty + offset[1]
        lines = text.split("\n")
        w = max(d.textlength(l, font=FONT) for l in lines)
        h = 19 * len(lines)
        bx = lx if lx < size[0] / 2 else lx - w
        anchor = (bx + (w if lx < size[0] / 2 else 0), ly + h / 2)
        d.line([anchor, (tx, ty)], fill=ACCENT, width=2)
        d.ellipse([tx - 4, ty - 4, tx + 4, ty + 4], fill=ACCENT)
        d.rectangle([bx - 6, ly - 4, bx + w + 6, ly + h + 2], fill=(255, 255, 255), outline=ACCENT)
        for k, l in enumerate(lines):
            d.text((bx, ly + 19 * k), l, fill=(30, 25, 20), font=FONT)
    canvas.save(dst)


def layout(dst):
    d = json.load(open(os.path.join(ROOT, "results", os.environ.get("LAYOUT", "rev7_layout.json"))))
    gears = [Planet(g["np"], g["alpha"], [tuple(p) for p in g["pins"]], g["parent"]) for g in d["gears"]]
    res = resolve(gears); ph = gear_phases(gears, res)
    fig, ax = plt.subplots(figsize=(9, 9))
    ring = Point(0, 0).buffer(28.6, 256).difference(ext_poly(NR, backlash=-P["backlash"], addendum=P["dedendum"], dedendum=P["addendum"]))
    x, y = ring.exterior.xy; ax.fill(x, y, color="#3a3a3e")
    for h in ring.interiors:
        x, y = h.xy; ax.fill(x, y, color="#f6f4f0")
    for r, ls, lab in ((P["basket_id"] / 2, "--", "basket wall (51 mm)"), (P["spigot_in"], ":", "spigot inner wall")):
        ax.add_patch(plt.Circle((0, 0), r, fill=False, ls=ls, lw=1, color="#8a5a2b"))
    pos = []
    if P["fins"]:
        for f in fin_polygons(gears, res): ax.fill(*f.exterior.xy, color="#b0773a")
    names = {0: "Gear 1", 1: "Gear 2", 2: "Gear 3", 3: "Gear 4"}
    for i, (g, (c, s), p) in enumerate(zip(gears, res, ph)):
        if g.parent == -2:
            q = g.pins[0][0] * np.exp(1j * g.pins[0][1]); pos.append(q)
            if not P["fins"]: ax.add_patch(plt.Circle((q.real, q.imag), P["post_r"], color="#b0773a"))
            ax.plot(q.real, q.imag, "o", ms=4 if P["fins"] else 3, color="white", mec="k", mew=0.6, zorder=5)
            continue
        pos.append(c)
        prof = affinity.translate(ext_poly(g.np_, backlash=P["backlash"], addendum=P["addendum"], dedendum=P["dedendum"], phase=p), c.real, c.imag)
        x, y = prof.exterior.xy
        ax.fill(x, y, color="#5b5b63" if g.parent == -1 else "#7a5a35", ec="k", lw=0.4)
        ax.add_patch(plt.Circle((c.real, c.imag), P["axle_r"], color="#b0773a"))
        for dd, b in g.pins:
            z = c + dd * np.exp(1j * b); ax.plot(z.real, z.imag, "o", ms=4, color="white", mec="k", mew=0.6)
        role = "ring gear" if g.parent == -1 else f"driven by gear {g.parent + 1}"
        ax.annotate(f"{names[i]} · {g.np_}T · {role}\nspin {1 + s:+.2f}× · {len(g.pins)} needles",
                    (c.real, c.imag), xytext=((37 if c.real > 0 else -37, c.imag) if g.parent >= 0 else (max(-36, min(36, c.real * 1.6 + (8 if c.real >= 0 else -8))), max(-38, min(38, c.imag * 1.55 + (8 if c.imag >= 0 else -8))))),
                    ha="center", fontsize=9, arrowprops=dict(arrowstyle="-", color="#b05a1e"),
                    bbox=dict(boxstyle="round", fc="white", ec="#b05a1e"))
    web = web_outline6(gears, res) if P["fins"] else web_outline([(p.real, p.imag) for p in pos], web_edges(gears, pos))
    for loop in [web.exterior, *(web.interiors if P["fins"] else [])]:
        x, y = loop.xy; ax.plot(x, y, color="#b0773a", lw=1.2, alpha=0.8)
    ax.text(0, -44, "carrier web (outline, above the gears) · orange = carrier fins, bed to web · white dots = needles",
            ha="center", fontsize=9, color="#5b4c3e")
    ax.set_xlim(-46, 46); ax.set_ylim(-46, 46); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title("Gearspresso revision 7 layout, seen from above (exact tooth profiles)", fontsize=12)
    fig.tight_layout(); fig.savefig(dst, dpi=110); plt.close(fig)


if __name__ == "__main__":
    section, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if "--layout-only" in sys.argv:
        layout(f"{out}/layout_annotated.png"); print("ok"); sys.exit()
    R = os.path.join(ROOT, "renders")
    callouts(section, f"{out}/annotated_section.png", "Revision 4: cross-section through the tool axis and the 14T gear's axle (SolidCraft)", [
        ((150, 300), (14, 300), "45° shoulder rests on the\nbasket rim (no supports)"),
        ((207, 388), (14, 520), "Spigot drops into the\n51 mm basket (funnel-style)"),
        ((272, 282), (14, 200), "Herringbone teeth: chevrons lock\nthe gears to the ring (up and down)"),
        ((330, 192), (14, 90), "Carrier web: straight bridges between\naxle columns, 1.0 mm above the gears"),
        ((392, 135), (640, 46), "Finger knob: 45° cone out of the web,\nconcave dimple on top"),
        ((420, 345), (430, 585), "20T gear, cut off-centre (driven through\ngear 2, spins forwards 3.6×)"),
        ((610, 402), (1226, 540), "Axle cone foot inside the gear's\ncountersink: carrier can't lift off"),
        ((612, 318), (1226, 330), "14T gear on its carrier axle\n(0.6 mm clearance)"),
        ((688, 240), (1226, 110), "Ring gear: part of the housing,\n0.40 mm mesh clearance"),
        ((270, 393), (14, 410), "Dust floor: plate on the carrier,\ncloses the underside"),
    ])
    callouts(f"{R}/iso_bottom.png", f"{out}/annotated_underside.png", "Revision 4 underside (SolidCraft render)", [
        ((470, 320), (14, 80), "Gear 4 · 20T · 4 needles\n(blind holes from below)"),
        ((372, 335), (14, 300), "12T idler gear (no needles):\ncentres the carrier"),
        ((518, 268), (1226, 80), "12T idler gear (no needles):\none of the two also drives the 20T gear"),
        ((555, 380), (1226, 300), "Gear 3 · 14T · 6 needles"),
        ((468, 395), (14, 520), "Dust floor on the carrier: 0.75 mm rings\naround the gears; the 4 post needles exit through it"),
        ((640, 290), (1226, 520), "Spigot + 45° shoulder"),
    ], offset=(140, 0))
    callouts(f"{R}/iso_top.png", f"{out}/annotated_top.png", "Revision 4 top (SolidCraft render)", [
        ((495, 168), (14, 80), "Finger knob with concave dimple:\nhold the rim, circle your finger"),
        ((570, 270), (1226, 80), "Spinner-wheel web: every bar is a\nbridge between two columns"),
        ((645, 320), (1226, 320), "Fluted housing: hold it still"),
        ((390, 285), (14, 330), "Internal herringbone ring (52T)"),
        ((480, 398), (14, 540), "Spigot below drops into the basket"),
    ], offset=(140, 0))
    layout(f"{out}/layout_annotated.png")
    print("ok")
