"""Kinematics and coverage simulation for a planetary (spirographic) WDT tool.

Mechanism model: a fixed internal ring gear (Nr teeth, module m) and a carrier
that the user turns. Each planet meshes the ring only and turns on its own
carrier axle, so for carrier angle t the planet spins (world frame) by
t * (1 - Nr / Np): every needle traces a hypotrochoid.

Coverage is measured on a raster of the coffee bed: a pixel is "stirred" when a
needle path passes within `stir_r` of it (same idea as commercial tools'
published sims, whose stir dot is ~3.1 % of the bed diameter).
"""
from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage

M = 1.0          # gear module, mm
NR = 52          # ring teeth -> ring pitch radius 26 mm


@dataclass
class Planet:
    np_: int                 # teeth
    alpha: float             # ring gear: axle angle on carrier; child: angle of centre around parent
    pins: list = field(default_factory=list)   # [(d mm, beta rad)] in gear frame
    parent: int = -1         # -1 = meshes the ring; else index of the gear it meshes (external)

    @property
    def rp(self):
        return M * self.np_ / 2


def resolve(gears):
    """Centre (complex, carrier frame) and spin-per-carrier-turn (world) of every gear."""
    out = []
    for g in gears:
        if g.parent == -2:
            # carrier post: a needle fixed to the carrier (traces a circle)
            out.append((0j, 0.0)); continue
        if g.parent < 0:
            # axle angle snapped to the ring's tooth-space grid so the gear meshes as printed
            a = round(g.alpha / (2 * math.pi / NR)) * (2 * math.pi / NR)
            c = M * (NR - g.np_) / 2 * np.exp(1j * a)
            s = -NR / g.np_                       # spin relative to carrier
        else:
            pc, ps = out[g.parent]
            pg = gears[g.parent]
            c = pc + M * (pg.np_ + g.np_) / 2 * np.exp(1j * g.alpha)
            s = -(ps) * pg.np_ / g.np_
        out.append((c, s))
    return [(c, s) for c, s in out]


def ratios(gears):
    return [1 + s for _, s in resolve(gears)]


def pin_paths(planets, turns, step_mm=0.2):
    """Return list of (N,2) arrays, one per needle, for `turns` carrier turns."""
    out = []
    for g, (c0, s) in zip(planets, resolve(planets)):
        r = 1 + s
        for d, beta in g.pins:
            vmax = abs(c0) + d * abs(r)
            n = int(math.ceil(turns * 2 * math.pi * vmax / step_mm)) + 2
            t = np.linspace(0, turns * 2 * math.pi, n)
            z = c0 * np.exp(1j * t) + d * np.exp(1j * (r * t + beta))
            out.append(np.c_[z.real, z.imag])
    return out


class Bed:
    def __init__(self, radius=24.0, px=0.12, stir_frac=0.0314):
        self.R = radius
        self.px = px
        self.stir_r = stir_frac * 2 * radius / 2      # stir dot radius
        n = int(math.ceil(2 * radius / px)) + 1
        self.n = n
        ax = (np.arange(n) - (n - 1) / 2) * px
        X, Y = np.meshgrid(ax, ax)
        self.mask = X ** 2 + Y ** 2 <= radius ** 2
        self.X, self.Y = X, Y

    def _idx(self, pts):
        ij = np.round(pts / self.px + (self.n - 1) / 2).astype(int)
        ok = (ij >= 0).all(1) & (ij < self.n).all(1)
        return ij[ok]

    def coverage(self, paths, stir_r=None):
        stir_r = self.stir_r if stir_r is None else stir_r
        hit = np.zeros((self.n, self.n), bool)
        for P in paths:
            ij = self._idx(P)
            hit[ij[:, 1], ij[:, 0]] = True
        dist = ndimage.distance_transform_edt(~hit) * self.px
        cov = dist <= stir_r
        return cov[self.mask].mean(), cov

    def density(self, paths, sigma=None):
        """Path length per unit area (passes x width), blurred by the stir radius."""
        sigma = self.stir_r if sigma is None else sigma
        acc = np.zeros((self.n, self.n))
        for P in paths:
            seg = np.linalg.norm(np.diff(P, axis=0), axis=1)
            ij = self._idx(P[:-1])
            np.add.at(acc, (ij[:, 1], ij[:, 0]), seg[: len(ij)])
        acc = ndimage.gaussian_filter(acc, sigma / self.px)
        return acc

    def uniformity(self, paths, r_eval=None):
        """Coefficient of variation of stirring density inside r_eval (lower = more even)."""
        r_eval = self.R - 1.0 if r_eval is None else r_eval
        dens = self.density(paths, sigma=1.5)
        m = (self.X ** 2 + self.Y ** 2) <= r_eval ** 2
        v = dens[m]
        rr = np.hypot(self.X, self.Y)
        rim = dens[(rr > r_eval - 2.0) & m].mean() / v.mean()
        centre = dens[rr < 4.0].mean() / v.mean()
        return v.std() / v.mean(), rim, centre


