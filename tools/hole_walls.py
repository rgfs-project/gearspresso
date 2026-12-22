"""How much plastic is left around each needle hole? Slices every body of a print file at several
heights and measures, for each 0.8 mm needle hole, the thinnest wall to the outside of its part
(ignoring other holes and the axle bore). Also works out the widest band a 14T gear has for a needle
hole at the bed, between the axle countersink and the spigot-zone trim, to show which wall targets
the current gear train can meet at all.

usage: python hole_walls.py <print.3mf> out.json [layout.json]
(with a layout, the band is worked out for each needle-carrying ring gear in it; without, for a 14T)
"""
import json, sys
import numpy as np
import trimesh
from shapely.geometry import Polygon

from wdtsim import CSK_R, BODY_MAX_R, M, NR, HOLE_WALL_MIN

src, out = sys.argv[1:3]
layout = sys.argv[3] if len(sys.argv) > 3 else None
RULE = round(HOLE_WALL_MIN - 0.4, 2)   # wall the layout search asks for (hole radius 0.4)
HOLE_R_MAX = 0.6                     # interiors smaller than this are needle holes
ZS = [0.3, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0]
scene = trimesh.load(src)
holes = {}; last = {}
for name, g in scene.geometry.items():
    for z in ZS:
        sec = g.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if sec is None:
            continue
        p2, _ = sec.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]]))
        for p in p2.polygons_full:
            for h in p.interiors:
                hp = Polygon(h)
                if (hp.area / np.pi) ** 0.5 > HOLE_R_MAX:
                    continue
                c = hp.centroid
                # the same hole on the layer below: a leaning rim hole wanders inwards going up (by 1.0 mm in revision 7)
                key = next((k for k in holes if k[0] == name and np.hypot(last[k][0] - c.x, last[k][1] - c.y) < 0.8),
                           (name, round(c.x, 1), round(c.y, 1)))
                last[key] = (c.x, c.y)
                holes.setdefault(key, {})[z] = p.exterior.distance(hp)

rows = []
for (name, x, y), walls in sorted(holes.items()):
    spigot = [w for z, w in walls.items() if z < 4.5]
    above = [w for z, w in walls.items() if z >= 4.5]
    rows.append({"body": name, "x": x, "y": y, "r_from_axis": round(float(np.hypot(x, y)), 2),
                 "min_wall_mm": round(min(walls.values()), 2),
                 "min_wall_spigot_zone_mm": round(min(spigot), 2) if spigot else None,
                 "min_wall_above_mm": round(min(above), 2) if above else None,
                 "min_wall_above_relief_mm": round(min(w for z, w in walls.items() if z >= 1.0), 2)})

# a ring gear at the bed: the needle hole sits between the countersink (r = CSK_R) and the trimmed body
def band(n):
    c = M * (NR - n) / 2
    b = (BODY_MAX_R - c) - CSK_R
    return {"teeth": n, "countersink_r_mm": CSK_R, "trimmed_body_r_mm": round(BODY_MAX_R - c, 2),
            "band_mm": round(b, 2), "hole_d_mm": 0.8, "walls_left_total_mm": round(b - 0.8, 2),
            "two_perimeter_walls_fit": b - 0.8 >= 1.6, "rule_walls_fit": b - 0.8 >= 2 * RULE - 1e-9}
if layout:
    lay = json.load(open(layout))
    rims = sorted({g["np"] for g in lay["gears"] if g["parent"] == -1 and g["pins"]})
else:
    rims = [14]
res = {
    "source": src, "rule_wall_mm": RULE,
    "holes": rows,
    "thin": [r for r in rows if r["min_wall_mm"] < 0.8],
    # the 45 deg first-layer relief thins every wall over its lowest 0.5 mm (elephant's foot fills it back),
    # so the rule is checked from z = 1 mm up; 0.05 mm allows for the mesh's facets
    "below_rule_above_relief": [r for r in rows if r["min_wall_above_relief_mm"] < RULE - 0.05],
    "min_wall_mm": min(r["min_wall_mm"] for r in rows),
    "min_wall_above_relief_mm": min(r["min_wall_above_relief_mm"] for r in rows),
    "ring_gear_bed_band": [band(n) for n in rims],
}
res["gear14_bed_band"] = band(14)        # revision 4's needle gear, for comparison
json.dump(res, open(out, "w"), indent=1)
for r in rows:
    print(f'{r["body"]:10s} ({r["x"]:6.1f},{r["y"]:6.1f})  min wall {r["min_wall_mm"]:.2f}  '
          f'spigot zone {r["min_wall_spigot_zone_mm"]}  above {r["min_wall_above_mm"]}')
print(json.dumps(res["ring_gear_bed_band"]), "rule", RULE, "below rule above relief:", len(res["below_rule_above_relief"]))
