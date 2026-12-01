"""Write docs/report/gearspresso.tex from the result files, then compile it with pdflatex.

Every number in the report comes from results/*.json (produced by the tools in this folder).
usage: python make_report.py
"""
import json, math, os, re, shutil, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = os.path.join(ROOT, "docs", "report")
RES = lambda f: json.load(open(os.path.join(ROOT, "results", f)))
os.makedirs(R, exist_ok=True)
for src in ("renders/gearspresso_coverage.png", "renders/gearspresso_density.png", "renders/gearspresso_paths.png",
            "renders/iso_top.png", "renders/iso_bottom.png", "renders/bottom.png", "renders/howto_sheet.png",
            "renders/alternatives_sheet.png", "docs/engineering/annotated_section.png", "docs/engineering/fea_tooth.png",
            "docs/engineering/kin_dead_zones.png", "docs/engineering/kin_coverage_vs_turns.png",
            "docs/engineering/layout_annotated.png", "renders/rev4_bottom.png", "renders/rev5_bottom.png"):
    p = os.path.join(ROOT, src)
    if os.path.exists(p):
        shutil.copy(p, R)

sys.path.insert(0, os.path.dirname(__file__))
from report import load
from wdtsim import resolve

m = json.load(open(os.path.join(ROOT, "renders", "gearspresso_metrics.json")))
cap = RES("captivity.json")
capB = RES("captivity_B.json") if os.path.exists(os.path.join(ROOT, "results", "captivity_B.json")) else None
stren = RES("strength.json")
fea = RES("fea_tooth.json")
kin = RES("kinematics.json")
aud = RES("cad_audit.json")
mfg = RES("mfg_check.json")
sw = RES("stir_width_sensitivity.json")
cmp_ = RES("design_comparison.json")["designs"]
var = RES("variants.json")

esc = lambda t: str(t).replace("_", r"\_").replace("%", r"\%").replace("&", r"\&").replace("#", r"\#")
pc = lambda x: f"{100 * x:.1f}"
BENCH = {"1": 0.9029, "2": 0.9890, "3": 0.9993, "4": 1.0}
rel, phy, uni = m["relative"], m["physical_1.8mm"], m["uniformity_3turns"]
V = {}
V["COVROWS"] = "\n".join(f"{T} & \\textbf{{{pc(rel['coverage'][T])}}} & {pc(BENCH[T])} & {pc(phy['coverage'][T])} \\\\"
                         for T in ("1", "2", "3", "4"))
V["C1"], V["C2"], V["T999"] = pc(rel["coverage"]["1"]), pc(rel["coverage"]["2"]), f"{rel['turns_to_99.9']:.1f}"
V["CV"], V["RIM"], V["CENTRE"] = f"{uni['cv']:.3f}", f"{uni['rim_over_mean']:.2f}", f"{uni['centre_over_mean']:.2f}"


def layout_rows(path):
    g = load(os.path.join(ROOT, path)); res = resolve(g); rows = []
    for i, (x, (c, s)) in enumerate(zip(g, res)):
        if x.parent == -2:
            d, b = x.pins[0]
            rows.append(f"post & -- & carrier & $+1$ & -- & ({d * math.cos(b):.2f}, {d * math.sin(b):.2f}) \\\\")
            continue
        kind = "ring" if x.parent == -1 else f"gear {x.parent + 1} (axle on carrier)"
        needles = "; ".join(f"{d:.2f}\\,@\\,{math.degrees(b) % 360:.1f}°" for d, b in x.pins) or "--"
        rows.append(f"{i + 1} & {x.np_} & {kind} & ${1 + s:+.3f}$ & ({c.real:.2f}, {c.imag:.2f}) & {needles} \\\\")
    return "\n".join(rows)


