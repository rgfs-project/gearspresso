"""Hand-calculation strength check of Gearspresso's load paths (engineering estimates).

Loads follow the real geometry (dimensions from build_cad.P and the final design); material
values are conservative FDM numbers. These are estimates to rank failure points, not FEA:
treat any safety factor (SF) under ~2 as "test this on a real print".

usage: python strength_check.py [out.json]
"""
import json, math, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from build_cad import P

MAT = {   # FDM, 100 % walls in the loaded region; Z = across layers (weakest)
    "PLA":  {"xy": 50.0, "z": 20.0, "fatigue": 12.0, "rho": 1.24},
    "PETG": {"xy": 45.0, "z": 28.0, "fatigue": 12.0, "rho": 1.27},
}
VOL = {"Gear1_12T": 908, "Gear2_12T": 908, "Gear3_14T": 1352, "Gear4_20T": 3483,
       "Carrier": 3619, "Housing": 13939}                       # mm^3, original layout (revision 1)
if os.environ.get("BODIES"):                                    # measure the design actually being checked
    import glob, trimesh
    VOL = {os.path.basename(f)[:-4]: trimesh.load(f).volume for f in glob.glob(os.path.join(os.environ["BODIES"], "*.stl"))}
CHILD = [k for k in VOL if k.startswith("Gear4")]               # the child gear, held only by its mesh with gear 2
RING_GEARS = [int(k.split("_")[1][:-1]) for k in VOL if k.startswith("Gear") and k not in CHILD]   # the three ring meshes
STEEL_E, NEEDLE_D, NEEDLE_FREE, NEEDLE_YIELD = 193e3, 0.4, 16.0, 900.0   # MPa, mm, mm, MPa
FACE_HALF = P["face"] / 2           # each helix half of the herringbone
LEWIS_Y = {12: 0.27, 14: 0.29, 15: 0.30, 16: 0.31, 17: 0.315, 18: 0.32, 20: 0.33}   # 25 deg form factors (approx.)
HELIX = math.radians(P["helix"])
TEETH_IN_CONTACT = 1.4


def area_circle(r): return math.pi * r * r
def z_section(D, d=0.0): return math.pi * (D ** 4 - d ** 4) / (32 * D)    # bending modulus, mm^3


FEA = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "fea_tooth.json")))
# peak root stress per (N per mm of face), from the 2D FEA of the 12T tooth (the weakest)
ROOT_COEF = {
    "as_printed": FEA["cases"]["0.2 mm root radius (what a 0.4 mm nozzle leaves)"]["peak_MPa_per_N_per_mm"],
    "with_fillet": FEA["cases"]["0.3 mm designed root fillet"]["peak_MPa_per_N_per_mm"],
}
TOOTH_MODEL = os.environ.get("TOOTH_MODEL", "as_printed")


def tooth_stress(F_t, b=None):
    """Peak root stress for a tangential tooth load F_t (N) shared by TEETH_IN_CONTACT teeth
    over face b (mm), using the FEA coefficient (tip loading, conservative)."""
    b = P["face"] if b is None else b
    return ROOT_COEF[TOOTH_MODEL] * F_t / (b * TEETH_IN_CONTACT)


def chevron_axial_capacity(n, sigma):
    """Axial force a herringbone mesh holds before the tooth root reaches sigma.
    Axial load splits over the two halves; each half's tangential component cancels the
    other's, but bends its teeth: F_t = (F_ax/2)/tan(helix) on each half (face b/2)."""
    F_t_per_half = sigma * FACE_HALF * TEETH_IN_CONTACT / ROOT_COEF[TOOTH_MODEL]
    return F_t_per_half * 2 * math.tan(HELIX)


