"""Revision 6 search: finish the bed in one carrier turn, with less needle travel in total.

Genome: 3 or 4 gears meshing the ring, 0 or 1 child gear, and carrier needles. Carrier needles may sit
as close as gear needles do (2.4 mm): build_cad joins neighbours into one stiff fin instead of
separate posts. The outermost one may lean outwards (RIM_SPLAY) so it reaches the rim.

objective = W1 C1 + W2 C2 + C(3 turns, 0.8 mm stir) - WCV CV - WL travel/turn [m]
            - 3 max(0, X1MIN - X1) - 3 max(0, X2MIN - X2)
  C = stirred, X = cross-stirred (two passes >= 30 deg apart) after 1 / 2 turns, see fastsim.py.
  The X floors sit above revision 5's 0.34 / 0.62: more coverage must not be bought with grooves.

usage: python search6.py needles rings children seconds seed out.json [start.json]     (env W1, W2, WCV, WL, X1MIN, X2MIN, PX, TILED)
PLAY, GEAR_PLAY, BENT [mm] score the coverage of a loose mechanism instead of the ideal one (revision 7), see loose().
"""
import json, math, os, random, sys, time
import numpy as np
import wdtsim
from wdtsim import (Planet, resolve, d_limits, M, NR, CSK_R, HOLE_WALL, HOLE_WALL_MIN, BODY_INSET, BODY_MAX_R,
                    PIN_SPACING, PLANET_GAP, POST_R, post_ends, seg_dist, NEEDLE_MAX_R, RING_TIP)
from fastsim import sim, cv_of, needles

WL = float(os.environ.get("WL", "0.15")); W1 = float(os.environ.get("W1", "6")); W2 = float(os.environ.get("W2", "1"))
WCV = float(os.environ.get("WCV", "0.5")); PX = float(os.environ.get("PX", "0.2"))
X1MIN = float(os.environ.get("X1MIN", "0.42")); X2MIN = float(os.environ.get("X2MIN", "0.72"))
RIM_R = wdtsim.RIM_R     # reach of the leaning rim needle at mid-depth (mouth at 23.1)
RING_N = range(12, 28); CHILD_N = range(14, 31)


def lim(g):
    return (0.0, RIM_R) if g.parent == -2 else d_limits(g)


def ok(gears):
    res = resolve(gears)
    G = [(g, c) for g, (c, _) in zip(gears, res) if g.parent != -2]
    for g, c in G:
        lo, hi = d_limits(g)
        pts = []
        for d, b in g.pins:
            if not lo - 1e-9 <= d <= hi + 1e-9 or abs(c) + d > NEEDLE_MAX_R + 1e-9: return False
            q = (d * math.cos(b), d * math.sin(b))
            if any(math.hypot(q[0] - p[0], q[1] - p[1]) < PIN_SPACING for p in pts): return False
            pts.append(q)
    for i, (a, ca) in enumerate(G):
        if a.parent >= 0 and abs(ca) + a.rp + M > RING_TIP - PLANET_GAP: return False
        for j in range(i):
            b, cb = G[j]
            if a.parent == j: continue
            if abs(ca - cb) < a.rp + b.rp + 2 * M + PLANET_GAP: return False
    posts = [p.pins[0] for p in gears if p.parent == -2]
    P = [(d * complex(math.cos(b), math.sin(b)), *post_ends(d, b)) for d, b in posts]
    for i, (n, q0, q) in enumerate(P):
        if posts[i][0] > RIM_R: return False
        for g, c in G:
            if seg_dist(c, q0, q) < g.rp + M + POST_R + 0.6: return False
        for j in range(i):
            if min(abs(n - P[j][0]), abs(q0 - P[j][1])) < PIN_SPACING: return False
    ang = sorted(g.alpha % (2 * math.pi) for g, _ in G if g.parent < 0)
    gaps = [b - a for a, b in zip(ang, ang[1:])] + [ang[0] + 2 * math.pi - ang[-1]]
    return max(gaps) <= math.pi * 0.8


def score(gears, px=PX, step=0.5):
    o, L, _, acc = sim(gears, (1.0, 2.0), px=px, step=step, density=True)
    r = sim(gears, (3.0,), px=px, step=step, sr=0.4)[0][0, 0]
    cv = cv_of(acc)[0]
    f = W1 * o[0, 0] + W2 * o[1, 0] + r - WCV * cv - WL * L[0] / 1000 - 3 * max(0.0, X1MIN - o[0, 1]) - 3 * max(0.0, X2MIN - o[1, 1])
    return f, dict(C1=o[0, 0], C2=o[1, 0], X1=o[0, 1], X2=o[1, 1], R3=r, cv=cv, L=L[0])


def at_depth(gears, z):
    return [Planet(g.np_, g.alpha, [(wdtsim.needle_radius_at(d, z), b) for d, b in g.pins], -2) if g.parent == -2 else g for g in gears]


