"""Compare design alternatives on coverage, robustness, parts, print time, material,
operating force, size, strength and verification.
usage: python compare_designs.py [--only "Rev 5 (current)" ...]
--only recomputes the named designs and keeps the other rows of results/design_comparison.json
(the alternatives' exported bodies are not committed, so they can only be re-run after rebuilding them)."""
import json, math, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from report import load
from wdtsim import Bed, pin_paths, resolve

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda *p: os.path.join(ROOT, *p)
HARD = {"root_fillet": 0.3, "face": 10.0, "collar_h": 0.5, "post_offset_neck": True, "knob_at_r": 20.0,
        "knob_r": 5.5, "housing_top": 21.0}
REV4 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "rev4_params.json")))
REV5 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "rev5_params.json")))
DESIGNS = [
    ("Original", "results/gearspresso_final.json", "cad/alternatives/original", {}, "as_printed"),
    ("A: Robust layout", "results/alt_A_robust.json", "cad/alternatives/A_robust", {}, "as_printed"),
    ("B: Hardened", "results/alt_B_hardened.json", "cad/alternatives/B_hardened", HARD, "with_fillet"),
    ("C: Lean (3 gears)", "results/alt_C_lean.json", "cad/alternatives/C_lean", {}, "as_printed"),
    ("Rev 4 (new design)", "results/rev4_layout.json", "cad/alternatives/rev4", REV4, "with_fillet"),
    ("Rev 5 (current)", "results/rev5_layout.json", "cad/alternatives/rev5", REV5, "with_fillet"),
]
BENCH = {1: 0.9029, 2: 0.9890, 3: 0.9993}


def coverage(g):
    bed = Bed(24.0, 0.08); rr = np.hypot(bed.X, bed.Y)
    out = {f"cov_{T}": round(bed.coverage(pin_paths(g, T))[0], 4) for T in (1, 2, 3)}
    c, cov = bed.coverage(pin_paths(g, 6, 0.1), 0.4)
    bins = np.arange(0, 24.01, 0.25)
    out["cov_6t_0.8mm"] = round(c, 4)
    # worst 0.25 mm ring inside r = 23.5 mm: with a 0.8 mm stir, nothing with a closed needle hole can reach the outermost band
    out["worst_ring_0.8mm"] = round(float(min(cov[(rr >= a) & (rr < b) & bed.mask].mean() for a, b in zip(bins, bins[1:]) if b <= 23.5)), 2)
    out["evenness_cv"] = round(bed.uniformity(pin_paths(g, 3))[0], 3)
    return out


def knob_radius(g, P):
    res = resolve(g); cols = []
    for x, (c, _) in zip(g, res):
        cols.append(abs(x.pins[0][0]) if x.parent == -2 else abs(c))
    if P.get("knob_at_r") is None:
        return min(cols)
    return min(cols, key=lambda r: abs(r - P["knob_at_r"]))


def main(only=None):
    rows = []
    old = {r["design"]: r for r in json.load(open(R("results", "design_comparison.json")))["designs"]} if only else {}
    for name, dpath, cdir, P, tooth in DESIGNS:
        if only and name not in only:
            if name in old:
                rows.append(old[name])
            continue
        if not os.path.exists(R(dpath)):
            continue
        g = load(R(dpath)); res = resolve(g)
        row = {"design": name, "gears": sum(1 for x in g if x.parent != -2),
               "needles": sum(len(x.pins) for x in g), "printed_parts": 6 if any(x.parent >= 0 for x in g) else 5,
               "meshes": sum(1 for x in g if x.parent != -2)}
        row.update(coverage(g))
        # operating force at the knob for 0.1 N drag per needle (power balance)
        t = np.linspace(0, 2 * np.pi, 20001); L = 0.0
        for x, (c0, s) in zip(g, res):
            for d, b in x.pins:
                z = c0 * np.exp(1j * t) + d * np.exp(1j * ((1 + s) * t + b)); L += np.sum(np.abs(np.diff(z)))
        T = 0.1 * L / (2 * np.pi)
        rk = knob_radius(g, P)
        row["knob_radius_mm"] = round(rk, 1); row["finger_force_N_0.1N_drag"] = round(T / rk, 1)
        row["torque_Nmm_0.1N_drag"] = round(T, 1)
        env = dict(os.environ, GEAR_P=json.dumps(P), TOOTH_MODEL=tooth, BODIES=R(cdir, "bodies"))
        st = json.loads(subprocess.run([sys.executable, R("tools", "strength_check.py")], capture_output=True, text=True, env=env).stdout)["PLA"]
        row["knob_tug_break_kgf"] = st["knob_tug"]["pull_to_break_kgf"]
        row["drop_1m_hardwood_SF"] = st["drop"]["cases"]["hardwood_1.0m"]["SF_min"]
        row["drop_1m_stone_SF"] = st["drop"]["cases"]["stone/tile_1.0m"]["SF_min"]
        row["post_neck_SF"] = st["needle_side_knock"]["SF_post_neck"]
        row["fatigue_SF"] = st["use_1000_turns"]["SF_fatigue"]
        # CAD-derived: interference, size, layer check, slicer
        bl = R(cdir, "build_log.json")
        if os.path.exists(bl):
            row["interferences"] = json.load(open(bl))["interference"]["count"]
        bodies = R(cdir, "bodies")
        if os.path.isdir(bodies):
            import trimesh
            ms = [trimesh.load(os.path.join(bodies, f)) for f in sorted(os.listdir(bodies)) if f.endswith(".stl")]
            hi = max(m.bounds[1][2] for m in ms)
            row["height_mm"] = round(float(hi), 1)
            from wall_profile import min_wall
            row["min_housing_wall_mm"] = min_wall(trimesh.load(os.path.join(bodies, "Housing.stl")))
            tc = subprocess.run([sys.executable, R("tools", "tolerance_check.py"), bodies, "0.2", "0.15", "0.25"],
                                capture_output=True, text=True, env=env)
            tj = json.loads(tc.stdout[tc.stdout.find("{"):])
            row["layer_check_pass"] = tj["pass"]; row["min_air_after_print_error_mm"] = tj["min_after_print_error"]
        stl = R(cdir, "spirographic_wdt_51mm.stl")
        if os.path.exists(stl):
            mf = subprocess.run([sys.executable, R("tools", "mfg_check.py"), stl, "/dev/null"], capture_output=True, text=True, env=env)
            sl = json.loads(mf.stdout[mf.stdout.find("{"):])["slicer_ender3v3se_pla_0p2"]
            row["print_time"] = sl.get("estimated_time"); row["filament_g"] = float(sl.get("filament_g") or 0)
        rows.append(row); print(json.dumps(row), flush=True)
    json.dump({"benchmark_published": BENCH, "designs": rows}, open(R("results", "design_comparison.json"), "w"), indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[a.index("--only") + 1:] if "--only" in a else None)