def run(matname):
    m = MAT[matname]
    out = {"material": matname}
    axle_A = area_circle(P["axle_r"])
    axle_cap = m["z"] * axle_A                                    # tension across layers
    knob_A = area_circle(P["bar_w"] / 2 + 0.2)
    knob_cap = m["z"] * knob_A
    chev = {n: chevron_axial_capacity(n, m["xy"]) for n in set(LEWIS_Y) | set(RING_GEARS)}
    # ---- 1. tug on the knob: carrier lifts 0.85 mm, then 4 axle heads catch their gears;
    #         gears 1-3 hold on the ring, gear 4 on gear 2. Worst case: half the pull on one axle.
    ring_chevrons = sum(chev[n] for n in RING_GEARS)   # the three gears that mesh the ring
    first = min(("axle shaft in tension (2.5 mm pin, across layers)", 2 * axle_cap),
                ("knob-to-web joint", knob_cap),
                ("herringbone teeth of the 3 ring gears", ring_chevrons),
                key=lambda x: x[1])
    out["knob_tug"] = {
        "axle_capacity_N_each": round(axle_cap, 1),
        "knob_joint_capacity_N": round(knob_cap, 1),
        "ring_gear_chevrons_capacity_N": round(ring_chevrons, 1),
        "first_to_fail": first[0], "pull_to_break_N": round(first[1]),
        "pull_to_break_kgf": round(first[1] / 9.81, 1),
        "SF_firm_finger_pull_50N": round(first[1] / 50, 1),
    }
    # ---- 2. drop onto a hard floor: half-sine impact, peak a = pi*v/(2*t)
    moving_g = sum(v for k, v in VOL.items() if k != "Housing") * m["rho"] / 1000
    child_g = sum(VOL[k] for k in CHILD) * m["rho"] / 1000
    total_g = sum(VOL.values()) * m["rho"] / 1000
    drops = {}
    for floor, t_ms in (("hardwood", 1.0), ("stone/tile", 0.4)):
        for h in (0.5, 1.0):
            v = math.sqrt(2 * 9.81 * h)
            a = math.pi * v / (2 * t_ms / 1000)
            F_moving = moving_g / 1000 * a
            # path 1: the 3 ring-gear chevrons hold the whole moving assembly
            # path 2: the child gear's own inertia goes through its single herringbone mesh with gear 2
            sf_ring = ring_chevrons / F_moving
            sf_child = chev[min(RING_GEARS)] / (child_g / 1000 * a) if child_g else float("inf")
            drops[f"{floor}_{h}m"] = {"peak_g": round(a / 9.81), "inertial_load_moving_parts_N": round(F_moving),
                                      "SF_ring_chevrons": round(sf_ring, 2),
                                      "SF_child_gear_mesh": round(sf_child, 2) if child_g else None,
                                      "SF_min": round(min(sf_ring, sf_child), 2),
                                      "first_to_fail": "ring-gear chevrons" if sf_ring <= sf_child else "child gear's mesh with gear 2"}
    out["drop"] = {"moving_mass_g": round(moving_g, 1), "child_gear_mass_g": round(child_g, 1), "total_mass_g": round(total_g, 1),
                   "mass_note": "solid-model masses (100 % fill); a 15 % infill print weighs less, so these loads are conservative",
                   "cases": drops,
                   "needle_buckling_N": round(math.pi ** 2 * STEEL_E * math.pi * NEEDLE_D ** 4 / 64 / (2 * NEEDLE_FREE) ** 2, 2)}
    # ---- 3. normal use: coffee drag, 1000 spins
    drag_per_needle = 0.3                                          # N, generous for 18 g of grounds
    carrier_torque = int(os.environ.get("NEEDLES", "14")) * drag_per_needle * 15.0                   # N*mm (mean lever ~15 mm)
    tooth_force = carrier_torque / 26.0 / 3                         # at the ring, 3 ring gears share
    tooth_stress_ = tooth_stress(tooth_force)
    cycles_per_tooth_1000 = 1000 * 52 / 12                          # 12T gear tooth meets the ring 4.3x/turn
    sliding_m = 1000 * (52 / 12) * 2 * math.pi * P["axle_r"] / 1000
    k_wear = 1e-4                                                  # mm^3/(N*m), PLA on PLA (pessimistic)
    bore_wear_um = k_wear * 1.0 * sliding_m / (2 * math.pi * (P["axle_r"] + P["axle_clear"]) * 12.0) * 1000
    out["use_1000_turns"] = {
        "tooth_load_N": round(tooth_force, 2), "tooth_bending_MPa": round(tooth_stress_, 2),
        "fatigue_limit_MPa": m["fatigue"], "SF_fatigue": round(m["fatigue"] / tooth_stress_, 1),
        "load_cycles_per_tooth": round(cycles_per_tooth_1000),
        "axle_sliding_distance_m": round(sliding_m, 1), "axle_bore_wear_um": round(bore_wear_um, 3),
    }
    # ---- 4. forcing a jammed mechanism with the knob (0.25 N*m: hard finger push on the dimple)
    T = 250.0
    jam_tooth_F = T / 26.0 / 3
    out["jam_forced"] = {"tooth_bending_MPa": round(tooth_stress(jam_tooth_F), 1),
                         "SF": round(m["xy"] / tooth_stress(jam_tooth_F), 1)}
    # ---- 5. side knock on a needle: the needle yields first; what does that do to its post?
    F_yield = NEEDLE_YIELD * z_section(NEEDLE_D) / NEEDLE_FREE
    neck_D = 2 * P["post_r"] if P.get("post_offset_neck") else 2 * (P["spigot_in"] - P["body_gap"] - 23.0)
    neck_M = F_yield * (NEEDLE_FREE + P["spigot_h"])
    neck_sigma = neck_M / z_section(neck_D, P["needle_hole_d"])
    out["needle_side_knock"] = {"needle_yields_at_N": round(F_yield, 2),
                                "post_neck_diameter_mm": round(neck_D, 2),
                                "post_neck_stress_MPa": round(neck_sigma, 1),
                                "SF_post_neck": round(m["z"] / neck_sigma, 1)}
    # ---- 6. Hertz contact at the pitch point (ring vs 12T, normal-use load)
    Es = 1 / (2 * (1 - 0.36 ** 2) / 3500.0)                       # PLA on PLA
    a = math.radians(25)
    r1, r2 = 6.0 * math.sin(a), 26.0 * math.sin(a)                 # internal mesh: curvatures subtract
    rho = 1 / (1 / r1 - 1 / r2)
    Fn = tooth_force / math.cos(a)
    out["contact_hertz"] = {"normal_load_N": round(Fn, 2),
                            "peak_contact_MPa": round(math.sqrt(Fn * Es / (math.pi * P["face"] * rho)), 1),
                            "note": "PLA compressive strength ~60 MPa"}
    # ---- 7. needles in the coffee: drag is the unknown, so sweep it
    EI = STEEL_E * math.pi * NEEDLE_D ** 4 / 64
    lever = NEEDLE_FREE - 6.0                 # drag acts on the immersed ~12 mm: resultant ~10 mm from the root
    rows = []
    for F in (0.05, 0.1, 0.2, 0.3):
        a_ = lever
        defl = F * a_ ** 2 * (3 * NEEDLE_FREE - a_) / (6 * EI)
        rows.append({"drag_N_per_needle": F, "tip_deflection_mm": round(defl, 2),
                     "root_stress_MPa": round(F * lever / z_section(NEEDLE_D), 0)})
    out["needles_in_coffee"] = {"sweep": rows, "yield_MPa_assumed": NEEDLE_YIELD,
                                "drag_before_permanent_bend_N": round(NEEDLE_YIELD * z_section(NEEDLE_D) / lever, 2)}
    # ---- 8. operating torque and finger force: power balance T*omega = sum(F_i * v_i)
    kin = json.load(open(os.environ.get("KINEMATICS") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results", "kinematics.json")))
    lever_sum = kin["total_needle_path_mm_per_turn"] / (2 * math.pi)        # sum of v_i/omega, mm
    rows = []
    for F in (0.05, 0.1, 0.2):
        T = F * lever_sum                                              # N*mm
        rows.append({"drag_N_per_needle": F, "torque_Nmm": round(T, 1),
                     "finger_force_N_at_knob_r5": round(T / 5.1, 1), "finger_force_N_at_r20": round(T / 20.0, 1)})
    out["operating_torque"] = {"sum_of_needle_levers_mm": round(lever_sum, 0), "sweep": rows}
    # ---- 9. axle as a plain bearing: radial load and PV
    Fr = tooth_force * 2                         # mesh force on a ring gear reacts on its axle (2 flanks worst)
    p_bear = Fr / (2 * P["axle_r"] * 12.0)
    v_slide = 52 / 12 * 2 * math.pi * P["axle_r"] / 1000 * 1.0      # m/s at 1 carrier turn per s
    out["axle_bearing"] = {"radial_load_N": round(Fr, 2), "pressure_MPa": round(p_bear, 3),
                           "sliding_speed_m_s": round(v_slide, 3), "PV_MPa_m_s": round(p_bear * v_slide, 4),
                           "note": "PLA-on-PLA dry PV limit ~0.05-0.1 MPa*m/s"}
    out["tooth_model"] = TOOTH_MODEL + f" (FEA root coefficient {ROOT_COEF[TOOTH_MODEL]} MPa per N/mm)"
    return out


if __name__ == "__main__":
    res = {k: run(k) for k in MAT}
    print(json.dumps(res, indent=1))
    if len(sys.argv) > 1:
        json.dump(res, open(sys.argv[1], "w"), indent=1)
