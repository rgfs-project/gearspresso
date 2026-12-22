"""Kinematic simulation of the final design over many operating cycles.

Outputs (results/kinematics.json + docs/engineering/kin_*.png):
  * rotational speeds of every part (relative to the carrier and to the basket)
  * needle speeds through the coffee (mean / max, reversals)
  * exact pattern repeat period
  * coverage vs turns (0-10), time-to-first-stir map ("dead zones"), pass-count map
  * needle-needle minimum distance over the full repeat period
  * per-needle trajectory small multiples and a 105-turn overlay

usage: python kinematics.py [design.json]
"""
import json, math, os, sys
from fractions import Fraction
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy import ndimage

sys.path.insert(0, os.path.dirname(__file__))
from wdtsim import Planet, Bed, pin_paths, resolve, NR

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.abspath(os.environ.get("RESULTS_DIR", os.path.join(ROOT, "results")))
OUT = os.path.abspath(os.environ.get("FIG_DIR", os.path.join(ROOT, "docs", "engineering")))
TURN_RATE = 1.0          # carrier turns per second for the speed figures (a brisk hand speed)


def needles(gears):
    out = []
    for gi, (g, (c0, s)) in enumerate(zip(gears, resolve(gears))):
        for k, (d, b) in enumerate(g.pins):
            lab = f"carrier {1 + sum(x.parent == -2 for x in gears[:gi])}" if g.parent == -2 else f"G{gi + 1}.{k + 1}"
            out.append(dict(label=lab, part=gi, c0=c0, r=1 + s, d=d, b=b, post=g.parent == -2))
    return out


