"""Verify the test coupon: layer check against a budget printer, slicer time/filament, size.
usage: GEAR_P='<same as the tool>' python coupon_check.py ../cad/coupon ../results/coupon.json"""
import glob, json, os, subprocess, sys
import trimesh
d, outp = sys.argv[1], sys.argv[2]
here = os.path.dirname(os.path.abspath(__file__))
tc = subprocess.run([sys.executable, os.path.join(here, "tolerance_check.py"), os.path.join(d, "bodies"), "0.2", "0.15", "0.25"], capture_output=True, text=True)
tj = json.loads(tc.stdout[tc.stdout.find("{"):])
mf = subprocess.run([sys.executable, os.path.join(here, "mfg_check.py"), os.path.join(d, "test_coupon.stl"), "/dev/null"], capture_output=True, text=True)
sl = json.loads(mf.stdout[mf.stdout.find("{"):])["slicer_ender3v3se_pla_0p2"]
ms = {os.path.basename(f)[:-4]: trimesh.load(f) for f in glob.glob(os.path.join(d, "bodies", "*.stl"))}
lo = [min(m.bounds[0][i] for m in ms.values()) for i in range(3)]; hi = [max(m.bounds[1][i] for m in ms.values()) for i in range(3)]
log = json.load(open(os.path.join(d, "build.json"))) if os.path.exists(os.path.join(d, "build.json")) else {}
out = {"interferences": log.get("interferences", 0), "bridge_span_mm": log.get("bridge_span_mm", 27.0),
       "layer_check_pass": tj["pass"], "min_air_after_print_error_mm": tj["min_after_print_error"],
       "min_vertical_air_layers": tj.get("min_vertical_air_layers"), "slicer": sl,
       "size_mm": [round(h - l, 1) for h, l in zip(hi, lo)], "helix_deg": json.loads(os.environ.get("GEAR_P", "{}")).get("helix", 30.0)}
json.dump(out, open(outp, "w"), indent=1); print(json.dumps(out))
