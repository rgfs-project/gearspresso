"""Run every geometric, print and strength check on a built design and collect the results.

usage: GEAR_P='<params>' python verify_design.py <design dir> <layout.json> <out.json> [tag]
Writes results/{strength,mfg_check,cad_audit}.json, fuse_threshold_<tag>.json and
underside_open_<tag>.json when tag is given, and a summary in <out.json>.
Run captivity_check.py first (cad_audit reads its results). RESULTS_DIR keeps a revision's files apart
(revision 6: results/rev6; the files directly in results/ are revision 5's and feed the PDF report).
"""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import trimesh
here = os.path.dirname(os.path.abspath(__file__)); RES = os.path.abspath(os.environ.get("RESULTS_DIR", os.path.join(here, "..", "results")))
d, layout, outp = sys.argv[1:4]; tag = sys.argv[4] if len(sys.argv) > 4 else None
gp = os.environ.get("GEAR_P", "{}"); env = dict(os.environ, GEAR_P=gp, CAPTIVITY=os.path.join(RES, "captivity.json"),
                                                KINEMATICS=os.path.join(RES, "kinematics.json"))
bodies = os.path.join(d, "bodies")


def run(*a, **kw):
    r = subprocess.run([sys.executable, *a], capture_output=True, text=True, env=kw.get("env", env), cwd=here)
    if r.returncode:
        raise RuntimeError(f"{a[0]} failed: {r.stderr[-800:]}")
    return r.stdout


def tol(layer, xy, ef):
    t = run("tolerance_check.py", bodies, str(layer), str(xy), str(ef)); j = json.loads(t[t.find("{"):])
    return {"pass": j["pass"], "min_air_mm": j["min_after_print_error"], "fused": [f["pair"] for f in j["fused_layers"]][:3],
            "min_vertical_air_layers": j["min_vertical_air_layers"]}


out = {"design_dir": os.path.relpath(d, os.path.join(here, "..")), "params": json.loads(gp)}
# the slow checks don't depend on each other, so they run three at a time (each is its own process)
hw_out = os.path.join(RES, f"needle_hole_walls_{tag}.json" if tag else "needle_hole_walls.json")
pool = ThreadPoolExecutor(3)
layers = {"0.2mm_layers_budget_printer_no_ef_comp": pool.submit(tol, 0.2, 0.15, 0.25),
          "0.2mm_layers_budget_printer_ef_comp": pool.submit(tol, 0.2, 0.15, 0.10),
          "0.16mm_layers_budget_printer_no_ef_comp": pool.submit(tol, 0.16, 0.15, 0.25)}
walls = pool.submit(run, "hole_walls.py", os.path.join(d, "spirographic_wdt_51mm.3mf"), hw_out, layout)
if tag:
    fuse = pool.submit(run, "fuse_threshold.py", bodies, gp, os.path.join(RES, f"fuse_threshold_{tag}.json"))
    under = pool.submit(run, "underside_open.py", bodies, layout, os.path.join(RES, f"underside_open_{tag}.json"))
out["layer_check"] = {k: f.result() for k, f in layers.items()}
log = json.load(open(os.path.join(d, "build_log.json")))
out["interferences"] = log["interference"]["count"]
out["bodies_checked"] = log["interference"]["checked"]
from wall_profile import min_wall
out["min_housing_wall_mm"] = min_wall(trimesh.load(os.path.join(bodies, "Housing.stl")))
out["watertight"] = {os.path.basename(f)[:-4]: bool(trimesh.load(os.path.join(bodies, f)).is_watertight) for f in os.listdir(bodies)}
if tag:
    fuse.result()
    out["fuse_threshold"] = {k: v for k, v in json.load(open(os.path.join(RES, f"fuse_threshold_{tag}.json"))).items() if k != "sweep"}
    under.result()
    out["underside_open_pct_at_bed"] = json.load(open(os.path.join(RES, f"underside_open_{tag}.json")))["slices"][0]["open_pct"]