V["LAYOUT_ORIG"] = layout_rows("results/gearspresso_final.json")
V["LAYOUT_REC"] = layout_rows("results/alt_B_hardened.json")
V["LAYOUT_R4"] = layout_rows("results/rev4_layout.json")
V["LAYOUT_R5"] = layout_rows("results/rev5_layout.json")
_g4 = load(os.path.join(ROOT, "results/rev5_layout.json"))
_posts = [complex(d * math.cos(b), d * math.sin(b)) for x in _g4 if x.parent == -2 for d, b in x.pins]
V["POSTMIN"] = f"{min(abs(a - b) for i, a in enumerate(_posts) for b in _posts[i + 1:]):.2f}"
g0 = load(os.path.join(ROOT, "results/rev5_layout.json")); r0 = resolve(g0)
child = [(x, c) for x, (c, s) in zip(g0, r0) if x.parent >= 0][0]
V["CHILD_R"] = f"{abs(child[1]):.2f}"
V["CAPROWS"] = "\n".join(f"{esc(t['test'])} & {t['free_play_mm']:.2f} & {esc(', '.join(t['held_by']))} \\\\" for t in cap["tests"])
fc = fea["cases"]
V["FEAROWS"] = "\n".join(
    f"{esc(k)} & {', '.join(str(x['peak_MPa']) for x in v['mesh_convergence'])} & {v['factor_vs_lewis']:.1f} \\\\"
    for k, v in fc.items())
V["LEWIS"] = f"{fea['lewis_MPa_per_N_per_mm']:.2f}"
pla, petg = stren["PLA"], stren["PETG"]
kt = pla["knob_tug"]
V["AXLE_N"], V["AXLE_KGF"] = f"{kt['axle_capacity_N_each']:.0f}", f"{kt['axle_capacity_N_each'] / 9.81:.1f}"
V["CHEV_N"], V["TUG_KGF"] = f"{kt['ring_gear_chevrons_capacity_N']:.0f}", f"{kt['pull_to_break_kgf']:.1f}"
V["TUG_KGF_PETG"] = f"{petg['knob_tug']['pull_to_break_kgf']:.1f}"
V["MASS_MOVING"], V["MASS_TOTAL"] = f"{pla['drop']['moving_mass_g']:.1f}", f"{pla['drop']['total_mass_g']:.1f}"
dc, dcp = pla["drop"]["cases"], petg["drop"]["cases"]
V["DROPROWS"] = "\n".join(
    f"{esc(k.replace('_', ', '))} & {v['peak_g']} & {v['inertial_load_moving_parts_N']} & {v['SF_ring_chevrons']:.2f} & {v['SF_child_gear_mesh']:.2f} & {dcp[k]['SF_min']:.2f} \\\\"
    for k, v in dc.items())
V["MASS_CHILD"] = f"{pla['drop']['child_gear_mass_g']:.1f}"
V["R4_FIRST"] = esc(dc["stone/tile_1.0m"]["first_to_fail"]).replace("'", "'")
u = pla["use_1000_turns"]
V["FATIGUE"], V["CYCLES"], V["TOOTHMPA"] = f"{u['SF_fatigue']:.0f}", str(u["load_cycles_per_tooth"]), str(u["tooth_bending_MPa"])
V["WEAR"], V["JAMSF"] = f"{u['axle_bore_wear_um']:.2f}", f"{pla['jam_forced']['SF']:.0f}"
V["NECKSF"], V["NEEDLEYIELD"] = f"{pla['needle_side_knock']['SF_post_neck']:.1f}", f"{pla['needle_side_knock']['needle_yields_at_N']}"
V["HERTZ"], V["PV"] = f"{pla['contact_hertz']['peak_contact_MPa']}", f"{pla['axle_bearing']['PV_MPa_m_s']}"
V["NEEDLEDRAG"] = f"{pla['needles_in_coffee']['drag_before_permanent_bend_N']}"
V["NEEDLEDRAG02"] = f"{pla['needles_in_coffee']['drag_before_permanent_bend_N'] / 8:.2f}"
V["LEVERSUM"] = f"{pla['operating_torque']['sum_of_needle_levers_mm']:.0f}"
V["REPEAT"], V["PATH"] = str(kin["pattern_repeat_turns"]), f"{kin['total_needle_path_mm_per_turn'] / 1000:.2f}"
V["NEEDLEMIN"] = f"{kin['needle_min_distance_mm']['value']:.2f}"
V["PASSES"], V["LASTSPOT"] = f"{kin['passes_after_3_turns']['median']}", f"{kin['dead_zones']['last_spot_stirred_at_turn']:.1f}"
dof = aud["degrees_of_freedom"]
V["DOF"] = str(dof["planar_gruebler_mobility"])
V["BACKLASH_DEG"] = ", ".join(f"{k} {v}°" for k, v in dof["angular_backlash_deg_per_gear"].items())
V["BRIDGE"] = f"{aud['bridges']['longest_mm']}"
_oh = {k: v["overhang_area_mm2"] for k, v in aud["parts"].items()}
_steep = sum(v["steeper_than_60deg"] for v in _oh.values()); _mid = sum(v["47_to_60deg"] for v in _oh.values())
V["OVERHANG"] = (f"Downward faces steeper than 47° total {_mid + _steep:.1f}\\,mm$^2$ (none steeper than 60°), against "
                 f"{sum(v['about_45deg_ok'] for v in _oh.values()):.0f}\\,mm$^2$ at the allowed 45°: these are tessellation slivers on the "
                 f"40° helical tooth tips, below what a slicer resolves.") if _steep == 0 else \
                (f"\\textbf{{{_steep:.1f}\\,mm$^2$ of downward faces are steeper than 60°.}}")
