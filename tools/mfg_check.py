"""Manufacturing checks for a 0.4 mm nozzle: printable tooth height and contact ratio,
needle-hole press fit, and a PrusaSlicer run for print time and material.

usage: python mfg_check.py [stl] [out.json]
"""
import json, math, os, re, subprocess, sys, tempfile
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from gearprofile import _flank_pts, _inv, PA
from build_cad import P

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LINE = 0.42


def tooth_width(n, r, backlash, add, ded, m=1.0):
    """Chordal tooth thickness at radius r for an external involute tooth."""
    rp = m * n / 2; rb = rp * math.cos(PA)
    half_t = math.pi / (2 * n) - backlash / rp
    if r < rb: r = rb
    a = math.acos(rb / r)
    th = half_t + _inv(PA) - _inv(a)
    return 2 * r * math.sin(th)


def printable_tip_radius(n, backlash, add, ded):
    rp = n / 2
    rs = np.linspace(rp - ded, rp + add, 2000)
    w = np.array([tooth_width(n, r, backlash, add, ded) for r in rs])
    ok = rs[w >= LINE]
    return float(ok.max()) if len(ok) else rp


def contact_ratio_internal(n_p, n_r, ra_p, ra_r_inner, m=1.0):
    """Contact ratio of an external pinion in an internal ring (tip radii given)."""
    rbp, rbr = n_p * m / 2 * math.cos(PA), n_r * m / 2 * math.cos(PA)
    a = m * (n_r - n_p) / 2
    pb = math.pi * m * math.cos(PA)
    L = math.sqrt(ra_p ** 2 - rbp ** 2) - math.sqrt(ra_r_inner ** 2 - rbr ** 2) + a * math.sin(PA)
    return L / pb


def contact_ratio_external(n1, n2, ra1, ra2, m=1.0):
    rb1, rb2 = n1 * m / 2 * math.cos(PA), n2 * m / 2 * math.cos(PA)
    a = m * (n1 + n2) / 2
    pb = math.pi * m * math.cos(PA)
    return (math.sqrt(ra1 ** 2 - rb1 ** 2) + math.sqrt(ra2 ** 2 - rb2 ** 2) - a * math.sin(PA)) / pb


def ring_tooth_tip(backlash, add, ded):
    """Ring teeth: material between void lobes; its tip is the void's root circle (r = rr - add).
    Width there = pitch-circle gap of the void lobe evaluated at that radius."""
    rr = 26.0
    r = rr - add
    void_half = math.pi / (2 * 52) + backlash / rr
    rb = rr * math.cos(PA)
    a = math.acos(min(1, rb / r))
    th_void = void_half + _inv(PA) - _inv(a)
    return 2 * r * (math.pi / 52 - th_void)


def slice_stats(stl):
    cfg = os.path.join(os.path.dirname(__file__), "ender3v3se_pla.ini")
    out = tempfile.mktemp(suffix=".gcode")
    cmd = ["xvfb-run", "-a", "prusa-slicer", "--export-gcode", "--load", cfg, "--center", "110,110",
           "--dont-arrange", "--output", out, stl]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode != 0 or not os.path.exists(out):
        return {"error": (r.stdout + r.stderr)[-800:]}
    txt = open(out, errors="ignore").read()
    g = lambda pat: (re.search(pat, txt) or [None, None])[1]
    res = {"estimated_time": g(r"estimated printing time \(normal mode\) = (.+)"),
           "filament_g": g(r"filament used \[g\] = ([\d.]+)"),
           "filament_m": g(r"filament used \[mm\] = ([\d.]+)"),
           "layers": len(re.findall(r"\n;LAYER_CHANGE", txt)),
           "warnings": [l for l in (r.stdout + r.stderr).splitlines() if "warn" in l.lower()][:5]}
    if res["filament_m"]: res["filament_m"] = round(float(res["filament_m"]) / 1000, 2)
    os.remove(out)
    return res


if __name__ == "__main__":
    bl, add, ded = P["backlash"], P["addendum"], P["dedendum"]
    out = {"nozzle_line_mm": LINE, "gears": {}}
    tips = {}
    RIM = int(os.environ.get("RIM_N", "14"))          # teeth of the needle-carrying ring gear
    for n in sorted({12, RIM, 20}):
        rp = n / 2
        rt = printable_tip_radius(n, bl, add, ded)
        tips[n] = rt
        out["gears"][f"{n}T"] = {"design_tip_radius": rp + add, "printable_tip_radius": round(rt, 3),
                                 "tip_lost_mm": round(rp + add - rt, 3),
                                 "width_at_pitch_mm": round(tooth_width(n, rp, bl, add, ded), 3),
                                 "width_at_root_mm": round(tooth_width(n, rp - ded + 0.3, bl, add, ded), 3)}
    ring_tip_w = ring_tooth_tip(bl, add, ded)
    out["ring_tooth_tip_width_mm"] = round(ring_tip_w, 3)
    ring_inner = 26.0 - add                      # ring tips are wide enough to print in full
    out["contact_ratio"] = {
        "12T-ring design": round(contact_ratio_internal(12, 52, 6 + add, ring_inner), 2),
        "12T-ring as printed": round(contact_ratio_internal(12, 52, tips[12], ring_inner), 2),
        f"{RIM}T-ring as printed": round(contact_ratio_internal(RIM, 52, tips[RIM], ring_inner), 2),
        "12T-20T as printed": round(contact_ratio_external(12, 20, tips[12], tips[20]), 2),
        "helical_overlap_per_half": round(P["face"] / 2 * math.sin(math.radians(P["helix"])) / math.pi, 2),
        "12T-20T total incl. helix overlap": round(contact_ratio_external(12, 20, tips[12], tips[20]) + P["face"] / 2 * math.sin(math.radians(P["helix"])) / math.pi, 2),
        "note": "> 1.0 means a new tooth pair engages before the last one lets go; 1.2+ is comfortable",
    }
    if os.environ.get("TRAIN"):                       # the design's own gears: "ring teeth,...:parent,child"
        ring, ext = ([int(x) for x in t.split(",")] for t in os.environ["TRAIN"].split(":"))
        tr = {n: printable_tip_radius(n, bl, add, ded) for n in {*ring, *ext}}
        ov = P["face"] / 2 * math.sin(math.radians(P["helix"])) / math.pi
        e = contact_ratio_external(*ext, tr[ext[0]], tr[ext[1]])
        out["train"] = {**{f"{n}T-ring as printed": round(contact_ratio_internal(n, 52, tr[n], ring_inner), 2) for n in sorted(set(ring))},
                        f"{ext[0]}T-{ext[1]}T as printed": round(e, 2), f"{ext[0]}T-{ext[1]}T total incl. helix overlap": round(e + ov, 2)}
    out["needle_hole"] = {"modelled_mm": P["needle_hole_d"], "typical_printed_mm": "0.5-0.6 on a budget printer",
                          "needle_mm": 0.4, "fit": "snug push fit; CA glue optional"}
    stl = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "cad", "spirographic_wdt_51mm.stl")
    out["slicer_ender3v3se_pla_0p2"] = slice_stats(stl) if os.path.exists(stl) else {"error": "no STL"}
    print(json.dumps(out, indent=1))
    json.dump(out, open(sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "results", "mfg_check.json"), "w"), indent=1)
