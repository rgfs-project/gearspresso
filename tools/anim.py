"""Animated GIF of the mechanism from below: gear profiles turning, needle traces building up.

usage: python anim.py design.json out.gif [turns]
"""
import json, math, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from shapely import affinity
from shapely.geometry import Point
from gearprofile import ext_poly
from wdtsim import Planet, resolve, NR
from build_cad import gear_phases

design = json.load(open(sys.argv[1]))
gears = [Planet(g["np"], g["alpha"], [tuple(p) for p in g["pins"]], g["parent"]) for g in design["gears"]]
turns = float(sys.argv[3]) if len(sys.argv) > 3 else 2.0
res = resolve(gears)
ph = gear_phases(gears, res)
ring = Point(0, 0).buffer(28.6, 128).difference(ext_poly(NR, backlash=-0.15, addendum=1.3, dedendum=1.0))
profiles = []
for g, (c, s), p in zip(gears, res, ph):
    if g.parent == -2:
        profiles.append(None); continue
    profiles.append(ext_poly(g.np_, phase=p))

frames = int(120 * turns)
fig, ax = plt.subplots(figsize=(5, 5), dpi=90)
trail = [[] for g in gears for _ in g.pins]


def draw(k):
    ax.clear(); ax.set_aspect("equal"); ax.set_axis_off()
    ax.set_xlim(-30, 30); ax.set_ylim(-30, 30)
    t = 2 * math.pi * turns * k / frames
    x, y = ring.exterior.xy; ax.fill(x, y, color="#2b2b2b")
    for hole in ring.interiors:
        x, y = hole.xy; ax.fill(x, y, color="#f4efe6")
    ax.add_patch(plt.Circle((0, 0), 24, fill=False, ls="--", lw=0.8, color="#8a5a2b"))
    j = 0
    for g, (c0, s), prof in zip(gears, res, profiles):
        r = 1 + s
        c = c0 * np.exp(1j * t)
        if prof is not None:
            # in the world frame the gear turns by r*t about its own centre
            pg = affinity.rotate(prof, r * t, origin=(0, 0), use_radians=True)
            pg = affinity.translate(pg, c.real, c.imag)
            x, y = pg.exterior.xy
            ax.fill(x, y, color="#4a4a4a" if g.parent < 0 else "#6b4f2e", ec="k", lw=0.4)
        for d, b in g.pins:
            z = c + d * np.exp(1j * (r * t + b))
            trail[j].append((z.real, z.imag))
            tr = np.array(trail[j])
            ax.plot(tr[:, 0], tr[:, 1], lw=0.6, color=plt.cm.tab20(j % 20), alpha=0.9)
            ax.plot(z.real, z.imag, "o", ms=3, color="white", mec="k", mew=0.5)
            j += 1
    ax.set_title(f"Gearspresso — {k/frames*turns:.2f} turns", fontsize=10)


anim = FuncAnimation(fig, draw, frames=frames)
anim.save(sys.argv[2], writer=PillowWriter(fps=24))
print("saved", sys.argv[2])