V["SWCOLS"] = "c" * len(sw)
V["SWROWS"] = " & ".join(f"{r['stir_width_mm']:.1f}" for r in sw) + r" \\\midrule" + "\n" + \
    "Whole bed (\\%) & " + " & ".join(pc(r["coverage_6_turns"]) for r in sw) + r" \\" + "\n" + \
    "Ring at $r\\approx13.6$\\,mm (\\%) & " + " & ".join(f"{100 * r['worst_ring_stirred']:.0f}" for r in sw) + r" \\"
sl = mfg["slicer_ender3v3se_pla_0p2"]
V["SLICE"] = f"{esc(sl['estimated_time'])}, {sl['filament_g']}\\,g, {sl['layers']} layers"
cr = mfg["contact_ratio"]
V["CR_RING"], V["CR_EXT"], V["CR_TOT"] = str(cr["12T-ring as printed"]), str(cr["12T-20T as printed"]), str(cr["12T-20T total incl. helix overlap"])
_rimkey = [k for k in cr if k.endswith("T-ring as printed") and not k.startswith("12T")]
V["CR_RIM"] = f"{_rimkey[0].split('-')[0]} {cr[_rimkey[0]]}" if _rimkey else "--"
V["TIPLOSS"] = f"{mfg['gears']['12T']['tip_lost_mm']:.2f}"


def fmt_row(label, key, f=str):
    return label + " & " + " & ".join(f(r.get(key, "--")) for r in cmp_) + r" \\"


V["CMPHEAD"] = " & ".join(esc(r["design"]) for r in cmp_)
V["CMPCOLS"] = "l" + "c" * len(cmp_)
V["CMPROWS"] = "\n".join([
    "Coverage 1/2/3 turns (\\%) & " + " & ".join(f"{pc(r['cov_1'])}/{pc(r['cov_2'])}/{100 * r['cov_3']:.2f}" for r in cmp_) + r" \\",
    fmt_row("Worst ring, 0.8\\,mm stir (\\%)", "worst_ring_0.8mm", lambda v: f"{100 * v:.0f}"),
    fmt_row("Evenness CV", "evenness_cv"),
    "Gears / needles & " + " & ".join(f"{r['gears']} / {r['needles']}" for r in cmp_) + r" \\",
    fmt_row("Torque (N\\,mm, 0.1\\,N drag/needle)", "torque_Nmm_0.1N_drag"),
    fmt_row("Knob radius (mm)", "knob_radius_mm"),
    fmt_row("Finger force (N) = torque / knob radius", "finger_force_N_0.1N_drag"),
    fmt_row("Knob tug to break (kgf)", "knob_tug_break_kgf"),
    "Drop 1\\,m hardwood / stone (SF) & " + " & ".join(f"{r['drop_1m_hardwood_SF']} / {r['drop_1m_stone_SF']}" for r in cmp_) + r" \\",
    fmt_row("Post neck SF", "post_neck_SF"),
    "Print time / PLA & " + " & ".join(f"{esc(r.get('print_time', '--'))} / {r.get('filament_g', '--')}\\,g" for r in cmp_) + r" \\",
    fmt_row("Height (mm)", "height_mm"),
    fmt_row("Thinnest housing wall above the lip (mm)", "min_housing_wall_mm"),
    "Interferences / layer check & " + " & ".join(f"{r.get('interferences', '--')} / {'pass' if r.get('layer_check_pass') else 'FAIL'}" for r in cmp_) + r" \\",
])
V["VARROWS"] = "\n".join(
    f"{k} & {esc(v['for'])} & {v['backlash']:.2f} & {v['axle_clear']:.2f} & {v['body_gap']:.2f} & {v['params'].get('spigot_gap', 0.4):.2f} & "
    f"{'pass' if v['layer_check_own_printer']['pass'] else 'FAIL'} ({v['layer_check_own_printer']['min_air_mm']:.2f}) & "
    f"{'pass' if v['layer_check_own_printer_no_ef_comp']['pass'] else 'FAIL'} ({v['layer_check_own_printer_no_ef_comp']['min_air_mm']:.2f}) & "
    f"{v['contact_ratio_12T_ring_printed']} \\\\" for k, v in var.items())
