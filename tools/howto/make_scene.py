"""Prepare the three.js scene: design.js from a layout and decimated STLs of the exported bodies.

usage: python make_scene.py <layout.json> <bodies dir> <scene dir>
(then: npm i three@0.170 in the scene dir, with the files of tools/howto copied next to design.js)
"""
import glob, json, math, os, sys
import numpy as np
import trimesh
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from report import load
from wdtsim import resolve, needle_radius_at, RIM_REF_Z, RIM_MOUTH_R

layout, bodies, scene = sys.argv[1:4]
g = load(layout); D = {"gears": [], "posts": [], "leans": []}
for i, (x, (c, s)) in enumerate(zip(g, resolve(g))):
    pin = [[d * math.cos(b), d * math.sin(b)] for d, b in x.pins]
    if x.parent == -2:
        d, b = x.pins[0]; r = needle_radius_at(d, 0)
        D["posts"].append([r * math.cos(b), r * math.sin(b)]); D["leans"].append(math.atan((d - RIM_MOUTH_R) / RIM_REF_Z) if d > RIM_MOUTH_R + 1e-6 else 0)
    else:
        D["gears"].append({"name": f"Gear{i + 1}_{x.np_}T", "c": [c.real, c.imag], "r": 1 + s, "pins": pin, "child": x.parent >= 0})
os.makedirs(os.path.join(scene, "stl"), exist_ok=True)
json_text = json.dumps(D)
open(os.path.join(scene, "design.js"), "w").write("window.DESIGN=" + json_text + ";\n")
for f in glob.glob(os.path.join(bodies, "*.stl")):
    m = trimesh.load(f); m.merge_vertices(); n = 160000 if "Housing" in f or "Carrier" in f else 50000
    if len(m.faces) > n: m = m.simplify_quadric_decimation(face_count=n)
    m.export(os.path.join(scene, "stl", os.path.basename(f)))
    print(os.path.basename(f), len(m.faces))
