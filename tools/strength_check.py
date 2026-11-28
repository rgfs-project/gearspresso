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
       "Carrier": 3619, "Housing": 13939}                       # mm^3, from SolidCraft measure
STEEL_E, NEEDLE_D, NEEDLE_FREE, NEEDLE_YIELD = 193e3, 0.4, 16.0, 900.0   # MPa, mm, mm, MPa
FACE_HALF = P["face"] / 2           # each helix half of the herringbone
LEWIS_Y = {12: 0.27, 14: 0.29, 20: 0.33}   # 25 deg form factors (approx.)
HELIX = math.radians(P["helix"])
TEETH_IN_CONTACT = 1.4


def area_circle(r): return math.pi * r * r
def z_section(D, d=0.0): return math.pi * (D ** 4 - d ** 4) / (32 * D)    # bending modulus, mm^3


def chevron_axial_capacity(n, sigma):
    """Axial force a herringbone mesh holds before tooth bending reaches sigma.
    Axial load splits over the two halves; each half's tangential component cancels the
    other's, but bends its teeth: F_t = (F_ax/2)/tan(helix)."""
    Y = LEWIS_Y.get(n, 0.3)
    per_half = sigma * FACE_HALF * 1.0 * Y * TEETH_IN_CONTACT     # Lewis: F_t = sigma*b*m*Y*teeth
    return per_half * 2 * math.tan(HELIX)


def run(matname):
    m = MAT[matname]
    out = {"material": matname}
    axle_A = area_circle(P["axle_r"])
    axle_cap = m["z"] * axle_A                                    # tension across layers
    knob_A = area_circle(P["bar_w"] / 2 + 0.2)
    knob_cap = m["z"] * knob_A
    chev = {n: chevron_axial_capacity(n, m["xy"]) for n in (12, 14, 20)}
    # ---- 1. tug on the knob: carrier lifts 0.85 mm, then 4 axle heads catch their gears;
    #         gears 1-3 hold on the ring, gear 4 on gear 2. Worst case: half the pull on one axle.
    ring_chevrons = chev[12] * 2 + chev[14]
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
    moving_g = sum(VOL[k] for k in ("Gear1_12T", "Gear2_12T", "Gear3_14T", "Gear4_20T", "Carrier")) * m["rho"] / 1000
    total_g = sum(VOL.values()) * m["rho"] / 1000
    drops = {}
    for floor, t_ms in (("hardwood", 1.0), ("stone/tile", 0.4)):
        for h in (0.5, 1.0):
            v = math.sqrt(2 * 9.81 * h)
            a = math.pi * v / (2 * t_ms / 1000)
            F_moving = moving_g / 1000 * a
            # retained by the 3 ring-gear chevrons (gear 4 and the carrier hang on them)
            drops[f"{floor}_{h}m"] = {"peak_g": round(a / 9.81), "inertial_load_moving_parts_N": round(F_moving),
                                      "SF_ring_chevrons": round(ring_chevrons / F_moving, 2)}
    out["drop"] = {"moving_mass_g": round(moving_g, 1), "total_mass_g": round(total_g, 1), "cases": drops,
                   "needle_buckling_N": round(math.pi ** 2 * STEEL_E * math.pi * NEEDLE_D ** 4 / 64 / (2 * NEEDLE_FREE) ** 2, 2)}
    # ---- 3. normal use: coffee drag, 1000 spins
    drag_per_needle = 0.3                                          # N, generous for 18 g of grounds
    carrier_torque = 14 * drag_per_needle * 15.0                   # N*mm (mean lever ~15 mm)
    tooth_force = carrier_torque / 26.0 / 3                         # at the ring, 3 ring gears share
    tooth_stress = tooth_force / (P["face"] * 1.0 * LEWIS_Y[12] * TEETH_IN_CONTACT)
    cycles_per_tooth_1000 = 1000 * 52 / 12                          # 12T gear tooth meets the ring 4.3x/turn
    sliding_m = 1000 * (52 / 12) * 2 * math.pi * P["axle_r"] / 1000
    k_wear = 1e-4                                                  # mm^3/(N*m), PLA on PLA (pessimistic)
    bore_wear_um = k_wear * 1.0 * sliding_m / (2 * math.pi * (P["axle_r"] + P["axle_clear"]) * 12.0) * 1000
    out["use_1000_turns"] = {
        "tooth_load_N": round(tooth_force, 2), "tooth_bending_MPa": round(tooth_stress, 2),
        "fatigue_limit_MPa": m["fatigue"], "SF_fatigue": round(m["fatigue"] / tooth_stress, 1),
        "load_cycles_per_tooth": round(cycles_per_tooth_1000),
        "axle_sliding_distance_m": round(sliding_m, 1), "axle_bore_wear_um": round(bore_wear_um, 3),
    }
    # ---- 4. forcing a jammed mechanism with the knob (0.25 N*m: hard finger push on the dimple)
    T = 250.0
    jam_tooth_F = T / 26.0 / 3
    out["jam_forced"] = {"tooth_bending_MPa": round(jam_tooth_F / (P["face"] * LEWIS_Y[12] * TEETH_IN_CONTACT), 1),
                         "SF": round(m["xy"] / (jam_tooth_F / (P["face"] * LEWIS_Y[12] * TEETH_IN_CONTACT)), 1)}
    # ---- 5. side knock on a needle: the needle yields first; what does that do to its post?
    F_yield = NEEDLE_YIELD * z_section(NEEDLE_D) / NEEDLE_FREE
    neck_D = 2 * (P["spigot_in"] - P["body_gap"] - 23.0)
    neck_M = F_yield * (NEEDLE_FREE + P["spigot_h"])
    neck_sigma = neck_M / z_section(neck_D, P["needle_hole_d"])
    out["needle_side_knock"] = {"needle_yields_at_N": round(F_yield, 2),
                                "post_neck_diameter_mm": round(neck_D, 2),
                                "post_neck_stress_MPa": round(neck_sigma, 1),
                                "SF_post_neck": round(m["z"] / neck_sigma, 1)}
    return out


if __name__ == "__main__":
    res = {k: run(k) for k in MAT}
    print(json.dumps(res, indent=1))
    if len(sys.argv) > 1:
        json.dump(res, open(sys.argv[1], "w"), indent=1)
