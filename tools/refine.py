"""Refine a design for coverage AND evenness (level bed, no rim starvation / build-up).

objective = cov(1 turn) + cov(2 turns) - LAMBDA * CV(stirring density over 3 turns)

usage: python refine.py start.json seconds seed out.json [lambda]
"""
import json, math, random, sys, time
from wdtsim import Planet, Bed, pin_paths, feasible
from optimize import mutate as _mutate, copy, to_json, resolve, add_pin
from wdtsim import d_limits


def mutate(gears, rng):
    r = rng.random()
    if r < 0.06:
        # turn a gear needle into a carrier post (circle tracer), or back
        new = copy(gears)
        donors = [g for g in new if g.parent != -2 and g.pins]
        posts = [g for g in new if g.parent == -2]
        if posts and rng.random() < 0.4:
            new.remove(rng.choice(posts))
            tgt = rng.choice([g for g in new if g.parent != -2])
            if not add_pin(tgt, rng): return gears
        elif donors:
            src = rng.choice(donors); src.pins.pop(rng.randrange(len(src.pins)))
            new.append(Planet(0, 0.0, [(rng.uniform(18, 23.0), rng.uniform(0, 2 * math.pi))], -2))
        return new
    if r < 0.12:
        new = copy(gears)
        posts = [g for g in new if g.parent == -2]
        if not posts: return gears
        p = rng.choice(posts); d, b = p.pins[0]
        lo, hi = d_limits(p)
        p.pins[0] = (min(max(d + rng.gauss(0, 1.0), lo), hi), b + rng.gauss(0, 0.15))
        return new
    real = [g for g in gears if g.parent != -2]          # posts always live at the end
    posts = [Planet(0, g.alpha, list(g.pins), -2) for g in gears if g.parent == -2]
    return _mutate(real, rng) + posts

BED = Bed(radius=24.0, px=0.16)


import os
W4 = float(os.environ.get("W4", "0"))   # weight on 4-turn coverage (closes last holes)
WR = float(os.environ.get("WR", "0"))   # weight on 6-turn coverage at a 0.8 mm stir width


def score(gears, lam):
    c1 = BED.coverage(pin_paths(gears, 1, 0.3))[0]
    c2 = BED.coverage(pin_paths(gears, 2, 0.3))[0]
    cv, rim, centre = BED.uniformity(pin_paths(gears, 3, 0.3))
    obj = c1 + c2 - lam * cv
    if W4:
        obj += W4 * BED.coverage(pin_paths(gears, 4, 0.3))[0]
    if WR:   # robustness: 6-turn coverage with a pessimistic 0.8 mm stir width (no dead rings)
        obj += WR * BED.coverage(pin_paths(gears, 6, 0.3), 0.4)[0]
    return obj, c1, c2, cv


def load(path):
    d = json.load(open(path))
    return [Planet(g["np"], g["alpha"], [tuple(p) for p in g["pins"]], g["parent"]) for g in d["gears"]]


if __name__ == "__main__":
    start, secs, seed, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    lam = float(sys.argv[5]) if len(sys.argv) > 5 else 0.25
    rng = random.Random(seed)
    cur = load(start); cur_s = score(cur, lam)
    best, best_s = copy(cur), cur_s
    t0 = time.time(); T = 0.004
    while time.time() - t0 < secs:
        cand = mutate(cur, rng)
        if not feasible(cand): continue
        s = score(cand, lam)
        if s[0] > cur_s[0] or rng.random() < math.exp((s[0] - cur_s[0]) / T):
            cur, cur_s = cand, s
        if cur_s[0] > best_s[0]:
            best, best_s = copy(cur), cur_s
        T = max(T * 0.998, 2e-4)
    print(start, "-> obj %.4f  1turn %.4f  2turn %.4f  cv %.3f" % best_s,
          [(g.np_, g.parent, len(g.pins)) for g in best], flush=True)
    json.dump(to_json(best, best_s), open(out, "w"), indent=1)