# --- mechanical feasibility --------------------------------------------------
AXLE_R = 1.25         # axle shaft radius (2.5 mm shaft)
CSK_R = 3.35          # countersink radius at the bed: cone head r=2.5 + 0.6 normal (0.85 horizontal) clearance
_P = json.loads(os.environ.get("GEAR_P") or "{}")
WALL = float(_P.get("hole_wall", 0.6))      # plastic around every needle hole: 0.6 up to revision 6, 1.0 from revision 7
HOLE_WALL = WALL + 0.4       # needle hole radius (0.4) + 0.6 mm wall (1.5 lines), to the full gear body
HOLE_WALL_MIN = WALL + 0.4   # needle hole radius + 0.6 mm (1.5 lines): to the countersink at the bed (it narrows
                      # upward at 45 deg) and to a ring gear's body where the spigot zone trims it
BODY_INSET = 1.4      # planet body below the teeth = Rp - 1.4 (clears basket lip)
PIN_SPACING = 2.4     # min distance between two needles on one planet
PLANET_GAP = 1.0      # min gap between tip circles of neighbouring planets


POST_R = 1.5          # carrier post radius (holds one needle)
POST_BODY_MAX_R = 25.0 - POST_R - 0.5   # farthest post centre: clears the ring tooth tips
# Funnel-style spigot that drops into the basket (51 mm basket -> 50.6 mm spigot OD, 0.9 wall):
# everything that turns must stay inside it below the teeth.
SPIGOT_IN = 24.5
BODY_MAX_R = SPIGOT_IN - 0.4  # (= spigot_gap in build_cad) farthest any moving body may reach for z < 3 mm (spigot zone);
                              # above it bodies flare back out at 45 deg (see build_cad.py)
NEEDLE_MAX_R = SPIGOT_IN - 0.6  # the needle itself (0.4 mm) must clear the spigot wall by 0.4
PIN_RMAX = 23.7       # needles must stay this far inside the basket wall
# Revision 6: the outermost carrier needle leans outwards, so its hole keeps a 0.6 mm wall inside the
# spigot (mouth at r = 23.1) while the needle still reaches the rim. Layouts store its radius
# RIM_REF_Z below the hole mouth; anything stored beyond RIM_MOUTH_R is a leaning needle.
RIM_MOUTH_R = BODY_MAX_R - HOLE_WALL_MIN      # 23.1
RIM_REF_Z = 6.5
RIM_R = float(_P.get("rim_r", 23.3))            # reach of the leaning needle RIM_REF_Z below its hole mouth
RIM_LEAN_DEG = math.degrees(math.atan((RIM_R - RIM_MOUTH_R) / RIM_REF_Z))   # 1.76 deg


def needle_radius_at(d, z):
    """Radius of a carrier needle z mm below its hole mouth (only the rim needle leans)."""
    return d if d <= RIM_MOUTH_R + 1e-6 else RIM_MOUTH_R + (d - RIM_MOUTH_R) * z / RIM_REF_Z


def post_radii(d, depth=13.5):
    """Radii (inner, outer) of the 3 mm wide body around a carrier needle. A leaning hole drifts inwards going up, so
    its body is stretched along the radius until the wall holds over the whole depth of the hole."""
    out = min(d, RIM_MOUTH_R if d > RIM_MOUTH_R + 1e-6 else d, POST_BODY_MAX_R)
    return min(out, needle_radius_at(d, -depth) + POST_R - HOLE_WALL) if d > RIM_MOUTH_R + 1e-6 else out, out


def post_ends(d, b):
    """The two end points (inner, outer) of the 3 mm wide body around a carrier needle at radius d, angle b."""
    return [r * complex(math.cos(b), math.sin(b)) for r in post_radii(d)]


