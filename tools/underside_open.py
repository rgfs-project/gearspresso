"""How open is the underside? Fraction of the spigot bore's area that is air between the moving parts,
sliced at a few heights. Also estimates the open area if a carrier 'dust floor' left only 0.5 mm rings.

usage: python underside_open.py <bodies_dir> '<layout json>' out.json   (GEAR_P env as for build_cad)
"""
import glob, json, math, os, sys
import numpy as np
import trimesh
from shapely.geometry import Point, Polygon
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(__file__))
from build_cad import P
from report import load
from wdtsim import resolve

bodies, layout, out = sys.argv[1:4]
si = P["spigot_in"]
bore = Point(0, 0).buffer(si, 256)
rows = []
meshes = [trimesh.load(f) for f in glob.glob(os.path.join(bodies, "*.stl")) if "Housing" not in f]
for z in (0.3, 2.0, 4.0):
    polys = []
    for m in meshes:
        s = m.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None:
            continue
        p2, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]]))
        polys += [Polygon(p.exterior.coords, [h.coords for h in p.interiors]) for p in p2.polygons_full]
    air = bore.difference(unary_union(polys))
    rows.append({"z_mm": z, "open_mm2": round(air.area), "open_pct": round(100 * air.area / bore.area, 1)})
# dust-floor estimate: plate on the carrier at bed level, 0.5 mm ring around each gear's bottom body and the spigot
g = load(layout); res = resolve(g); gap = 0.5
rings = math.pi * (si ** 2 - (si - gap) ** 2)
holes = 0.0
for x, (c, _) in zip(g, res):
    if x.parent == -2:
        continue
    rsp = min(x.rp - P["body_inset"], si - P["body_gap"] - abs(c))
    rings += math.pi * ((rsp + gap) ** 2 - rsp ** 2); holes += math.pi * (rsp + gap) ** 2
floor_area = math.pi * (si - gap) ** 2 - holes
json.dump({"bore_area_mm2": round(bore.area), "slices": rows,
           "dust_floor_estimate": {"open_mm2": round(rings), "open_pct": round(100 * rings / bore.area, 1),
                                   "plate_area_mm2": round(floor_area), "mass_g_1mm_PLA": round(floor_area * 1.0 * 1.24e-3, 2)}},
          open(out, "w"), indent=1)
print(open(out).read())
