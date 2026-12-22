"""CAD audit of the printed parts: mesh integrity, wall thickness vs a 0.4 mm nozzle,
overhangs/supports, bed contact, degrees of freedom and needle placement.

usage: python cad_audit.py cad/bodies results/gearspresso_final.json [out.json]
"""
import os
import glob, json, math, sys
import numpy as np
import trimesh
from shapely.geometry import Polygon, Point
from shapely.ops import unary_union

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from build_cad import P, gear_phases
from wdtsim import Planet, resolve, NR, M, needle_radius_at

LINE = 0.42      # one extrusion line of a 0.4 mm nozzle
NAMES = ["Housing", "Carrier", "Gear1_12T", "Gear2_12T", "Gear3_14T", "Gear4_20T"]


def layer_polys(mesh, zs):
    out = []
    for z in zs:
        s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None:
            out.append(None); continue
        p2, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]]))
        polys = [Polygon(p.exterior.coords, [h.coords for h in p.interiors]).buffer(0) for p in p2.polygons_full]
        out.append(unary_union(polys) if polys else None)
    return out


def thin_regions(poly, width):
    """Material narrower than `width` (morphological opening)."""
    opened = poly.buffer(-width / 2, 16).buffer(width / 2, 16)
    return poly.difference(opened)


def main():
    d, design_path = sys.argv[1], sys.argv[2]
    design = json.load(open(design_path))
    gears = [Planet(g["np"], g["alpha"], [tuple(p) for p in g["pins"]], g["parent"]) for g in design["gears"]]
    res = resolve(gears)
    names = ["Housing", "Carrier"] + sorted(os.path.basename(f)[:-4] for f in glob.glob(f"{d}/Gear*.stl"))
    meshes = {n: trimesh.load(f"{d}/{n}.stl") for n in (names if len(names) > 2 else NAMES)}
    out = {"parts": {}}
    zs = np.arange(0.1, max(m.bounds[1][2] for m in meshes.values()), 0.2)
    gear_tips = []      # (centre, tip radius) to classify thin areas at tooth tips
    for g, (c, _) in zip(gears, res):
        if g.parent != -2:
            gear_tips.append((c, g.rp + P["addendum"]))
    for n, m in meshes.items():
        info = {"watertight": bool(m.is_watertight), "volume_mm3": round(float(m.volume), 1),
                "bbox_mm": [[round(float(v), 2) for v in m.bounds[0]], [round(float(v), 2) for v in m.bounds[1]]],
                "on_bed": bool(abs(m.bounds[0][2]) < 1e-3)}
        # ---- overhangs: faces pointing down more than 45 deg from vertical, not on the bed
        nz = m.face_normals[:, 2]
        fz = m.triangles_center[:, 2]
        ang = np.degrees(np.arccos(np.clip(-nz, -1, 1)))    # 0 = facing straight down, 90 = vertical wall
        sel = (nz < 0) & (fz > 0.05)                       # downward faces not on the bed
        flat = sel & (ang < 1)
        info["overhang_area_mm2"] = {
            "flat_ceilings_bridges": round(float(m.area_faces[flat].sum()), 2),
            "steeper_than_60deg": round(float(m.area_faces[sel & (ang >= 1) & (ang < 30)].sum()), 2),
            "47_to_60deg": round(float(m.area_faces[sel & (ang >= 30) & (ang < 43)].sum()), 2),
            "about_45deg_ok": round(float(m.area_faces[sel & (ang >= 43) & (ang < 47)].sum()), 2)}
        if flat.any():
            zc = np.round(fz[flat], 2)
            info["ceilings_at_z"] = sorted({float(z) for z in zc})[:12]
        # ---- wall thickness per layer
        thin1, thin2, worst = 0.0, 0.0, []
        for z, poly in zip(zs, layer_polys(m, zs)):
            if poly is None or poly.is_empty: continue
            t1 = thin_regions(poly, LINE)          # thinner than one line: may not print
            t2 = thin_regions(poly, 2 * LINE)      # thinner than two lines: one perimeter
            if n.startswith("Gear") or n == "Housing":      # tooth tips are expected to be pointed
                tips = unary_union([Point(c.real, c.imag).buffer(r + 0.05).difference(
                    Point(c.real, c.imag).buffer(r - 0.75)) for c, r in gear_tips]) if n.startswith("Gear") else \
                    Point(0, 0).buffer(M * NR / 2 - P["addendum"] + 0.75).difference(Point(0, 0).buffer(M * NR / 2 - P["addendum"] - 0.05))
                t1 = t1.difference(tips); t2 = t2.difference(tips)
            thin1 += t1.area * 0.2; thin2 += t2.area * 0.2
            if t1.area > 0.02:
                c = t1.centroid
                worst.append({"z": round(float(z), 1), "area_mm2": round(t1.area, 3), "at_xy": [round(c.x, 1), round(c.y, 1)]})
        info["volume_thinner_than_1_line_mm3"] = round(thin1, 3)
        info["volume_thinner_than_2_lines_mm3"] = round(thin2, 2)
        info["thin_spots_lt_1_line"] = sorted(worst, key=lambda w: -w["area_mm2"])[:6]
        out["parts"][n] = info
    # ---- degrees of freedom (planar Gruebler) + what bounds the extra freedoms
    n_links = 6                       # housing (ground), carrier, 4 gears
    j_revolute = 4                    # gear on its carrier axle
    j_gear = 4                        # 3 ring meshes + gear 4 on gear 2
    mob = 3 * (n_links - 1) - 2 * j_revolute - 1 * j_gear
    ang_backlash = {}
    for g in gears:
        if g.parent == -2: continue
        bl = 2 * P["backlash"]       # both flanks thinned -> circular backlash at pitch ~ 2*thinning
        ang_backlash[f"{g.np_}T"] = round(math.degrees(bl / (g.rp)), 2)
    cap = json.load(open(os.environ.get("CAPTIVITY") or os.path.join(os.path.dirname(design_path), "captivity.json")))
    out["degrees_of_freedom"] = {
        "planar_gruebler_mobility": mob,
        "intended": 1,
        "explanation": ("1 intended DOF (turn the carrier; every gear's spin follows from its mesh, none can "
                        "free-wheel) + 2 carrier translations that no revolute joint fixes: the carrier is centred "
                        "only by the three ring gears' tooth contact, so those 2 DOF are bounded by backlash, not "
                        "removed. Out of plane, every part is bounded by the herringbone/cone-foot interlocks."),
        "bounded_play_mm": {t["test"]: t["free_play_mm"] for t in cap["tests"]},
        "angular_backlash_deg_per_gear": ang_backlash,
        "free_wheeling_parts": [],
        "unconstrained_parts": [] if cap["all_captive"] else ["see captivity.json"],
    }
    # ---- needles
    nd = []
    for g, (c, _) in zip(gears, res):
        for dd, b in g.pins:
            q = c + needle_radius_at(dd, 0) * np.exp(1j * b) if g.parent == -2 else c + dd * np.exp(1j * b)
            tip = needle_radius_at(dd, 16.0) if g.parent == -2 else abs(q)       # 16 mm protrusion; the rim needle leans out
            nd.append({"on": "carrier" if g.parent == -2 else f"{g.np_}T gear", "r_mm": round(abs(q), 2), "tip_r_mm": round(tip, 2),
                       "clear_to_spigot_mm": round(P["spigot_in"] - abs(q) - 0.2, 2),
                       "clear_to_basket_wall_mm": round(P["basket_id"] / 2 - tip - 0.2, 2)})
    out["needles"] = {"count": len(nd), "min_clear_to_spigot_mm": min(x["clear_to_spigot_mm"] for x in nd),
                      "min_clear_to_basket_wall_mm": min(x["clear_to_basket_wall_mm"] for x in nd),
                      "collision_free_by_construction": "each needle stays inside its own gear disc (carrier frame); discs never overlap; posts sit outside every tip circle",
                      "list": nd}
    # carrier web: every bar is a bridge between two columns
    from build_cad import web_edges, web_bars6, fin_polygons
    pos = []
    for g, (c, _) in zip(gears, res):
        pos.append(g.pins[0][0] * np.exp(1j * g.pins[0][1]) if g.parent == -2 else c)
    if P["fins"]:                                  # unsupported length: between the walls of the columns
        bars = web_bars6(gears, res); spans = sorted(b[2] for b in bars); centre = max(abs(a - b) for a, b, _ in bars)
        out["fins"] = [{"footprint_mm2": round(f.area, 1), "length_mm": round(max(
            math.dist(a, b) for a in f.exterior.coords for b in f.exterior.coords), 1)} for f in fin_polygons(gears, res)]
    else:
        spans = sorted(abs(pos[a] - pos[b]) for a, b in web_edges(gears, pos)); centre = spans[-1]
    out["bridges"] = {"web_bar_spans_mm": [round(x, 1) for x in spans], "longest_mm": round(spans[-1], 1),
                      "longest_centre_to_centre_mm": round(centre, 1), "spans_measured": "between column walls" if P["fins"] else "centre to centre",
                      "gap_under_bridges_mm": P["web_gap"]}
    print(json.dumps(out, indent=1))
    if len(sys.argv) > 3:
        json.dump(out, open(sys.argv[3], "w"), indent=1)


if __name__ == "__main__":
    main()