def seg_dist(c, a, b):
    """Distance from the point c to the segment a-b (complex numbers)."""
    v = b - a; L = abs(v) ** 2
    t = 0.0 if L < 1e-12 else min(1.0, max(0.0, ((c - a) * v.conjugate()).real / L))
    return abs(c - a - t * v)


def d_limits(p: Planet):
    if p.parent == -2:
        # the post body stays at <= POST_BODY_MAX_R (clears the ring tooth tips at 25.1 by >= 0.6); the hole
        # mouth may sit up to 0.1 mm further out inside it, and the rim needle leans out from there
        return 0.0, RIM_R
    hi = p.rp - BODY_INSET - HOLE_WALL
    if p.parent == -1:
        # inside the spigot zone a ring gear's body is trimmed to BODY_MAX_R - c; the needle hole needs
        # its wall there too, or it opens into a groove on the side of the gear (revisions 1-4a did this)
        hi = min(hi, BODY_MAX_R - M * (NR - p.np_) / 2 - HOLE_WALL_MIN)
    return CSK_R + HOLE_WALL_MIN, hi


RING_TIP = M * NR / 2 - M     # internal tip radius of the ring


def feasible(planets, verbose=False, carrier=True):
    for p in planets:
        lo, hi = d_limits(p)
        for d, _ in p.pins:
            if not lo - 1e-9 <= d <= hi + 1e-9:
                if verbose: print("pin radius out of range", p.np_, d, lo, hi)
                return False
        pts = [d * np.exp(1j * b) for d, b in p.pins]
        for i in range(len(pts)):
            for j in range(i):
                if abs(pts[i] - pts[j]) < PIN_SPACING:
                    if verbose: print("pins too close")
                    return False
    if not carrier:
        return True
    res = resolve(planets)
    for p, (c, _) in zip(planets, res):
        if p.parent != -2:
            for d, _ in p.pins:   # the needle itself must clear the spigot wall
                if abs(c) + d > NEEDLE_MAX_R + 1e-9:
                    if verbose: print("needle outside spigot")
                    return False
                if d + HOLE_WALL > p.rp - BODY_INSET + 1e-9 or d + HOLE_WALL_MIN > BODY_MAX_R - abs(c) + 1e-9:
                    if verbose: print("needle hole breaks out of the trimmed gear body", p.np_, d)
                    return False
    ends = [post_ends(*p.pins[0]) for p in planets if p.parent == -2 and p.pins]   # post bodies
    posts = [e[1] for e in ends]
    for q0, q in ends:
        for g, (cg, _) in zip(planets, res):
            if g.parent != -2 and seg_dist(cg, q0, q) < g.rp + M + POST_R + 0.6:
                if verbose: print("post hits gear")
                return False
    for i in range(len(posts)):
        for j in range(i):
            # both are carrier, so they may touch (build_cad joins neighbours into a fin): only the holes need spacing
            if min(abs(posts[i] - posts[j]), abs(ends[i][0] - ends[j][0])) < PIN_SPACING:
                if verbose: print("carrier needles too close")
                return False
    for i, (a, (ca, _)) in enumerate(zip(planets, res)):
        if a.parent == -2:
            continue
        if a.parent >= 0 and abs(ca) + a.rp + M > RING_TIP - PLANET_GAP:
            if verbose: print("child hits ring", i)
            return False
        for j in range(i):
            b, cb = planets[j], res[j][0]
            if b.parent == -2:
                continue
            if a.parent == j or b.parent == i:
                continue
            if abs(ca - cb) < a.rp + b.rp + 2 * M + PLANET_GAP:
                if verbose: print("gears collide", i, j)
                return False
    # carrier is centred only by gears meshing the ring: they must surround it
    ang = sorted(p.alpha % (2 * math.pi) for p in planets if p.parent < 0)
    if len(ang) < 3:
        if verbose: print("need >= 3 ring gears")
        return False
    gaps = [b - a for a, b in zip(ang, ang[1:])] + [ang[0] + 2 * math.pi - ang[-1]]
    if max(gaps) > math.pi * 0.8:
        if verbose: print("ring gears bunched on one side")
        return False
    return True


def evaluate(planets, bed, turns=(1, 2, 3, 4)):
    res = {}
    for T in turns:
        paths = pin_paths(planets, T)
        res[T] = bed.coverage(paths)[0]
    paths = pin_paths(planets, 3)
    res["cv3"], res["rim3"], res["centre3"] = bed.uniformity(paths)
    return res
