"""Layer-by-layer print-in-place check against a budget-printer error model.

Slices every part (separate STL per body) at each layer, the way a slicer does, and
measures the gap between *different* parts on each layer. Then it subtracts how much a
budget printer (Ender 3 V3 SE class) grows each wall:
  * XY error  : walls print up to `xy` mm fat on every side (over-extrusion, ringing, seam)
  * first layer: walls print `ef` mm fat on top of that (elephant's foot), for z < `ef_h`
A gap survives if what is left after both walls grow is >= `min_air` (air the
first twist can break through). Also reports the smallest vertical air gap, in layers.

usage: python tolerance_check.py cad/bodies [layer=0.2] [xy=0.15] [ef=0.25] [out.json]
"""
import itertools, json, sys
import numpy as np
import trimesh
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union


def sections(mesh, zs):
    out = []
    for z in zs:
        s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
        if s is None:
            out.append(None); continue
        p2, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]]))
        # even-odd fill of every closed loop: robust when trimesh fails to nest a hole inside its outline
        # (it happens when a slice lands exactly on a horizontal face)
        loops = sorted((Polygon(q.exterior.coords).buffer(0) for q in p2.polygons_closed if q is not None),
                       key=lambda q: -q.area)
        # drop duplicate loops (a doubled surface left by a CAD boolean would cancel itself under even-odd)
        uniq = []
        for q in loops:
            if not any(abs(q.area - u.area) < 0.01 * u.area and q.symmetric_difference(u).area < 0.01 * u.area for u in uniq):
                uniq.append(q)
        loops = uniq
        acc = None
        for q in loops:
            if q.is_empty:
                continue
            acc = q if acc is None else acc.symmetric_difference(q)
        out.append(acc if acc is not None and not acc.is_empty else None)
    return out


def main():
    d = sys.argv[1]
    layer = float(sys.argv[2]) if len(sys.argv) > 2 else 0.2
    xy = float(sys.argv[3]) if len(sys.argv) > 3 else 0.15
    ef = float(sys.argv[4]) if len(sys.argv) > 4 else 0.25
    import glob as _g, os as _o
    names = sorted(_o.path.basename(f)[:-4] for f in _g.glob(f"{d}/*.stl"))
    meshes = {n: trimesh.load(f"{d}/{n}.stl") for n in names}
    zmax = max(m.bounds[1][2] for m in meshes.values())
    zs = np.arange(layer / 2, zmax, layer)
    S = {n: sections(m, zs) for n, m in meshes.items()}
    worst = []          # per layer: (z, min gap, pair)
    fail = []
    for k, z in enumerate(zs):
        best = (9.0, None)
        for a, b in itertools.combinations(names, 2):
            pa, pb = S[a][k], S[b][k]
            if pa is None or pb is None or pa.is_empty or pb.is_empty:
                continue
            if pa.distance(pb) > best[0]:
                continue
            g = pa.distance(pb)
            if g < best[0]:
                best = (g, (a, b))
        if best[1] is None:
            continue
        grow = xy + (ef if z < layer else 0.0)   # elephant's foot: first layer
        left = best[0] - 2 * grow
        worst.append({"z": round(float(z), 2), "gap": round(best[0], 3), "after_print_error": round(left, 3), "pair": best[1]})
        if left < 0.05:
            fail.append(worst[-1])
    # vertical air gaps: a part above another part's footprint within 1.2 mm
    vmin = (99, None)
    for a, b in itertools.permutations(names, 2):
        for k in range(len(zs)):
            pa = S[a][k]
            if pa is None or pa.is_empty: continue
            for j in range(k + 1, min(len(zs), k + 7)):
                pb = S[b][j]
                if pb is None or pb.is_empty: continue
                if pa.intersection(pb).area > 0.05:
                    air = j - k - 1
                    if air < vmin[0]:
                        vmin = (air, (a, b, round(float(zs[k]), 2), round(float(zs[j]), 2)))
                    break
    gaps = [w["gap"] for w in worst]
    first = [w for w in worst if w["z"] < layer]
    res = {
        "layer_mm": layer, "xy_error_per_side": xy, "elephant_foot_per_side": ef,
        "layers_checked": len(worst),
        "min_gap_any_layer": min(gaps),
        "min_gap_first_layer": min(w["gap"] for w in first),
        "min_after_print_error": min(w["after_print_error"] for w in worst),
        "tightest_layers": sorted(worst, key=lambda w: w["after_print_error"])[:6],
        "min_vertical_air_layers": vmin[0], "min_vertical_where": vmin[1],
        "fused_layers": fail,
        "pass": not fail and vmin[0] >= 2,
    }
    print(json.dumps(res, indent=1))
    if len(sys.argv) > 5:
        json.dump(res, open(sys.argv[5], "w"), indent=1)


if __name__ == "__main__":
    main()
