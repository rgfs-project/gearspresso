"""How long do the clearances last? Wear of teeth and axles, and how much coverage a loose mechanism keeps.

usage: GEAR_P='<params>' python lifespan.py <layout.json> <strength.json> <out.json>

Estimates, not a test. Archard wear, volume = k x load x sliding distance, with all of the wear put on one side. The wear
rate k is the big unknown, so it is swept: 1e-4 and 1e-3 mm^3/(N m) stand for clean plastic on plastic, 1e-2 for grit
between the parts (one published abrasion test found 2.8e-2 for printed PETG, 1.4e-2 once coated).

Looseness is modelled the way the parts can move. From new the carrier shifts sideways by up to 0.6 mm (the largest play
captivity_check.py measures in the CAD). As the axles wear it can go further, until the dust floor touches the spigot bore at
0.75 mm. Each gear can shift on its axle by the axle gap plus whatever has worn away, and every needle is another 0.2 mm off
(bent or badly seated). The cases are spread over 4, 8, 12 and 16 mm below the hole mouths, because a rim needle leans.
"""
import json, math, sys
import numpy as np
from build_cad import P
from report import load
from search6 import loose
from fastsim import sim
from variants_check import V

CARRIER_PLAY, CARRIER_STOP, AXLE_GAP, BENT = 0.6, P["floor_gap"], P["axle_clear"], 0.2
TIP_LOST = 0.23                         # what a 0.4 mm nozzle can't print of a 12T tip (mfg_check)
USE = {"home, 2 shots a day": 2 * 2 * 365, "cafe, 200 shots a day": 200 * 2 * 365}      # carrier turns a year, 2 a shot


def skip_margin(p):
    """Axle wear before teeth could skip, with carrier and gear both pushed straight away from the ring as far as they go."""
    return round(2 * p["addendum"] - TIP_LOST - p["floor_gap"] - p["axle_clear"], 2)


def tooth_mm(k, turns, F):
    """Peak flank wear of a 12T gear, the fastest-cycling one (all of the wear put on the gear, none on the ring)."""
    half_path = 1.29 * math.pi * math.cos(math.radians(20)) / 2             # printed contact ratio 1.29, module 1
    slide = half_path ** 2 * (1 / 6 - 1 / 26)                               # mm of sliding per engagement
    area = 10 / math.cos(math.radians(40)) * 1.8                            # flank: face along the helix x active height
    return 2 * k * F * slide / 1000 * (52 / 12) * turns / area              # x2: wear peaks at tip and root


def axle_mm(k, turns, F):
    """Axle wear on its loaded side: a 1.25 mm shaft digging into a 1.85 mm bore, 12 mm long, twice the tooth load."""
    v = k * 2 * F * (52 / 12) * 2 * math.pi * 1.25 / 1000 * turns
    c = 12 * (4 / 3) * math.sqrt(2 / (1 / 1.25 - 1 / 1.85))                 # worn volume = c * depth^1.5
    return (v / c) ** (2 / 3)


if __name__ == "__main__":
    layout, strength, outp = sys.argv[1:4]
    g = load(layout); F = json.load(open(strength))["PLA"]["use_1000_turns"]["tooth_load_N"] / math.cos(math.radians(20))
    out = {"tooth_normal_load_N": round(F, 2), "turns_per_year": USE, "wear_mm": {}, "coverage": {}}
    for use, tpy in USE.items():
        for k in (1e-4, 1e-3, 1e-2):
            out["wear_mm"][f"{use}, k={k:g}"] = {f"{y}y": {"tooth": round(tooth_mm(k, tpy * y, F), 4), "axle": round(axle_mm(k, tpy * y, F), 3)}
                                                 for y in (1, 5)}
    o = sim(g, (1.0, 2.0), px=0.08, step=0.25)[0] * 100
    out["axle_wear_before_teeth_can_skip_mm"] = skip_margin(P)
    out["the_same_by_variant_mm"] = {k: skip_margin({**P, **v[0]}) for k, v in V.items()}
    out["coverage"]["perfectly centred"] = {"1_turn": round(o[0, 0], 1), "2_turns": round(o[1, 0], 1), "2_turns_cross": round(o[1, 1], 1)}
    n = 64; rng = np.random.default_rng(2026)                               # draws the layout search never saw
    err = [(np.exp(2j * math.pi * rng.random(8)), np.exp(2j * math.pi * rng.random(40))) for _ in range(n)]
    for name, wear in (("new: every part pushed to its stop", 0.0), ("0.1 mm worn off the axles", 0.1), ("0.25 mm worn off the axles", 0.25), ("0.5 mm worn off the axles", 0.5)):
        r = loose(g, min(CARRIER_PLAY + wear, CARRIER_STOP), AXLE_GAP + wear, BENT, n, px=0.1, err=err, depths=[4, 8, 12, 16]) * 100
        out["coverage"][name] = {"1_turn_mean": round(r[:, 0, 0].mean(), 1), "1_turn_worst": round(r[:, 0, 0].min(), 1),
                                 "2_turns_mean": round(r[:, 1, 0].mean(), 1), "2_turns_worst": round(r[:, 1, 0].min(), 1),
                                 "2_turns_cross": round(r[:, 1, 1].mean(), 1)}
    json.dump(out, open(outp, "w"), indent=1); print(json.dumps(out, indent=1))
