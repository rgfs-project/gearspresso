"""How many carrier turns, and how much needle travel, does a layout need to finish the bed?

For each layout: share of the bed stirred (one pass) and cross-stirred (two passes at least 30 deg
apart) against carrier turns, the needle travel that took, and coverage at several depths (from revision 6 on the
rim needle leans outwards, so its radius depends on depth).

usage: python efficiency.py out.json figure.png label=layout.json [label=layout.json ...]
"""
import json, sys
import numpy as np
from fastsim import needles, sim, cv_of
from report import load
from wdtsim import RIM_REF_Z, Planet

TURNS = np.round(np.arange(0.1, 6.001, 0.1), 2)


def at_depth(gears, z, mouth):
    r = lambda d: d if d <= mouth + 1e-6 else mouth + (d - mouth) * z / RIM_REF_Z       # each layout has its own rim hole mouth
    return [Planet(g.np_, g.alpha, [(r(d), b) for d, b in g.pins] if g.parent == -2 else list(g.pins), g.parent) for g in gears]


def first(curve, target):
    k = np.nonzero(curve >= target)[0]
    if not len(k): return None
    k = k[0]
    if k == 0: return float(TURNS[0])
    a, b = curve[k - 1], curve[k]
    return round(float(TURNS[k - 1] + (target - a) / (b - a) * (TURNS[k] - TURNS[k - 1])), 2)


def study(path, px=0.1):
    g = load(path)
    o, L, _, _ = sim(g, TURNS, px=px, step=0.25, density=True)
    acc = sim(g, (3.0,), px=0.4, step=0.25, density=True)[3]
    per = L[9]                                          # travel in one turn, mm
    out = {"needles": int(len(needles(g))), "travel_mm_per_turn": round(float(per)),
           "torque_Nmm_at_0.1N": round(float(per) / (2 * np.pi) * 0.1, 1),
           "stirred": {str(t): round(float(o[int(round(t * 10)) - 1, 0]), 4) for t in (0.5, 1, 1.5, 2, 3, 4)},
           "cross_stirred": {str(t): round(float(o[int(round(t * 10)) - 1, 1]), 3) for t in (0.5, 1, 1.5, 2, 3, 4)},
           "best_stirred": round(float(o[-1, 0]), 4)}
    for name, col, targets in (("stirred", 0, (0.95, 0.985, 0.99, 0.999)), ("cross_stirred", 1, (0.5, 0.6, 0.75))):
        for q in targets:
            t = first(o[:, col], q)
            out[f"turns_to_{100 * q:g}pct_{name}"] = t
            out[f"travel_m_to_{100 * q:g}pct_{name}"] = None if t is None else round(t * per / 1000, 2)
    out["stirred_by_stir_width_1_2_3_turns"] = {
        f"{2 * sr:.1f}": [round(float(x), 4) for x in sim(g, (1, 2, 3), px=px, step=0.2, sr=sr)[0][:, 0]] for sr in (0.4, 0.5, 0.6, 0.9)}
    if json.load(open(path)).get("rim_lean_deg"):       # the rim needle leans from revision 6 on
        out["stirred_1_turn_by_depth_mm"] = {str(z): round(float(sim(at_depth(g, z, json.load(open(path)).get("rim_mouth_r", 23.1)), (1.0,), px=px, step=0.25)[0][0, 0]), 4) for z in (0, 4, 8, 12, 16)}
    cv, rim, centre = cv_of(acc)
    out["evenness_3_turns"] = {"cv": round(float(cv), 3), "rim_over_mean": round(float(rim), 2), "centre_over_mean": round(float(centre), 2)}
    return out, o


if __name__ == "__main__":
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    res, curves = {}, {}
    for a in sys.argv[3:]:
        lab, p = a.split("=", 1); res[lab], curves[lab] = study(p)
        r = res[lab]
        print(f"{lab:10s} needles {r['needles']} travel/turn {r['travel_mm_per_turn']} stirred {r['stirred']} cross {r['cross_stirred']}"
              f" | 99%: {r['turns_to_99pct_stirred']} turns {r['travel_m_to_99pct_stirred']} m | X75: {r['turns_to_75pct_cross_stirred']} turns"
              f" {r['travel_m_to_75pct_cross_stirred']} m | cv {r['evenness_3_turns']} | 0.8 mm {r['stirred_by_stir_width_1_2_3_turns']['0.8']} depth {r.get('stirred_1_turn_by_depth_mm')}", flush=True)
    json.dump(res, open(sys.argv[1], "w"), indent=1)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    cols = ["#9a9a9a", "#4b7fb5", "#c4511d", "#3d8b57"]
    for (lab, o), c in zip(curves.items(), cols[-len(curves):] if len(curves) <= 3 else cols):
        per = res[lab]["travel_mm_per_turn"] / 1000
        ax[0].plot(TURNS, 100 * o[:, 0], color=c, lw=2, label=lab)
        ax[1].plot(TURNS * per, 100 * o[:, 0], color=c, lw=2, label=lab)
    ax[0].plot([1, 2, 3, 4], [90.29, 98.90, 99.93, 100], "s", color="k", ms=4, label="benchmark (published)")
    ax[0].set_xlabel("carrier turns"); ax[1].set_xlabel("needle travel through the coffee (m)")
    ax[0].set_xlim(0, 4); ax[1].set_xlim(0, 8)
    for a in ax: a.set_ylim(60, 101); a.set_ylabel("bed stirred (%)"); a.grid(alpha=.3); a.legend(loc="lower right")
    fig.tight_layout(); fig.savefig(sys.argv[2], dpi=110)