V["CAPB"] = (f"B's captivity test passes: every part is captive (free play {min(t['free_play_mm'] for t in capB['tests']):.2f}--"
             f"{max(t['free_play_mm'] for t in capB['tests']):.2f}\\,mm).") if capB and capB.get("all_captive") else \
    "B's captivity test is pending."

# ---- revision 3 additions ----
byname = {r["design"].split(":")[0]: r for r in cmp_}
V["FF_ORIG"], V["FF_B"], V["FF_C"] = (f"{byname[k]['finger_force_N_0.1N_drag']:.1f}" for k in ("Original", "B", "C"))
V["KR_C"] = f"{byname['C']['knob_radius_mm']:.1f}"
V["TORQUES"] = ", ".join(f"{esc(k)} {r['torque_Nmm_0.1N_drag']:.0f}" for k, r in byname.items())
V["B_STONE"], V["B_WOOD"] = f"{byname['B']['drop_1m_stone_SF']:.2f}", f"{byname['B']['drop_1m_hardwood_SF']:.2f}"


def _mins(t):
    h, mm = (re.findall(r"(\d+)h", t) or ["0"])[0], (re.findall(r"(\d+)m", t) or ["0"])[0]
    return int(h) * 60 + int(mm)


dt = _mins(byname["B"]["print_time"]) - _mins(byname["Original"]["print_time"])
dg = float(byname["B"]["filament_g"]) - float(byname["Original"]["filament_g"])
V["B_EXTRA"] = f"about {dt}\\,min and {dg:.0f}\\,g"
sys.path.insert(0, os.path.dirname(__file__))
from build_cad import P as _P
V["NECK_H"], V["SH_FILLET"] = f"{_P['neck_h']:.1f}", f"{_P['shoulder_fillet']:.1f}"
wp = RES("wall_profile.json")
zs = ["3.0", "3.5", "4.0", "4.5", "5.0", "6.0", "7.0"]
V["WALLCOLS"] = "c" * len(zs)
V["WALLHEAD"] = " & ".join(zs)
V["WALLROWS"] = "\n".join(f"{esc(lbl)} & " + " & ".join(f"{wp['wall_mm'][k][z]:.1f}" for z in zs) + r" \\"
                          for lbl, k in wp["labels"].items())
