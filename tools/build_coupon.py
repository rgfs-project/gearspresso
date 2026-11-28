"""Print-in-place test coupon: the exact features that can kill a full Gearspresso print,
in a small, quick part. Print this first.

  * a 120 deg sector of the real 52T herringbone ring (same profile, clearances, chamfers)
  * a 14T herringbone gear like the tool's needle gear (root fillet, thrust collar, first-layer relief,
    one needle hole at the tool's 4.2 mm radius)
    rolling on it, on a cone-headed carrier axle
  * a carrier that rocks about a central cone-headed axle in a fixed hub
  * two needle posts and a 31.6 mm bridge passing directly over the gear and its collar
    (the longest bridge in the full tool)
Rock the carrier with a finger: the gear should roll along the ring.

usage: GEAR_P='<same overrides as the tool you plan to print>' python build_coupon.py out_dir
"""
import asyncio, glob, json, math, os, shutil, sys
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from build_cad import Builder, P, web_outline, _shift
from gearprofile import tooth_entities, entities_dxf
from wdtsim import NR, M

# no spigot in the coupon: shorter body, same teeth. Change the shared parameter dict in place,
# because Builder.herringbone() reads it too.
P["z_teeth"] = P.get("coupon_z_teeth", 3.5)
SECTOR = (30.0, 150.0)                            # degrees
POST_R, POST_ANG = 23.0, (46.6, 133.4)            # posts 31.6 mm apart (the longest bridge in revision 4), crossing the gear


