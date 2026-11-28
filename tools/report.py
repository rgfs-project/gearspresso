"""Coverage report for a design: numbers + benchmark-style coverage panels + density map + paths.

usage: python report.py design.json out_prefix
"""
import json, math, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from wdtsim import Planet, Bed, pin_paths, resolve, feasible, NR

BENCH = {1: 0.9029, 2: 0.9890, 3: 0.9993, 4: 1.0}   # measured from a commercial tool's published sim


def load(path):
    d = json.load(open(path))
    return [Planet(g["np"], g["alpha"], [tuple(p) for p in g["pins"]], g["parent"]) for g in d["gears"]]


def turns_to(gears, bed, target, stir_r=None, tmax=8.0):
    lo, hi = 0.0, tmax
    for _ in range(12):
        mid = (lo + hi) / 2
        if bed.coverage(pin_paths(gears, mid), stir_r)[0] >= target: hi = mid
        else: lo = mid
    return hi


def analyse(gears):
    bed = Bed(radius=24.0, px=0.08)
    out = {"needles": sum(len(g.pins) for g in gears), "gears": len(gears), "feasible": feasible(gears)}
    out["ratios"] = [round(1 + s, 3) for _, s in resolve(gears)]
    for label, sr in (("relative", bed.stir_r), ("physical_1.8mm", 0.9)):
        cov = {T: bed.coverage(pin_paths(gears, T), sr)[0] for T in (0.5, 1, 1.5, 2, 3, 4)}
        out[label] = {"coverage": {str(k): round(v, 4) for k, v in cov.items()},
                      "turns_to_99": round(turns_to(gears, bed, 0.99, sr), 2),
                      "turns_to_99.9": round(turns_to(gears, bed, 0.999, sr), 2)}
    cv, rim, centre = bed.uniformity(pin_paths(gears, 3))
    out["uniformity_3turns"] = {"cv": round(cv, 3), "rim_over_mean": round(rim, 3), "centre_over_mean": round(centre, 3)}
    return out, bed


def panels(gears, bed, prefix):
    fig, axs = plt.subplots(1, 4, figsize=(16, 4.4))
    th = np.linspace(0, 2 * math.pi, 400)
    for ax, T in zip(axs, (1, 2, 3, 4)):
        c, cov = bed.coverage(pin_paths(gears, T))
        img = np.where(bed.mask, np.where(cov, 0.62, 1.0), 1.0)
        ext = bed.R + bed.px / 2
        ax.imshow(img, cmap="gray", vmin=0, vmax=1, extent=[-ext, ext, -ext, ext], origin="lower")
        ax.plot(bed.R * np.cos(th), bed.R * np.sin(th), "k", lw=2.5)
        for g, (c0, _) in zip(gears, resolve(gears)):
            ax.add_patch(plt.Circle((c0.real, c0.imag), g.rp, fill=False, lw=0.8, color="k"))
            for d, b in g.pins:
                z = c0 + d * np.exp(1j * b)
                ax.plot(z.real, z.imag, "ko", ms=4)
        orb = BENCH.get(T)
        ax.set_title(f"{T} turn{'s' if T > 1 else ''}: {100*c:.1f}%" + (f"   (benchmark {100*orb:.1f}%)" if orb else ""),
                     fontsize=12)
        ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(prefix + "_coverage.png", dpi=110)
    plt.close(fig)


def density(gears, bed, prefix):
    dens = bed.density(pin_paths(gears, 3), sigma=1.5)
    dens = np.where(bed.mask, dens / dens[bed.mask].mean(), np.nan)
    fig, axs = plt.subplots(1, 2, figsize=(11, 5))
    ext = bed.R
    im = axs[0].imshow(dens, cmap="magma", vmin=0, vmax=2.5, extent=[-ext, ext, -ext, ext], origin="lower")
    axs[0].set_title("Stirring density after 3 turns (1.0 = mean)")
    axs[0].set_axis_off(); fig.colorbar(im, ax=axs[0], fraction=0.046)
    rr = np.hypot(bed.X, bed.Y)
    bins = np.linspace(0, bed.R, 25)
    prof = [np.nanmean(dens[(rr >= a) & (rr < b)]) for a, b in zip(bins, bins[1:])]
    axs[1].plot((bins[1:] + bins[:-1]) / 2, prof, "o-")
    axs[1].axhline(1, color="k", lw=0.8)
    axs[1].set_ylim(0, 2.5); axs[1].set_xlabel("radius in basket (mm)"); axs[1].set_ylabel("relative density")
    axs[1].set_title("Radial evenness (flat = level bed, no rim build-up)")
    fig.tight_layout(); fig.savefig(prefix + "_density.png", dpi=110); plt.close(fig)


def paths(gears, prefix):
    fig, ax = plt.subplots(figsize=(6, 6))
    cols = plt.cm.tab20(np.linspace(0, 1, 20))
    for k, P in enumerate(pin_paths(gears, 1)):
        ax.plot(P[:, 0], P[:, 1], lw=0.7, color=cols[k % 20])
    th = np.linspace(0, 2 * math.pi, 400)
    ax.plot(24 * np.cos(th), 24 * np.sin(th), "k", lw=2)
    ax.set_aspect("equal"); ax.set_axis_off(); ax.set_title("Needle paths, 1 carrier turn")
    fig.tight_layout(); fig.savefig(prefix + "_paths.png", dpi=110); plt.close(fig)


if __name__ == "__main__":
    gears = load(sys.argv[1])
    out, bed = analyse(gears)
    print(json.dumps(out, indent=1))
    json.dump(out, open(sys.argv[2] + "_metrics.json", "w"), indent=1)
    panels(gears, bed, sys.argv[2]); density(gears, bed, sys.argv[2]); paths(gears, sys.argv[2])