PLAY = float(os.environ.get("PLAY", "0")); GEAR_PLAY = float(os.environ.get("GEAR_PLAY", "0")); BENT = float(os.environ.get("BENT", "0.2"))
NDIR = int(os.environ.get("NDIR", "6"))
_err = np.random.default_rng(6); _err = [(np.exp(2j * math.pi * _err.random(8)), np.exp(2j * math.pi * _err.random(40))) for _ in range(64)]


DEPTHS = [float(z) for z in os.environ.get("DEPTHS", "6.5").split(",")]     # mm below the hole mouths; 6.5 is where radii are stored


def loose(gears, play, gear_play, bent, dirs, px=None, err=None, depths=None):
    """[1-turn, 2-turn] stirred and cross-stirred with the carrier pushed `play` mm off centre in each of `dirs` directions, every
    gear another `gear_play` mm off its axle, and every needle `bent` mm off, all fixed relative to the carrier (as the knob
    and the needle drag push them). The cases take turns through `depths`, because a leaning needle's radius grows with depth."""
    D = [needles(at_depth(gears, z)) for z in (depths or DEPTHS)]; own = np.concatenate([[-1 if g.parent == -2 else i] * len(g.pins) for i, g in enumerate(gears)]).astype(int); out = []
    for k in range(dirs):
        G, B = (err or _err)[k]
        N = D[k % len(D)].copy(); off = play * np.exp(2j * math.pi * (k + 0.5) / dirs) + np.where(own < 0, 0, gear_play * G[own])
        N[:, 0] += off.real; N[:, 1] += off.imag
        z = N[:, 2] * np.exp(1j * N[:, 3]) + bent * B[:len(N)]; N[:, 2] = np.abs(z); N[:, 3] = np.angle(z)
        out.append(sim(N, (1.0, 2.0), px=px or PX, step=0.5)[0])
    return np.array(out)


def score_loose(gears):
    o, L, _, acc = sim(gears, (1.0, 2.0), px=PX, step=0.5, density=True); r = loose(gears, PLAY, GEAR_PLAY, BENT, NDIR); cv = cv_of(acc)[0]
    c1, w1, c2, w2 = r[:, 0, 0].mean(), r[:, 0, 0].min(), r[:, 1, 0].mean(), r[:, 1, 0].min()
    f = 6 * c1 + 2 * w1 + 3 * c2 + w2 - WCV * cv - WL * L[0] / 1000 - 3 * max(0.0, X1MIN - o[0, 1]) - 3 * max(0.0, X2MIN - o[1, 1])
    return f, dict(C1=o[0, 0], C2=o[1, 0], X1=o[0, 1], X2=o[1, 1], loose_C1=c1, loose_C1_worst=w1, loose_C2=c2, loose_C2_worst=w2, cv=cv, L=L[0])


if PLAY: score = score_loose


def copy(gears):
    return [Planet(g.np_, g.alpha, list(g.pins), g.parent) for g in gears]


def add(new, rng, p_post=0.5):
    """Put one more needle on a random gear or on the carrier."""
    if rng.random() < p_post:
        new.append(Planet(0, 0.0, [(rng.uniform(0, 1) ** 0.6 * RIM_R, rng.uniform(0, 2 * math.pi))], -2)); return True
    c = [g for g in new if g.parent != -2 and d_limits(g)[1] >= d_limits(g)[0]]
    if not c: return False
    g = rng.choice(c); lo, hi = d_limits(g)
    g.pins.append((rng.uniform(lo, hi), rng.uniform(0, 2 * math.pi)))
    return True


def random_layout(n, rings, child, rng):
    while True:
        base = rng.uniform(0, 2 * math.pi)
        g = [Planet(rng.choice(RING_N), base + i * 2 * math.pi / rings + rng.gauss(0, 0.25), []) for i in range(rings)]
        if child:
            par = rng.randrange(rings)
            g.append(Planet(rng.choice(CHILD_N), g[par].alpha + math.pi + rng.gauss(0, 0.5), [], par))
        if not ok(g): continue
        t = 0
        k = 0
        while k < n and t < 4000:
            t += 1
            c = copy(g)
            if add(c, rng) and ok(c): g = c; k += 1
        if k == n: return g