async def build(out_dir):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    cli = os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli") or \
        sorted(glob.glob(os.path.expanduser("~/.cache/solidcraft/cli/*/solidcraft-cli")))[-1]
    out_dir = os.path.abspath(out_dir); os.makedirs(out_dir, exist_ok=True)
    server = StdioServerParameters(command=cli, args=["mcp", "--headless", "--allow-path", out_dir], env=dict(os.environ))
    zt, f = P["z_teeth"], P["face"]; ztop = zt + f; zw0 = ztop + P["web_gap"]; ht = ztop + 0.5
    ha, hr, cl = P["axle_head"], P["axle_r"], P["axle_clear"]
    k = cl * math.sqrt(2)
    bore = [(0, -0.5), (ha + k + 0.5, -0.5), (hr + cl, ha - hr + k - cl), (hr + cl, ztop + 1), (0, ztop + 1)]
    async with stdio_client(server) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize(); B = Builder(s)
            # ---------------- base: ring sector + wall + side walls + fixed hub ----------------
            ring_ents = tooth_entities(NR, M, -P["backlash"], P["dedendum"], P["addendum"], 0.0)
            await B.herringbone("Ring", entities_dxf([ring_ents], [P["ring_band_r"]]), 0, 0, M * NR / 2, 1)
            rb_ = P["ring_bore"]
            env = [(rb_, zt - 1), (P["ring_band_r"] + 1, zt - 1), (P["ring_band_r"] + 1, ztop + 1),
                   (23.5, ztop + 1), (23.5, zt + rb_ - 23.5), (rb_, zt)]
            await B.revolve_profile(0, 0, env, body_name="ringenv")
            await B.ex("solid.combine", target="Ring", tools=["ringenv"], operation="intersect")
            wall = [(rb_, 0), (P["housing_r"], 0), (P["housing_r"], ht), (P["ring_band_r"] - 0.6, ht),
                    (P["ring_band_r"] - 0.6, zt), (rb_, zt)]
            await B.revolve_profile(0, 0, wall, body_name="Base")
            await B.ex("solid.combine", target="Base", tools=["Ring"], operation="join")
            a0, a1 = (math.radians(a) for a in SECTOR)
            wedge = [(0, 0)] + [(45 * math.cos(a), 45 * math.sin(a)) for a in np.linspace(a0, a1, 24)]
            sk = await B.sketch({"origin": [0, 0, -1], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
            await B.ex("sketch.line", points=[list(p) for p in wedge], closed=True)
            await B.finish()
            await B.ex("solid.extrude", sketch=sk, distance=ht + 3, body_name="Wedge")
            await B.ex("solid.combine", target="Base", tools=["Wedge"], operation="intersect")
            # side walls (end stops) from the hub to the ring wall, and the fixed hub around the centre axle
            for wi, a in enumerate((a0, a1)):          # one wall at a time so each merges into the base
                u = np.array([math.cos(a), math.sin(a)]); n = np.array([-u[1], u[0]]) * 1.2
                p1, p2 = u * 4.6, u * (P["housing_r"] - 0.5)
                sk = await B.sketch({"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
                await B.ex("sketch.line", points=[list(p1 + n), list(p2 + n), list(p2 - n), list(p1 - n)], closed=True)
                await B.finish()
                await B.ex("solid.extrude", sketch=sk, distance=ht, body_name=f"Wall{wi}")
                await B.ex("solid.combine", target="Base", tools=[f"Wall{wi}"], operation="join", touching="one_body")
            await B.revolve_profile(0, 0, [(0, 0), (5.0, 0), (5.0, ztop), (0, ztop)], body_name="Hub")
            await B.revolve_profile(0, 0, bore, operation="cut", targets=["Hub"])
            await B.ex("solid.combine", target="Base", tools=["Hub"], operation="join", touching="one_body")
            # ---------------- gear: 14T on the carrier, tooth toward a ring space at 90 deg ----------------
            g_n, rp = 14, 7.0; cx, cy = 0.0, M * (NR - 14) / 2
            ents = [_shift(e, cx, cy) for e in tooth_entities(g_n, M, P["backlash"], P["addendum"], P["dedendum"],
                                                                 math.pi / 2, fillet=P["root_fillet"])]
            await B.herringbone("Gear_14T", entities_dxf([ents]), cx, cy, rp, 1)
            rb = rp - P["body_inset"]
            csk_bed = ha + k
            cg = max(0.0, min(P["relief_gear"], rb - csk_bed - 0.4))
            zc = zt - (0.1 if P["root_fillet"] > 0 else 0.0)
            genv = [(0, -1), (rb - cg, -1), (rb - cg, 0), (rb, cg), (rb, zc), (rp + 1.6, zc + 1.6 + P["body_inset"]),
                    (rp + 1.6, ztop + 1), (0, ztop + 1)]
            await B.revolve_profile(cx, cy, genv, body_name="genv")
            await B.ex("solid.combine", target="Gear_14T", tools=["genv"], operation="intersect")
            await B.revolve_profile(cx, cy, [(0, 0), (rb - cg, 0), (rb, cg), (rb, zt), (0, zt)], body_name="gcore")
            await B.ex("solid.combine", target="Gear_14T", tools=["gcore"], operation="join")
            await B.revolve_profile(cx, cy, bore, operation="cut", targets=["Gear_14T"])
            if P["collar_h"] > 0:
                await B.revolve_profile(cx, cy, [(hr + cl, ztop - 0.5), (P["collar_r"], ztop - 0.5),
                                                 (P["collar_r"], ztop + P["collar_h"]), (hr + cl, ztop + P["collar_h"])],
                                        body_name="collar")
                await B.ex("solid.combine", target="Gear_14T", tools=["collar"], operation="join")
            mv = await B.call("measure", {"body": "Gear_14T"})
            assert mv["bodies"][0]["volume_mm3"] > 0.7 * math.pi * (rp - P["dedendum"]) ** 2 * ztop, "gear teeth lost"
            # ---------------- carrier: centre axle, gear axle, two posts, web with the 27 mm bridge ----------------
            ca = P["relief_axle"]
            axle = [(0, 0), (ha - ca, 0), (ha - ca / 2, ca / 2), (hr, ha - hr), (hr, zw0 + 0.6), (0, zw0 + 0.6)]
            await B.revolve_profile(0, 0, axle, body_name="axle0")
            await B.revolve_profile(cx, cy, axle, body_name="axle1")
            posts = [(POST_R * math.cos(math.radians(a)), POST_R * math.sin(math.radians(a))) for a in POST_ANG]
            cp = P["relief_post"]
            for i, (px, py) in enumerate(posts):
                await B.revolve_profile(px, py, [(0, 0), (P["post_r"] - cp, 0), (P["post_r"], cp), (P["post_r"], zw0 + 0.6),
                                                 (0, zw0 + 0.6)], body_name=f"post{i}")
            centres = [(0.0, 0.0), (cx, cy)] + posts
            web = web_outline(centres, [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)])
            from build_cad import poly_dxf
            sk = await B.sketch({"origin": [0, 0, zw0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
            await B.ex("sketch.insert_dxf", text=poly_dxf(web), tolerance=0.002)
            await B.finish()
            await B.ex("solid.extrude", sketch=sk, distance=P["web_t"], body_name="Carrier")
            await B.ex("solid.combine", target="Carrier", tools=["axle0", "axle1", "post0", "post1"], operation="join")
            # needle holes: one in the gear, one in a post (blind, from below)
            sk = await B.sketch({"origin": [0, 0, -1], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
            await B.ex("sketch.circle.center", center=[cx + 4.2, cy], radius=P["needle_hole_d"] / 2)
            await B.ex("sketch.circle.center", center=list(posts[0]), radius=P["needle_hole_d"] / 2)
            await B.finish()
            await B.ex("solid.extrude", sketch=sk, distance=min(P["needle_depth"], ztop - 1) + 1, operation="cut",
                       targets=["Gear_14T", "Carrier"])
            # ---------------- checks + export ----------------
            interf = await B.ex("inspect.interference")
            m = await B.call("measure", {})
            os.makedirs(os.path.join(out_dir, "bodies"), exist_ok=True)
            for b in ("Base", "Gear_14T", "Carrier"):
                await B.ex("file.export_stl", path=os.path.join(out_dir, "bodies", f"{b}.stl"), bodies=[b], chord=0.01)
            await B.ex("file.export_3mf", path=os.path.join(out_dir, "test_coupon.3mf"), quality="fine")
            await B.ex("file.export_stl", path=os.path.join(out_dir, "test_coupon.stl"), quality="fine")
            await B.ex("file.save_as", path=os.path.join(out_dir, "test_coupon.sc"))
            span = math.dist(posts[0], posts[1])
            return {"interferences": interf["count"], "bridge_span_mm": round(span, 1),
                    "bodies": {b["name"]: round(b["volume_mm3"]) for b in m["bodies"]},
                    "bbox_mm": [[round(min(b["bbox"]["min"][i] for b in m["bodies"]), 1) for i in range(3)],
                                [round(max(b["bbox"]["max"][i] for b in m["bodies"]), 1) for i in range(3)]]}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(build(sys.argv[1])), indent=1))
