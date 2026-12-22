"""Check each tolerance variant of the main design (revision 6) against the printer it targets. 
usage: python variants_check.py            (check all)
       python variants_check.py tight      (print that variant's GEAR_P)
"""
import json, os, subprocess, sys
HARD = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "results", "rev6_params.json")))
V = {
 "tight": (dict(HARD, backlash=0.15, addendum=1.0, dedendum=1.3, axle_clear=0.45, body_gap=0.4, web_gap=1.0, floor_gap=0.6, spigot_gap=0.4), "../cad/variants/tight", (0.10, 0.15), "well-tuned printer (+-0.10 mm XY, 0.15 mm raw elephant's foot)"),
 "standard": (HARD, "../cad", (0.15, 0.25), "budget printer, Ender 3 V3 SE class (+-0.15 mm XY, 0.25 mm raw elephant's foot)"),
 "loose": (dict(HARD, backlash=0.27, addendum=0.85, dedendum=1.45, body_inset=1.45, axle_clear=0.75, body_gap=0.6, web_gap=1.2,
                relief_gear=0.7, relief_housing=0.5, relief_post=0.45, relief_axle=0.7, floor_gap=0.95, spigot_gap=0.5), "../cad/variants/loose", (0.20, 0.30), "sloppy or over-extruding printer (+-0.20 mm XY, 0.30 mm raw elephant's foot)"),
}


def main():
    out = {}
    for name, (P, d, (xy, ef), target) in V.items():
        env = dict(os.environ, GEAR_P=json.dumps(P))
        row = {"for": target, "params": P, "backlash": P.get("backlash", 0.22), "axle_clear": P.get("axle_clear", 0.6), "body_gap": P.get("body_gap", 0.5)}
        # raw elephant's foot = no compensation; the recommended 0.15 mm compensation leaves ef - 0.15 (min 0.05)
        for label, (x, e) in (("own_printer", (xy, max(0.05, ef - 0.15))), ("own_printer_no_ef_comp", (xy, ef)), ("budget_printer", (0.15, 0.25))):
            tc = subprocess.run([sys.executable, "tolerance_check.py", d + "/bodies", "0.2", str(x), str(e)], capture_output=True, text=True, env=env)
            tj = json.loads(tc.stdout[tc.stdout.find("{"):])
            row[f"layer_check_{label}"] = {"pass": tj["pass"], "min_air_mm": tj["min_after_print_error"], "min_gap_mm": tj["min_gap_any_layer"],
                                          "vertical_air_layers": tj["min_vertical_air_layers"]}
        mf = subprocess.run([sys.executable, "mfg_check.py", d + "/spirographic_wdt_51mm.stl", "/dev/null"], capture_output=True, text=True, env=env)
        mj = json.loads(mf.stdout[mf.stdout.find("{"):])
        row["printable_tip_lost_mm_12T"] = mj["gears"]["12T"]["tip_lost_mm"]
        row["contact_ratio_12T_ring_printed"] = mj["contact_ratio"]["12T-ring as printed"]
        row["slicer"] = mj["slicer_ender3v3se_pla_0p2"]
        out[name] = row
        print(name, json.dumps({k: v for k, v in row.items() if k != "params"}), flush=True)
    json.dump(out, open("../results/rev6/variants.json", "w"), indent=1)


if __name__ == "__main__":
    if len(sys.argv) > 1:                     # print one variant's parameters, for build_cad.py
        print(json.dumps(V[sys.argv[1]][0]))
    else:
        main()