def tiled_layout(n, rings, child, rng):
    """Start with the carrier needles already tiling the outer bed in rings one stir width apart."""
    while True:
        base = rng.uniform(0, 2 * math.pi)
        g = [Planet(rng.choice(RING_N[:8]), base + i * 2 * math.pi / rings + rng.gauss(0, 0.25), []) for i in range(rings)]
        if child:
            par = rng.randrange(rings)
            g.append(Planet(rng.choice(CHILD_N[:9]), g[par].alpha + math.pi + rng.gauss(0, 0.5), [], par))
        if not ok(g): continue
        k = rng.randint(n // 2 - 2, n - 6); pitch = rng.uniform(1.42, 1.5); fail = False
        for j in range(k):
            for _ in range(300):
                c = copy(g) + [Planet(0, 0.0, [(RIM_R - j * pitch, rng.uniform(0, 2 * math.pi))], -2)]
                if ok(c): g = c; break
            else: fail = True; break
        t = 0
        while not fail and k < n and t < 3000:
            t += 1; c = copy(g)
            if add(c, rng, 0.0) and ok(c): g = c; k += 1
        if not fail and k == n: return g


def mutate(gears, rng):
    new = copy(gears); r = rng.random()
    G = [g for g in new if g.parent != -2]; posts = [g for g in new if g.parent == -2]
    if r < 0.08:
        g = rng.choice(G); R = RING_N if g.parent < 0 else CHILD_N
        g.np_ = min(max(g.np_ + rng.choice([-2, -1, 1, 2]), R[0]), R[-1])
        lo, hi = d_limits(g)
        if g.pins and hi < lo: return None
        g.pins = [(min(max(d, lo), hi), b) for d, b in g.pins]
    elif r < 0.18:
        g = rng.choice(G); g.alpha += rng.gauss(0, 0.12 if g.parent >= 0 or rng.random() < .5 else 0.3)
    elif r < 0.30:                                   # move a needle elsewhere
        src = rng.choice([g for g in new if g.pins])
        if src.parent == -2: new.remove(src)
        else: src.pins.pop(rng.randrange(len(src.pins)))
        if not add(new, rng): return None
        new = [g for g in new if g.parent != -2] + [g for g in new if g.parent == -2]
    elif r < 0.65 and posts:
        k = 1 if rng.random() < 0.7 else 2
        for p in rng.sample(posts, min(k, len(posts))):
            d, b = p.pins[0]
            if rng.random() < 0.2: b = rng.uniform(0, 2 * math.pi)   # the angle of a circle hardly matters: hop to free space
            s = 0.6 if rng.random() < 0.5 else 0.12
            p.pins[0] = (min(max(d + rng.gauss(0, s), 0.0), RIM_R), b + rng.gauss(0, 1.5 / max(d, 2)))
    else:
        c = [g for g in G if g.pins]
        if not c: return None
        g = rng.choice(c); k = rng.randrange(len(g.pins)); d, b = g.pins[k]; lo, hi = d_limits(g)
        s = 1 if rng.random() < 0.5 else 0.25
        g.pins[k] = (min(max(d + rng.gauss(0, 0.8 * s), lo), hi), b + rng.gauss(0, 0.5 * s))
    return new


def to_json(gears, info):
    return {"score": {k: round(float(v), 5) for k, v in info.items()},
            "gears": [{"np": g.np_, "alpha": g.alpha, "parent": g.parent, "pins": g.pins} for g in gears]}


def anneal(cur, seconds, rng, T0=0.03, T1=4e-4):
    cs, ci = score(cur); best = (cs, ci, copy(cur)); t0 = time.time(); n = 0
    while (el := time.time() - t0) < seconds:
        T = T0 * (T1 / T0) ** (el / seconds)
        c = None
        for _ in range(200):
            c = mutate(cur, rng)
            if c is not None and ok(c): break
            c = None
        if c is None: continue
        s, i = score(c); n += 1
        if s > cs or rng.random() < math.exp((s - cs) / T):
            cur, cs, ci = c, s, i
            if cs > best[0]: best = (cs, ci, copy(cur))
    return best, n


def desc(g):
    return "+".join(f"{x.np_}T{'c' if x.parent >= 0 else ''}:{len(x.pins)}" for x in g if x.parent != -2) + f"+carrier:{sum(x.parent == -2 for x in g)}"


if __name__ == "__main__":
    n, rings, child, secs, seed = map(int, sys.argv[1:6])
    rng = random.Random(seed)
    if len(sys.argv) > 7:
        from report import load
        starts = [load(sys.argv[7])]; T0 = 0.006
        best, ev = anneal(starts[0], secs, rng, T0)
    else:                                              # screening: many short runs, then finish the best few
        pool = []; ev = 0; k = 10
        for _ in range(k):
            b, e = anneal((tiled_layout if os.environ.get('TILED') else random_layout)(n, rings, child, rng), 0.5 * secs / k, rng, 0.012 if os.environ.get('TILED') else 0.03); pool.append(b); ev += e
        pool.sort(key=lambda b: -b[0]); fin = []
        for b in pool[:2]:
            c, e = anneal(b[2], 0.25 * secs, rng, 0.01); fin.append(c); ev += e
        best = max(fin, key=lambda b: b[0])
    s, i = best[0], best[1]
    print(f"n={n} rings={rings} child={child} seed={seed} evals={ev} obj={s:.4f} " +
          " ".join(f"{k}={v:.3f}" if k != "L" else f"L={v:.0f}" for k, v in i.items()), desc(best[2]), flush=True)
    json.dump(to_json(best[2], dict(i, obj=s)), open(sys.argv[6], "w"), indent=1)
