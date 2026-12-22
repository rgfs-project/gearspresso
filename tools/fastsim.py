"""Fast coverage simulator for the layout search (numba), same model as wdtsim.Bed.

One pass over the needle paths gives, per bed pixel, the set of directions it was stirred in
(12 bins of 15 deg, modulo 180). From that:
  * stirred:       at least one pass (the benchmark's metric)
  * cross-stirred: two passes at least 30 deg apart. Circles alone never cross anything, so this
                   keeps the search from winning on concentric grooves.
plus the evenness (CV) of the stirring density and the needle travel.
"""
import math
import numpy as np
from numba import njit
from wdtsim import resolve

NB = 12
_c = np.zeros(1 << NB, np.uint8)
for _m in range(1 << NB):
    bits = [b for b in range(NB) if _m >> b & 1]
    _c[_m] = any(3 <= (a - b) % NB <= NB - 3 for a in bits for b in bits)
CROSS = _c


def needles(gears):
    """[cx, cy, d, beta, spin-per-turn relative to the carrier] for every needle."""
    out = []
    for g, (c, s) in zip(gears, resolve(gears)):
        for d, b in g.pins:
            out.append((c.real, c.imag, d, b, s))
    return np.array(out, float).reshape(-1, 5)


@njit(cache=True, fastmath=True)
def _run(N, turns, R, px, sr, step, cross, coarse, acc):
    n = int(math.ceil(2 * R / px)) + 1
    h = (n - 1) / 2
    mask = np.zeros((n, n), np.uint16)
    out = np.zeros((len(turns), 2))
    length = np.zeros(len(turns))
    inside = 0
    for j in range(n):
        for i in range(n):
            if ((i - h) * px) ** 2 + ((j - h) * px) ** 2 <= R * R:
                inside += 1
    k = int(sr / px) + 1
    L = 0.0
    t0 = 0.0
    nc = acc.shape[0]; hc = (nc - 1) / 2
    for q in range(len(turns)):
        t1 = turns[q] * 2 * math.pi
        for a in range(N.shape[0]):
            cx, cy, d, b, s = N[a]
            r = 1 + s
            vmax = math.hypot(cx, cy) + d * abs(r)
            m = int(math.ceil((t1 - t0) * vmax / step)) + 1
            dt = (t1 - t0) / m
            for e in range(m):
                t = t0 + (e + 0.5) * dt
                ct, st = math.cos(t), math.sin(t)
                x0 = cx * ct - cy * st; y0 = cx * st + cy * ct
                f = r * t + b
                dx = d * math.cos(f); dy = d * math.sin(f)
                x = x0 + dx; y = y0 + dy
                vx = -y0 - r * dy; vy = x0 + r * dx
                sp = math.hypot(vx, vy)
                L += sp * dt
                if coarse > 0:
                    ii = int(round(x / coarse + hc)); jj = int(round(y / coarse + hc))
                    if 0 <= ii < nc and 0 <= jj < nc:
                        acc[jj, ii] += sp * dt
                ang = math.atan2(vy, vx) % math.pi
                bit = np.uint16(1 << min(int(ang / math.pi * 12), 11))
                gx = x / px + h; gy = y / px + h
                i0 = int(round(gx)); j0 = int(round(gy))
                for j in range(max(0, j0 - k), min(n, j0 + k + 1)):
                    w = (sr / px) ** 2 - (j - gy) ** 2
                    if w < 0: continue
                    for i in range(max(0, i0 - k), min(n, i0 + k + 1)):
                        if (i - gx) ** 2 <= w:
                            mask[j, i] |= bit
        t0 = t1
        c = 0; x_ = 0
        for j in range(n):
            for i in range(n):
                if mask[j, i] and ((i - h) * px) ** 2 + ((j - h) * px) ** 2 <= R * R:
                    c += 1; x_ += cross[mask[j, i]]
        out[q, 0] = c / inside; out[q, 1] = x_ / inside
        length[q] = L
    return out, length, mask


COARSE = 0.5
_n = int(2 * 26 / COARSE) + 1
_ax = (np.arange(_n) - (_n - 1) / 2) * COARSE
_rr = np.hypot(*np.meshgrid(_ax, _ax))


def cv_of(acc, r_eval=23.0):
    from scipy.ndimage import gaussian_filter
    a = gaussian_filter(acc, 1.5 / COARSE)
    v = a[_rr <= r_eval]
    return v.std() / v.mean(), a[(_rr > r_eval - 2) & (_rr <= r_eval)].mean() / v.mean(), a[_rr < 4].mean() / v.mean()


def sim(gears, turns=(1.0, 2.0), R=24.0, px=0.16, sr=0.7536, step=0.4, density=False):
    N = gears if isinstance(gears, np.ndarray) else needles(gears)
    acc = np.zeros((_n, _n))
    o, L, m = _run(N, np.array(turns, float), R, px, sr, step, CROSS, COARSE if density else 0.0, acc)
    return (o, L, m, acc) if density else (o, L, m)


if __name__ == "__main__":
    import sys, time
    from report import load
    for f in sys.argv[1:]:
        g = load(f)
        sim(g)
        t = time.time(); o, L, m, acc = sim(g, (0.5, 1, 2, 3, 4), density=True, px=0.08, step=0.25); t = time.time() - t
        r8 = sim(g, (1, 2, 3, 6), sr=0.4, px=0.08, step=0.25)[0][:, 0]
        print(f, "needles", len(needles(g)))
        print("  stirred  0.5/1/2/3/4:", np.round(o[:, 0] * 100, 2), " cross:", np.round(o[:, 1] * 100, 1))
        print("  0.8 mm stir, 1/2/3/6:", np.round(r8 * 100, 1), " travel/turn mm:", round(L[1]), " cv,rim,centre", np.round(cv_of(acc), 3))