def pos(n, t):
    return n["c0"] * np.exp(1j * t) + n["d"] * np.exp(1j * (n["r"] * t + n["b"]))


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "results", "gearspresso_final.json")
    d = json.load(open(path))
    gears = [Planet(g["np"], g["alpha"], [tuple(p) for p in g["pins"]], g["parent"]) for g in d["gears"]]
    res = resolve(gears)
    out = {}
    # ---- speeds
    sp = []
    for i, (g, (c, s)) in enumerate(zip(gears, res)):
        if g.parent == -2: continue
        sp.append({"part": f"Gear {i + 1} ({g.np_}T)", "meshes": "ring" if g.parent == -1 else f"gear {g.parent + 1}",
                   "spin_vs_carrier": round(s, 4), "spin_vs_basket": round(1 + s, 4),
                   "rpm_at_1_turn_per_s": round(60 * TURN_RATE * (1 + s), 1),
                   "mesh_frequency_hz_at_1_turn_per_s": round(abs(s) * g.np_ * TURN_RATE, 1)})
    sp.append({"part": "Carrier + its needles", "spin_vs_basket": 1.0, "rpm_at_1_turn_per_s": 60.0 * TURN_RATE})
    out["speeds"] = sp
    # ---- repeat period
    fr = [Fraction(NR, g.np_) for g in gears if g.parent != -2]
    period = int(np.lcm.reduce([f.denominator for f in fr]))
    out["pattern_repeat_turns"] = period
    # ---- needle speeds
    N = needles(gears)
    t = np.linspace(0, 2 * np.pi, 20001)
    nv = []
    for n in N:
        z = pos(n, t)
        v = np.abs(np.gradient(z, t)) * 2 * np.pi * TURN_RATE          # mm/s
        dirn = np.angle(np.gradient(z, t))
        turns = np.abs(np.diff(np.unwrap(dirn)))
        L = float(np.sum(np.abs(np.diff(z))))
        nv.append({"needle": n["label"], "path_mm_per_turn": round(L, 1), "mean_mm_s": round(float(v.mean()), 1),
                   "max_mm_s": round(float(v.max()), 1), "min_mm_s": round(float(v.min()), 1),
                   "radius_range_mm": [round(float(np.abs(z).min()), 2), round(float(np.abs(z).max()), 2)]})
    out["needle_speeds_at_1_turn_per_s"] = nv
    out["total_needle_path_mm_per_turn"] = round(sum(x["path_mm_per_turn"] for x in nv), 0)
    # ---- needle-needle minimum distance over the full period
    T = np.linspace(0, 2 * np.pi * period, period * 8000)
    Pm = np.array([pos(n, T) for n in N])
    best = (1e9, None)
    for i in range(len(N)):
        for j in range(i):
            if N[i]["part"] == N[j]["part"] or (N[i]["post"] and N[j]["post"]): continue   # same rigid body
            dd = np.abs(Pm[i] - Pm[j]).min()
            if dd < best[0]: best = (float(dd), (N[i]["label"], N[j]["label"]))
    out["needle_min_distance_mm"] = {"value": round(best[0], 2), "pair": best[1], "over_turns": period}
    del Pm
    # ---- coverage vs turns, dead zones, pass counts
    bed = Bed(radius=24.0, px=0.08)
    turns = np.round(np.arange(0.25, 10.01, 0.25), 2)
    cov_rel, cov_phys = [], []
    for k in turns:
        P = pin_paths(gears, k)
        cov_rel.append(bed.coverage(P)[0]); cov_phys.append(bed.coverage(P, 0.9)[0])
    out["coverage_vs_turns"] = {"turns": turns.tolist(), "relative_dot": [round(x, 4) for x in cov_rel],
                                "physical_1.8mm_dot": [round(x, 4) for x in cov_phys]}
    # time to first stir per pixel (in turns), resolution 0.05 turn
    first = np.full(bed.mask.shape, np.inf)
    hit = np.zeros(bed.mask.shape, bool)
    step = 0.05
    for k in np.arange(step, 6 + 1e-9, step):
        P = pin_paths(gears, k)
        _, cov = bed.coverage(P)
        newly = cov & ~hit
        first[newly] = k; hit |= cov
    out["dead_zones"] = {
        "never_stirred_after_3_turns_mm2": round(float((~hit_at(gears, bed, 3) & bed.mask).sum() * bed.px ** 2), 2),
        "never_stirred_after_6_turns_mm2": round(float((np.isinf(first) & bed.mask).sum() * bed.px ** 2), 2),
        "turns_until_95pct_area_stirred": float(np.percentile(first[bed.mask & np.isfinite(first)], 95)),
        "last_spot_stirred_at_turn": float(first[bed.mask & np.isfinite(first)].max()),
    }
    # pass count after 3 turns: distinct needle passes over each pixel ~ path length density / dot width
    # path length (mm) deposited in each pixel, summed over a stir-radius disk, divided by the
    # mean chord of that disk (pi*r/2) = how many times a needle crossed the spot
    acc = np.zeros(bed.mask.shape)
    for Pt in pin_paths(gears, 3, 0.05):
        seg = np.linalg.norm(np.diff(Pt, axis=0), axis=1)
        ij = np.round(Pt[:-1] / bed.px + (bed.n - 1) / 2).astype(int)
        ok = (ij >= 0).all(1) & (ij < bed.n).all(1)
        np.add.at(acc, (ij[ok, 1], ij[ok, 0]), seg[ok])
    rr = int(round(bed.stir_r / bed.px))
    yy, xx = np.mgrid[-rr:rr + 1, -rr:rr + 1]
    disk = (xx ** 2 + yy ** 2 <= rr ** 2).astype(float)
    passes = ndimage.convolve(acc, disk, mode="constant") / (math.pi * bed.stir_r / 2)
    out["passes_after_3_turns"] = {"median": round(float(np.median(passes[bed.mask])), 1),
                                   "p5": round(float(np.percentile(passes[bed.mask], 5)), 1),
                                   "p95": round(float(np.percentile(passes[bed.mask], 95)), 1)}
    json.dump(out, open(os.path.join(RES, "kinematics.json"), "w"), indent=1)
    figures(gears, N, bed, first, turns, cov_rel, cov_phys, period, passes)
    print(json.dumps({k: v for k, v in out.items() if k not in ("needle_speeds_at_1_turn_per_s", "coverage_vs_turns")}, indent=1))


def hit_at(gears, bed, k):
    return bed.coverage(pin_paths(gears, k))[1]