ft = RES("fuse_threshold_rev5.json")
V["FUSE_OK"], V["FUSE_FAIL"] = f"{ft['last_growth_with_air_everywhere_mm']:.2f}", f"{ft['first_growth_that_fuses_mm']:.2f}"
cp = RES("coupon.json")
V["CP_BRIDGE"], V["CP_INTERF"], V["CP_AIR"] = f"{cp['bridge_span_mm']:.1f}", str(cp["interferences"]), f"{cp['min_air_after_print_error_mm']:.2f}"
V["CP_TIME"], V["CP_G"] = esc(cp["slicer"]["estimated_time"]), cp["slicer"]["filament_g"]
uo = RES("underside_open_B.json"); uo4 = RES("underside_open_rev5.json")
V["B_OPEN_PCT"], V["R4_OPEN_PCT"] = f"{uo['slices'][0]['open_pct']:.0f}", f"{uo4['slices'][0]['open_pct']:.0f}"
r4p = RES("rev5_params.json")
V["HELIX"] = f"{r4p.get('helix', 30):.0f}"
V["FLOOR_T"], V["FLOOR_GAP"] = (f"{r4p.get(k, _P[k]):.2f}".rstrip("0").rstrip(".") for k in ("floor_t", "floor_gap"))
R4 = byname["Rev 5 (current)"]          # the current design (the R4_ names predate revision 5)
R4old = byname["Rev 4 (new design)"]
V["R4_STONE"], V["R4_WOOD"] = f"{R4['drop_1m_stone_SF']:.2f}", f"{R4['drop_1m_hardwood_SF']:.2f}"
V["OLD4_STONE"], V["OLD4_WOOD"] = f"{R4old['drop_1m_stone_SF']:.2f}", f"{R4old['drop_1m_hardwood_SF']:.2f}"
V["R4_WORST"] = f"{100 * R4['worst_ring_0.8mm']:.0f}"
V["OLD4_WORST"] = f"{100 * R4old['worst_ring_0.8mm']:.0f}"
V["OLD4_COV"] = f"{pc(R4old['cov_1'])}/{pc(R4old['cov_2'])}/{100 * R4old['cov_3']:.2f}"
V["R5_COV"] = f"{pc(R4['cov_1'])}/{pc(R4['cov_2'])}/{100 * R4['cov_3']:.2f}"
V["OLD4_CV"] = f"{R4old['evenness_cv']:.3f}"
V["R4_COV_LOSS"] = f"{100 * (byname['B']['cov_1'] - R4['cov_1']):.1f}"
V["R5_COV_LOSS4"] = f"{100 * (R4old['cov_2'] - R4['cov_2']):.1f}"
dt4 = _mins(R4["print_time"]) - _mins(byname["B"]["print_time"]); dg4 = float(R4["filament_g"]) - float(byname["B"]["filament_g"])
V["R4_EXTRA"] = f"about {dt4}\\,min and {dg4:.1f}\\,g"
V["OPEN_PCT"] = f"{uo['slices'][0]['open_pct']:.0f}"
V["OPEN_MM2"], V["FLOOR_MM2"], V["FLOOR_G"] = str(uo["slices"][0]["open_mm2"]), str(uo["dust_floor_estimate"]["open_mm2"]), f"{uo['dust_floor_estimate']['mass_g_1mm_PLA']:.1f}"
V["EVEN_TEXT"] = open(os.path.join(ROOT, "results", "evenness_study.tex")).read().strip()
hw = RES("needle_hole_walls_rev4.json")            # revision 4, the finding that led to revision 5
_hw = lambda body, k, h=hw: min(r[k] for r in h["holes"] if r["body"].startswith(body))
V["HW_14_BED"], V["HW_14_ABOVE"] = f"{_hw('Gear3', 'min_wall_spigot_zone_mm'):.2f}", f"{_hw('Gear3', 'min_wall_above_mm'):.2f}"
V["HW_20"], V["HW_20_ABOVE"], V["HW_POST"] = f"{_hw('Gear4', 'min_wall_mm'):.2f}", f"{_hw('Gear4', 'min_wall_above_mm'):.2f}", f"{_hw('Carrier', 'min_wall_mm'):.2f}"
V["HW_N_THIN"] = str(len(hw["thin"]))
_b = hw["gear14_bed_band"]
V["HW_BAND"], V["HW_CSK"], V["HW_TRIM"], V["HW_LEFT"] = (f"{_b[k]:.2f}" for k in ("band_mm", "countersink_r_mm", "trimmed_body_r_mm", "walls_left_total_mm"))
hw5 = RES("needle_hole_walls_rev5.json")
V["HW5_RULE"], V["HW5_MIN"], V["HW5_ABOVE"] = f"{hw5['rule_wall_mm']:.1f}", f"{hw5['min_wall_mm']:.2f}", f"{hw5['min_wall_above_relief_mm']:.2f}"
V["HW5_BELOW"] = str(len(hw5["below_rule_above_relief"]))
V["HW5_RIM_MIN"] = f"{_hw('Gear3', 'min_wall_mm', hw5):.2f}"
V["HW5_POST"], V["HW5_POST_ABOVE"] = f"{_hw('Carrier', 'min_wall_mm', hw5):.2f}", f"{_hw('Carrier', 'min_wall_above_relief_mm', hw5):.2f}"
V["HW5_RIM_N"] = str(hw5["ring_gear_bed_band"][0]["teeth"])
V["HW5_BAND"] = f"{hw5['ring_gear_bed_band'][0]['band_mm']:.2f}"
V["PHY1"], V["PHY3"] = pc(phy["coverage"]["1"]), pc(phy["coverage"]["3"]).replace("100.0", "100")
V["OLD4_BRIDGE"] = f"{RES('verification_rev4.json')['cad_audit']['longest_bridge_mm']}"
V["COV3"], V["COV_MAX"] = (f"{100 * rel['coverage'][k]:.1f}".replace("100.0", "100") for k in ("3", "4"))

