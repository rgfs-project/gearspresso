"""How much printer XY error can a design take before separate parts touch?

Sweeps the per-side wall growth in tolerance_check.py (elephant's foot held at a compensated
0.10 mm) and reports the first growth at which any layer fuses.
usage: python fuse_threshold.py <bodies_dir> '<GEAR_P json>' out.json
"""
import json, os, subprocess, sys

d, gp, out = sys.argv[1], sys.argv[2], sys.argv[3]
env = dict(os.environ, GEAR_P=gp)
rows = []
for xy in (0.10, 0.13, 0.15, 0.17, 0.18, 0.19, 0.20, 0.21):
    r = subprocess.run([sys.executable, os.path.join(os.path.dirname(__file__), "tolerance_check.py"), d, "0.2", str(xy), "0.10"],
                       capture_output=True, text=True, env=env)
    j = json.loads(r.stdout[r.stdout.find("{"):])
    f = j["fused_layers"]
    rows.append({"xy_growth_per_side_mm": xy, "fused_layers": len(f), "min_air_mm": j["min_after_print_error"],
                 "first_fused": (f[0]["pair"] if f else None)})
    print(rows[-1], flush=True)
first = next((r["xy_growth_per_side_mm"] for r in rows if r["fused_layers"]), None)
last_ok = max((r["xy_growth_per_side_mm"] for r in rows if not r["fused_layers"]), default=None)
json.dump({"elephant_foot_mm": 0.10, "sweep": rows, "last_growth_with_air_everywhere_mm": last_ok,
           "first_growth_that_fuses_mm": first,
           "note": "fused = less than 0.05 mm of air left between two different parts on some layer"},
          open(out, "w"), indent=1)