def figures(gears, N, bed, first, turns, cov_rel, cov_phys, period, passes):
    ext = [-bed.R, bed.R, -bed.R, bed.R]
    th = np.linspace(0, 2 * np.pi, 400)
    # coverage vs turns
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(turns, np.array(cov_rel) * 100, "-o", ms=3, label="Gearspresso (relative 3.1 % dot)")
    ax.plot(turns, np.array(cov_phys) * 100, "-", label="Gearspresso (1.8 mm dot)")
    ax.plot([1, 2, 3, 4], [90.29, 98.90, 99.93, 100], "s--", color="gray", label="commercial benchmark (published)")
    ax.set_xlabel("carrier turns"); ax.set_ylabel("bed stirred (%)"); ax.set_ylim(40, 100.5); ax.grid(alpha=.3)
    ax.legend(loc="lower right"); fig.tight_layout(); fig.savefig(f"{OUT}/kin_coverage_vs_turns.png", dpi=110); plt.close(fig)
    # time to first stir
    fig, axs = plt.subplots(1, 2, figsize=(11, 5))
    vmax = math.ceil(float(first[bed.mask & np.isfinite(first)].max()))
    im = axs[0].imshow(np.where(bed.mask & np.isfinite(first), first, np.nan), origin="lower", extent=ext,
                       cmap="viridis", vmin=0, vmax=vmax)
    never = bed.mask & ~np.isfinite(first)
    if never.any():
        axs[0].imshow(np.where(never, 1.0, np.nan), origin="lower", extent=ext, cmap="autumn", vmin=0, vmax=1)
    axs[0].plot(bed.R * np.cos(th), bed.R * np.sin(th), "k", lw=1.5); axs[0].set_axis_off()
    axs[0].set_title(f"Turns until each spot is first stirred\n(dark = early, yellow = late; never stirred would be red)")
    fig.colorbar(im, ax=axs[0], fraction=0.046, label="turns")
    im = axs[1].imshow(np.where(bed.mask, passes, np.nan), origin="lower", extent=ext, cmap="magma", vmin=0)
    axs[1].plot(bed.R * np.cos(th), bed.R * np.sin(th), "k", lw=1.5); axs[1].set_axis_off()
    axs[1].set_title("Needle passes over each spot in 3 turns")
    fig.colorbar(im, ax=axs[1], fraction=0.046, label="passes")
    fig.tight_layout(); fig.savefig(f"{OUT}/kin_dead_zones.png", dpi=110); plt.close(fig)
    # per-needle trajectories, 3 turns, coloured by time
    cols = 5; rows = math.ceil(len(N) / cols)
    fig, axs = plt.subplots(rows, cols, figsize=(3 * cols, 3 * rows))
    t = np.linspace(0, 6 * np.pi, 6000)
    for ax, n in zip(axs.flat, N):
        z = pos(n, t)
        ax.scatter(z.real, z.imag, c=t, s=0.6, cmap="plasma")
        ax.plot(bed.R * np.cos(th), bed.R * np.sin(th), "k", lw=1)
        ax.set_aspect("equal"); ax.set_axis_off(); ax.set_title(f"{n['label']}  ({'circle' if n['post'] else f'{n['r']:+.2f}x'})", fontsize=9)
    for ax in list(axs.flat)[len(N):]: ax.set_axis_off()
    fig.suptitle("Every needle's path over 3 turns (colour = time)"); fig.tight_layout()
    fig.savefig(f"{OUT}/kin_needle_paths.png", dpi=100); plt.close(fig)
    # full repeat period overlay
    fig, ax = plt.subplots(figsize=(6, 6))
    t = np.linspace(0, 2 * np.pi * period, period * 3000)
    for k, n in enumerate(N):
        z = pos(n, t); ax.plot(z.real, z.imag, lw=0.08, color=plt.cm.tab20(k % 20))
    ax.plot(bed.R * np.cos(th), bed.R * np.sin(th), "k", lw=1.5); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_title(f"All needle paths over one full repeat period ({period} turns)")
    fig.tight_layout(); fig.savefig(f"{OUT}/kin_full_period.png", dpi=120); plt.close(fig)


if __name__ == "__main__":
    main()