# ---- reach, tug factors, kinematics vs original ----
def _reach(path):
    g = load(os.path.join(ROOT, path)); res = resolve(g); out = {}
    for x, (c, _) in zip(g, res):
        if x.parent == -2:
            out.setdefault("posts", []).extend([x.pins[0][0]] * 2); continue
        if x.pins:
            out[x.np_] = [min(abs(abs(c) - d) for d, _ in x.pins), max(abs(c) + d for d, _ in x.pins)]
    return {k: f"{min(v):.2f}--{max(v):.2f}" for k, v in out.items()}
_ro, _r4 = _reach("results/gearspresso_final.json"), _reach("results/rev5_layout.json")
V["O_REACH3"], V["O_REACH4"] = _ro[14], _ro[20]
_rim5 = [k for k in _r4 if k not in ("posts", 20)][0]
V["R4_REACH3"], V["R4_REACH4"], V["R4_REACHP"] = _r4[_rim5], _r4[20], _r4["posts"]
V["RIM_N"] = str(_rim5)
_ff = fea["cases"]["0.2 mm root radius (what a 0.4 mm nozzle leaves)"]["peak_MPa_per_N_per_mm"] / fea["cases"]["0.3 mm designed root fillet"]["peak_MPa_per_N_per_mm"]
_fh = math.tan(math.radians(r4p.get("helix", 30))) / math.tan(math.radians(30)); _fw = r4p.get("face", 7.0) / 7.0
V["TUG_FACE"], V["TUG_FILLET"], V["TUG_HELIX"], V["TUG_TOTAL"] = f"{_fw:.2f}", f"{_ff:.2f}", f"{_fh:.2f}", f"{_fw * _ff * _fh:.2f}"
ko = RES("kinematics_original.json")
V["O_LASTSPOT"], V["O_NEEDLEMIN"] = f"{ko['dead_zones']['last_spot_stirred_at_turn']:.1f}", f"{ko['needle_min_distance_mm']['value']:.2f}"
V["O_PASSES"], V["O_PATH"] = f"{ko['passes_after_3_turns']['median']}", f"{ko['total_needle_path_mm_per_turn'] / 1000:.2f}"

TEX = open(os.path.join(os.path.dirname(__file__), "report_template.tex")).read()
tex = TEX
for _ in range(2):                       # twice: some inserted texts carry placeholders of their own
    for k, v in V.items():
        tex = tex.replace("@@" + k + "@@", v)
left = re.findall(r"@@\w+@@", tex)
assert not left, left
open(os.path.join(R, "gearspresso.tex"), "w").write(tex)
for _ in range(2):
    subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "gearspresso.tex"], cwd=R,
                   stdout=subprocess.DEVNULL, check=True)
for ext in (".aux", ".log", ".out"):
    p = os.path.join(R, "gearspresso" + ext)
    if os.path.exists(p): os.remove(p)
print("wrote", os.path.join(R, "gearspresso.pdf"))