# needle holes must be closed holes (not grooves) all the way up: count closed holes in each gear slice
from tolerance_check import sections
from report import load as _load
from shapely.geometry import Polygon as _Poly
_lay = _load(layout); _gi = [g for g in _lay if g.parent != -2]
holes = {}
for i, g in enumerate(_gi):
    name = f"Gear{i + 1}_{g.np_}T"
    m = trimesh.load(os.path.join(bodies, name + ".stl"))
    zs = (0.5, 1.0, 2.0, 3.0, 4.0, 4.4, 6.0, 9.0, 12.0)
    cnt = []
    for z, sec in zip(zs, sections(m, zs)):
        geoms = getattr(sec, "geoms", [sec]) if sec is not None else []
        cnt.append(sum(len(q.interiors) for q in geoms))
    expected = len(g.pins) + 1                      # every needle hole + the axle bore
    holes[name] = {"expected": expected, "closed_holes_by_z": dict(zip(map(str, zs), cnt)), "ok": all(c == expected for c in cnt)}
out["needle_holes_closed"] = {"all_ok": all(h["ok"] for h in holes.values()), "gears": holes}
# wall around every needle hole, against the layout rule (tools/hole_walls.py)
walls.result()
hw = json.load(open(hw_out))
out["needle_hole_walls"] = {"rule_mm": hw["rule_wall_mm"], "min_wall_mm": hw["min_wall_mm"],
                            "min_wall_above_relief_mm": hw["min_wall_above_relief_mm"],
                            "below_rule": len(hw["below_rule_above_relief"]), "pass": not hw["below_rule_above_relief"]}
cap = json.load(open(os.path.join(RES, "captivity.json")))
out["captivity"] = {"all_captive": cap["all_captive"], "tests": len(cap["tests"]),
                    "free_play_mm": [min(t["free_play_mm"] for t in cap["tests"]), max(t["free_play_mm"] for t in cap["tests"])]}
run("cad_audit.py", bodies, layout, os.path.join(RES, "cad_audit.json"))
aud = json.load(open(os.path.join(RES, "cad_audit.json")))
out["cad_audit"] = {"steeper_than_60deg_mm2": round(sum(p["overhang_area_mm2"]["steeper_than_60deg"] for p in aud["parts"].values()), 2),
                    "47_to_60deg_mm2": round(sum(p["overhang_area_mm2"]["47_to_60deg"] for p in aud["parts"].values()), 2),
                    "longest_bridge_mm": aud["bridges"]["longest_mm"],
                    "longest_bridge_centre_to_centre_mm": aud["bridges"]["longest_centre_to_centre_mm"], "fins": aud.get("fins"), "all_on_bed": all(p["on_bed"] for p in aud["parts"].values())}
_L = json.load(open(layout))["gears"]
_ch = next((g for g in _L if g["parent"] >= 0), None)
env["NEEDLES"] = str(sum(len(g["pins"]) for g in _L))
if _ch: env["TRAIN"] = ",".join(str(g["np"]) for g in _L if g["parent"] == -1) + f":{_L[_ch['parent']]['np']},{_ch['np']}"
_rim = max((g["np"] for g in json.load(open(layout))["gears"] if g["parent"] == -1 and g["pins"]), default=14)
run("mfg_check.py", os.path.join(d, "spirographic_wdt_51mm.stl"), os.path.join(RES, "mfg_check.json"), env=dict(env, RIM_N=str(_rim)))
mf = json.load(open(os.path.join(RES, "mfg_check.json")))
out["slicer"] = mf["slicer_ender3v3se_pla_0p2"]; out["contact_ratio"] = mf.get("train", mf["contact_ratio"])
st = json.loads(run("strength_check.py", os.path.join(RES, "strength.json"), env=dict(env, BODIES=bodies, TOOTH_MODEL="with_fillet")))
p = st["PLA"]
out["strength_PLA"] = {"drop_1m_hardwood": p["drop"]["cases"]["hardwood_1.0m"], "drop_1m_stone": p["drop"]["cases"]["stone/tile_1.0m"],
                       "knob_tug_kgf": p["knob_tug"]["pull_to_break_kgf"], "fatigue_SF": p["use_1000_turns"]["SF_fatigue"],
                       "jam_SF": p["jam_forced"]["SF"], "post_neck_SF": p["needle_side_knock"]["SF_post_neck"]}
json.dump(out, open(outp, "w"), indent=1)
print(json.dumps(out, indent=1))
