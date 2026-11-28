"""Can the robust layout get its evenness back? Scores re-optimised layouts (refine.py with a larger CV
weight) on the same metrics as compare_designs.py, with the knob standardised at r = 20 mm.

usage: python evenness_study.py out.json layout.json [layout.json ...]
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from compare_designs import coverage
from report import load
from wdtsim import resolve

rows = []
for path in sys.argv[2:]:
    g = load(path); res = resolve(g)
    row = {"layout": os.path.basename(path)}
    row.update(coverage(g))
    t = np.linspace(0, 2 * np.pi, 20001); L = 0.0
    for x, (c0, s) in zip(g, res):
        for d, b in x.pins:
            z = c0 * np.exp(1j * t) + d * np.exp(1j * ((1 + s) * t + b)); L += np.sum(np.abs(np.diff(z)))
    T = 0.1 * L / (2 * np.pi)
    row["torque_Nmm_0.1N_drag"] = round(T, 1); row["finger_force_N_knob_r20"] = round(T / 20, 2)
    row["gears"] = [(x.np_, x.parent, len(x.pins)) for x in g]
    rows.append(row); print(row, flush=True)
json.dump(rows, open(sys.argv[1], "w"), indent=1)
