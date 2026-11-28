"""Search gear trains, axle placement and needle layout for best bed coverage.

Genome: 3 gears meshing the fixed ring (they centre the carrier) plus 0-2
"child" gears that each mesh one ring gear externally (they spin forward at
1 + Nr/N, which is what lets a big gear move its needles fast).

usage: python optimize.py <needle_budget> <n_children> <seconds> <seed> [out.json]
"""
import json, math, random, sys, time
import numpy as np
from wdtsim import Planet, Bed, pin_paths, feasible, d_limits, resolve, NR

RING_N = list(range(12, 35))
CHILD_N = list(range(14, 41))
BED = Bed(radius=24.0, px=0.16)


def score(gears):
    c1 = BED.coverage(pin_paths(gears, 1, 0.3))[0]
    c2 = BED.coverage(pin_paths(gears, 2, 0.3))[0]
    return c1 + c2, c1, c2


def copy(gears):
    return [Planet(g.np_, g.alpha, list(g.pins), g.parent) for g in gears]


def add_pin(g, rng):
    lo, hi = d_limits(g)
    if hi < lo:
        return False
    for _ in range(200):
        g.pins.append((rng.uniform(lo, hi), rng.uniform(0, 2 * math.pi)))
        if feasible([g], carrier=False):
            return True
        g.pins.pop()
    return False


def random_layout(n_child, budget, rng):
    for _ in range(20000):
        base = rng.uniform(0, 2 * math.pi)
        gears = []
        for i in range(3):
            a = base + i * 2 * math.pi / 3 + rng.gauss(0, 0.35)
            gears.append(Planet(rng.choice(RING_N), a))
        for _ in range(n_child):
            par = rng.randrange(3)
            # point the child roughly at the tool centre (big, fast central gears)
            inward = gears[par].alpha + math.pi + rng.gauss(0, 0.5)
            gears.append(Planet(rng.choice(CHILD_N), inward, [], par))
        if not feasible(gears):
            continue
        ok = True
        for _ in range(budget):
            cands = [g for g in gears if d_limits(g)[1] >= d_limits(g)[0]]
            if not cands: ok = False; break
            w = np.array([c.rp ** 2 for c in cands]); w /= w.sum()
            g = cands[rng.choices(range(len(cands)), weights=w)[0]]
            if not add_pin(g, rng): ok = False; break
        if ok and feasible(gears):
            return gears
    return None


def mutate(gears, rng):
    new = copy(gears)
    i = rng.randrange(len(new)); g = new[i]
    r = rng.random()
    if r < 0.12:
        choices = RING_N if g.parent < 0 else CHILD_N
        g.np_ = int(np.clip(g.np_ + rng.choice([-2, -1, 1, 2]), choices[0], choices[-1]))
        lo, hi = d_limits(g)
        if g.pins and hi < lo: return gears
        g.pins = [(min(max(d, lo), hi), b) for d, b in g.pins]
    elif r < 0.25:
        g.alpha += rng.gauss(0, 0.3)
    elif r < 0.35:
        donors = [x for x in new if x.pins]
        src = rng.choice(donors)
        src.pins.pop(rng.randrange(len(src.pins)))
        if not add_pin(rng.choice(new), rng): return gears
    else:
        if not g.pins: return new
        k = rng.randrange(len(g.pins)); d, b = g.pins[k]
        lo, hi = d_limits(g)
        g.pins[k] = (float(np.clip(d + rng.gauss(0, 1.0), lo, hi)), b + rng.gauss(0, 0.6))
    return new


def to_json(gears, s):
    return {"score": list(s), "gears": [
        {"np": g.np_, "alpha": g.alpha, "parent": g.parent, "pins": g.pins} for g in gears]}


def run(budget, n_child, seconds, seed):
    rng = random.Random(seed)
    best, best_s = None, (-1, 0, 0)
    t0 = time.time()
    while time.time() - t0 < seconds:
        cur = random_layout(n_child, budget, rng)
        if cur is None: continue
        cur_s = score(cur)
        T = 0.01
        for it in range(600):
            cand = mutate(cur, rng)
            if not feasible(cand): continue
            s = score(cand)
            if s[0] > cur_s[0] or rng.random() < math.exp((s[0] - cur_s[0]) / T):
                cur, cur_s = cand, s
            T *= 0.993
            if cur_s[0] > best_s[0]:
                best, best_s = copy(cur), cur_s
            if time.time() - t0 > seconds: break
    return best, best_s


if __name__ == "__main__":
    budget, n_child, secs, seed = map(int, sys.argv[1:5])
    best, s = run(budget, n_child, secs, seed)
    print(budget, n_child, seed, "score %.4f  1turn %.4f  2turn %.4f" % tuple(s),
          [(g.np_, g.parent, len(g.pins), round(1 + sp, 2)) for g, (_, sp) in zip(best, resolve(best))],
          flush=True)
    if len(sys.argv) > 5:
        json.dump(to_json(best, s), open(sys.argv[5], "w"), indent=1)
