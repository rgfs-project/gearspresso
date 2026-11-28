"""Housing wall thickness vs height, measured on the exported mesh (radial wall below the ring teeth).

usage: python wall_profile.py <Housing.stl> [<Housing.stl> ...] out.json
"""
import json, sys
import numpy as np
import trimesh
from shapely.geometry import Polygon, LineString
from shapely.ops import unary_union

ZS = (0.5, 1.5, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 6.0, 7.0)


def wall_at(mesh, z):
    s = mesh.section(plane_origin=[0, 0, z], plane_normal=[0, 0, 1])
    if s is None:
        return None
    p2, _ = s.to_2D(to_2D=np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, -z], [0, 0, 0, 1]]))
    poly = unary_union([Polygon(p.exterior.coords, [h.coords for h in p.interiors]) for p in p2.polygons_full])
    widths = []
    for a in np.linspace(0, 2 * np.pi, 72, endpoint=False):     # radial rays, avoiding the grip flutes' troughs
        ray = LineString([(20 * np.cos(a), 20 * np.sin(a)), (40 * np.cos(a), 40 * np.sin(a))])
        seg = poly.intersection(ray)
        parts = getattr(seg, "geoms", [seg])
        if parts and not seg.is_empty:
            widths.append(min(x.length for x in parts if x.length > 0))
    return round(float(np.median(widths)), 2) if widths else None


def min_wall(mesh, zs=(3.25, 3.5, 4.0, 4.5, 5.0, 6.0)):
    """Thinnest horizontal wall through the shoulder zone, just above the 0.8 mm lip."""
    return min(w for w in (wall_at(mesh, z) for z in zs) if w is not None)


if __name__ == "__main__":
  out = {}
  for path in sys.argv[1:-1]:
    m = trimesh.load(path)
    out[path] = {str(z): wall_at(m, z) for z in ZS}
    print(path, out[path])
  json.dump({"z_mm": list(ZS), "wall_mm": out}, open(sys.argv[-1], "w"), indent=1)
