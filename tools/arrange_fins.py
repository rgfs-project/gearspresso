"""Place the carrier needles so they stand together in stiff fins.

A carrier needle draws a circle, so after a whole turn its angle makes no difference to the bed. That
freedom is spent on the print: no lone 3 mm posts, short web bridges, every needle at the radius the
search chose.

cost = 20 x lone posts + longest bridge + 0.08 x total bridge length + 2 x fins beyond three
With PLAY set (revision 7, see search6.py) the angles do matter a little, because a carrier that sits off centre widens
some circles and narrows others: then 60 x the drop in search6's score is added, so 1 % of coverage is worth 3.6 mm of bridge.

usage: GEAR_P=... [PLAY=...] python arrange_fins.py layout.json out.json [seconds] [seed]
"""
import json, math, random, sys, time
import numpy as np
from build_cad import fin_polygons, web_bars6, carrier_pins
from report import load
from search6 import ok, copy, score, PLAY
from wdtsim import Planet, resolve


def cost(g):
    r = resolve(g); fins = fin_polygons(g, r); bars = web_bars6(g, r)
    lone = sum(f.area < 11 for f in fins)                    # a single 3 mm post has 7.1 mm2, a leaning one 10.2
    s = [b[2] for b in bars]
    return 20 * lone + max(s) + 0.08 * sum(s) + 2 * max(0, len(fins) - 3) + (60 * (12 - score(g)[0]) if PLAY else 0), lone, max(s), len(fins)


def arrange(g, seconds, rng):
    cur = copy(g); cc = cost(cur); best = (cc, copy(cur)); t0 = time.time()
    while (el := (time.time() - t0) / seconds) < 1:
        T = 6 * (0.05 / 6) ** el
        c = copy(cur); posts = [p for p in c if p.parent == -2]
        for p in rng.sample(posts, 1 if rng.random() < 0.7 else 2):
            d, b = p.pins[0]
            if rng.random() < 0.35:                          # stand next to another carrier needle
                q = rng.choice(posts).pins[0]
                b = q[1] + rng.choice([-1, 1]) * rng.uniform(1.0, 4.0) / max(d, 3)
            else:
                b = rng.uniform(0, 2 * math.pi) if rng.random() < 0.3 else b + rng.gauss(0, 1.5 / max(d, 2))
            p.pins[0] = (d, b)
        if not ok(c): continue
        s = cost(c)
        if s[0] < cc[0] or rng.random() < math.exp((cc[0] - s[0]) / T):
            cur, cc = c, s
            if s[0] < best[0][0]: best = (s, copy(c))
    return best


if __name__ == "__main__":
    src = json.load(open(sys.argv[1])); g = load(sys.argv[1])
    secs = float(sys.argv[3]) if len(sys.argv) > 3 else 40
    (c, lone, longest, n), b = arrange(g, secs, random.Random(int(sys.argv[4]) if len(sys.argv) > 4 else 1))
    print(f"{sys.argv[1]}: cost {c:.1f}, lone posts {lone}, longest bridge {longest:.1f} mm, {n} fins")
    src["gears"] = [{"np": x.np_, "alpha": x.alpha, "parent": x.parent, "pins": x.pins} for x in b]
    json.dump(src, open(sys.argv[2], "w"), indent=1)
