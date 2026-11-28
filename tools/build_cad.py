"""Build the print-in-place spirographic WDT in SolidCraft (headless MCP session).

usage: python build_cad.py design.json out_dir

Everything is one print, in the orientation of use (needles down):
  * Housing: 45 deg self-centring seat over the portafilter rim, internal
    herringbone ring gear (52 T, m1) with 45 deg chamfered tooth bottoms, fluted grip.
  * Gears: herringbone, each on a carrier axle. Their bodies start on the bed.
    The herringbone mesh with the ring holds the whole moving assembly axially.
  * Carrier: each axle starts ON THE BED inside its gear's countersunk bore with
    a 45 deg cone head (so the gear cannot fall off), rises through the gear and
    is joined to the other axles above the gears by straight bridges.
No supports, no assembly; push needles into the holes afterwards.
"""
import asyncio, json, math, os, sys, time
import numpy as np
from shapely.geometry import LineString, Point
from shapely.ops import unary_union

sys.path.insert(0, os.path.dirname(__file__))
from gearprofile import tooth_entities, entities_dxf
from wdtsim import Planet, resolve, NR, M, POST_BODY_MAX_R

# ---------------- design parameters (mm) ----------------
P = dict(
    # ---- clearances: budget-printer profile (Creality Ender 3 V3 SE class: 0.4 nozzle,
    #      +-0.15 mm XY, undersize holes, first-layer squish, some bridge sag) ----
    backlash=0.22,        # flank thinning per side -> 0.40 mm normal gap in every mesh
    addendum=0.9,         # stub teeth: keeps tips as wide as before despite the thinning
    dedendum=1.4,         # 0.5 mm tip-to-root clearance
    helix=30.0,           # herringbone helix angle, deg
    z_teeth=7.5,          # gears: plain body below, teeth above (ring sits above the 45 deg shoulder)
    face=7.0,             # tooth face width
    body_inset=1.4,       # gear body radius below the teeth = Rp - 1.4
    ring_bore=27.65,      # housing bore under the ring teeth
    ring_band_r=29.0,     # outer radius of the swept ring band (overlaps the housing)
    housing_r=34.0,       # housing outer radius (68 mm OD)
    seat_mouth=32.0,      # (unused since the locating lip replaced the 45 deg seat)
    basket_id=51.0,       # basket inner diameter at the top (51 mm baskets)
    spigot_clear=0.2,     # radial clearance of the spigot in the basket -> 50.6 mm spigot
    spigot_in=24.5,       # spigot inner radius (0.8 mm wall = 2 perimeters); moving parts stay inside 24.0
    body_gap=0.5,         # gap between moving bodies and the housing flare
    spigot_gap=0.4,       # gap between moving bodies and the spigot bore (z < neck_h): lets rim needles reach the bed edge
    spigot_h=3.0,         # spigot depth into the basket
    dust_floor=False,     # carrier-mounted plate at bed level that closes the open underside
    floor_t=0.8,          # its thickness (4 layers at 0.2 mm)
    floor_gap=0.75,       # ring around each gear's bottom body and inside the spigot bore: body_gap plus
                          # first-layer relief (the ring gears' own relief chamfer is limited to 0.25 mm
                          # by their countersinks, and the floor itself has none)
    neck_h=4.5,           # moving parts stay inside spigot_in - body_gap up to this height (>= spigot_h), so the
                          # housing bore stays vertical through the 45 deg shoulder instead of flaring with it
    housing_top=19.0,
    flute_n=40, flute_r=1.0,
    axle_r=1.25, axle_head=2.5, axle_clear=0.6,   # 0.6 at the bed (elephant foot), 0.42 normal on the cone
    web_gap=1.0, web_t=3.0, bar_w=4.6,          # 1 mm under the bridges for sag
    needle_hole_d=0.8,    # prints ~0.5-0.6 on budget printers: press fit for 0.4 mm needles
    needle_depth=13.5,    # blind hole depth from the bottom (1 mm roof under each gear top)
    post_r=1.5,
    knob_r=7.0, knob_h=2.5, knob_dimple=1.6,
    # first-layer relief (45 deg, prints unsupported): widens bed-level gaps against elephant's foot
    relief_gear=0.5, relief_housing=0.35, relief_axle=0.5, relief_post=0.3,
    # optional hardening (0/False = current design)
    root_fillet=0.0,      # tangent root fillet on external gears (0.3 recommended by the FEA)
    collar_h=0.0,         # thrust collar on each gear top: the web rests on it, not the gear face
    collar_r=2.6,
    post_offset_neck=False,   # full-width post stub shifted inward inside the spigot zone
    knob_at_r=None,       # put the finger knob over the column nearest this radius (None: nearest centre)
    thick_shoulder=True,  # thick housing wall above the spigot lip (False = revision-1 thin cone)
    shoulder_fillet=1.0,  # fillet where the 45 deg shoulder meets the spigot lip
)
P.update(json.loads(os.environ.get("GEAR_P", "{}")))


def herringbone_twist(rp, sign):
    return sign * math.degrees((P["face"] / 2) * math.tan(math.radians(P["helix"])) / rp)


class Builder:
    def __init__(self, session):
        self.s = session
        self.log = []

    async def call(self, tool, args, check=True):
        t0 = time.time()
        res = await self.s.call_tool(tool, args)
        txt = "\n".join(getattr(c, "text", "") for c in res.content)
        self.log.append({"tool": tool, "cmd": args.get("command"), "error": res.is_error,
                         "s": round(time.time() - t0, 2), "text": txt[:600]})
        if res.is_error and check:
            raise RuntimeError(f"{tool} {args.get('command')}: {txt[:1500]}")
        try:
            return json.loads(txt)
        except Exception:
            return txt

    async def ex(self, command, **params):
        return await self.call("execute", {"command": command, "params": params})

    async def sketch(self, plane):
        r = await self.ex("sketch.create", plane=plane)
        return r["name"]

    async def finish(self):
        return await self.ex("sketch.finish")

    async def dxf_sketch(self, z, dxf):
        name = await self.sketch({"origin": [0, 0, z], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
        await self.ex("sketch.insert_dxf", text=dxf, tolerance=0.002)
        await self.finish()
        return name

    async def vline(self, cx, cy, z0, z1):
        """Sketch holding a vertical line through (cx, cy)."""
        name = await self.sketch({"origin": [cx, cy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]})
        r = await self.ex("sketch.line", points=[[0, z0], [0, z1]])
        await self.finish()
        return name, r["created"]["curves"][0]

    async def revolve_profile(self, cx, cy, pts, body_name=None, operation=None, targets=None):
        """Revolve a closed (r, z) polygon about the vertical axis through (cx, cy)."""
        name = await self.sketch({"origin": [cx, cy, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]})
        clean = []
        for p in pts:                      # drop repeated / collinear-duplicate points
            if not clean or math.hypot(p[0] - clean[-1][0], p[1] - clean[-1][1]) > 1e-6:
                clean.append(p)
        if math.hypot(clean[0][0] - clean[-1][0], clean[0][1] - clean[-1][1]) < 1e-6:
            clean.pop()
        await self.ex("sketch.line", points=[list(p) for p in clean], closed=True)
        await self.finish()
        kw = dict(sketch=name, axis="y")
        if body_name: kw["body_name"] = body_name
        if operation: kw["operation"] = operation
        if targets: kw["targets"] = targets
        return await self.ex("solid.revolve", **kw)

    async def herringbone(self, name, dxf, cx, cy, rp, sign):
        zt, f = P["z_teeth"], P["face"]
        prof = await self.dxf_sketch(zt, dxf)
        path, curve = await self.vline(cx, cy, zt, zt + f / 2)
        await self.ex("solid.sweep", sketch=prof, path_sketch=path, path=[curve],
                      twist=f"{herringbone_twist(rp, sign):.6f} deg", orientation="parallel",
                      body_name=name)
        await self.ex("solid.mirror", bodies=[name],
                      plane={"origin": [0, 0, zt + f / 2], "normal": [0, 0, 1]}, combine=True)


def gear_phases(gears, res):
    """Tooth phase of each gear at the sketch plane so every mesh interleaves."""
    ph = []
    for i, (g, (c, _)) in enumerate(zip(gears, res)):
        if g.parent == -2:
            ph.append(0.0); continue
        if g.parent < 0:
            ph.append(math.atan2(c.imag, c.real))          # tooth points at a ring space
        else:
            pc = res[g.parent][0]; pg = gears[g.parent]
            gam = math.atan2((c - pc).imag, (c - pc).real)
            ph.append(gam + math.pi - (math.pi - pg.np_ * (gam - ph[g.parent])) / g.np_)
    return ph


def web_outline(centres, edges):
    w = P["bar_w"]
    shapes = [LineString([centres[a], centres[b]]).buffer(w / 2, 16) for a, b in edges]
    shapes += [Point(c).buffer(w / 2 + 0.6, 24) for c in centres]
    return unary_union(shapes).buffer(0)


def web_edges(gears, pos):
    """Spinner wheel: a closed ring of straight bridges through every outer column
    (axles and posts, sorted by angle), plus spokes from inner axles to their two
    nearest columns. Every bar spans two columns, so it prints as a plain bridge."""
    res = [(p, 0) for p in pos]
    n = len(gears)
    outer = [i for i in range(n) if abs(pos[i]) > 12.0]
    outer.sort(key=lambda i: math.atan2(pos[i].imag, pos[i].real))
    edges = {tuple(sorted((outer[k], outer[(k + 1) % len(outer)]))) for k in range(len(outer))}
    for i in range(n):
        if i not in outer:
            others = sorted((j for j in range(n) if j != i), key=lambda j: abs(pos[j] - pos[i]))
            for j in others[:3]:
                edges.add(tuple(sorted((i, j))))
    # make the web one piece: join components with their shortest bar (Kruskal-style)
    n = len(gears); parent = list(range(n))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]; a = parent[a]
        return a
    for a, b in edges:
        parent[find(a)] = find(b)
    cand = sorted(((abs(res[a][0] - res[b][0]), a, b) for a in range(n) for b in range(a)))
    for _, a, b in cand:
        if find(a) != find(b):
            parent[find(a)] = find(b); edges.add(tuple(sorted((a, b))))
    return sorted(edges)


def dust_floor_outline(gears, res):
    """Bed-level plate on the carrier: the spigot bore minus a ring of floor_gap around every
    gear's bottom body. Slivers thinner than 0.8 mm are dropped; every piece must reach a post."""
    from shapely.geometry import Point
    g_ = P["floor_gap"]
    outline = Point(0, 0).buffer(P["spigot_in"] - g_, 256)
    posts = []
    for g, (c, _) in zip(gears, res):
        if g.parent == -2:
            d, b = g.pins[0]; posts.append(Point(d * math.cos(b), d * math.sin(b)))
            continue
        rsp = min(g.rp - P["body_inset"], P["spigot_in"] - P["spigot_gap"] - abs(c))
        outline = outline.difference(Point(c.real, c.imag).buffer(rsp + g_, 128))
    outline = outline.buffer(-0.4, 32).buffer(0.4, 32)
    parts = [q for q in getattr(outline, "geoms", [outline]) if any(q.distance(pt) < 0.01 for pt in posts)]
    return unary_union(parts)


def poly_dxf(poly):
    from gearprofile import dxf_polyline
    loops = [np.asarray(poly.exterior.coords)[:-1]]
    loops += [np.asarray(r.coords)[:-1] for r in poly.interiors]
    return dxf_polyline(loops)


async def build(design, out_dir):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    import glob, shutil
    cli = os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli") or \
        sorted(glob.glob(os.path.expanduser("~/.cache/solidcraft/cli/*/solidcraft-cli")))[-1]
    os.makedirs(out_dir, exist_ok=True)
    out_dir = os.path.abspath(out_dir)
    server = StdioServerParameters(command=cli, args=["mcp", "--headless", "--allow-path", out_dir],
                                   env=dict(os.environ))
    gears = [Planet(g["np"], g["alpha"], [tuple(p) for p in g["pins"]], g["parent"]) for g in design["gears"]]
    res = resolve(gears)
    phases = gear_phases(gears, res)
    zt, f = P["z_teeth"], P["face"]
    ztop = zt + f
    zw0 = ztop + P["web_gap"]
    async with stdio_client(server) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            B = Builder(s)
            t0 = time.time()
            # ---------- gears ----------
            gear_names = []
            for i, (g, (c, spin)) in enumerate(zip(gears, res)):
                if g.parent == -2:
                    continue
                cx, cy = c.real, c.imag
                name = f"Gear{i+1}_{g.np_}T"
                gear_names.append(name)
                ents = tooth_entities(g.np_, M, P["backlash"], P["addendum"], P["dedendum"], phases[i], fillet=P["root_fillet"])
                ents = [_shift(e, cx, cy) for e in ents]
                sign = 1 if g.parent < 0 else -_sign_of(gears, g.parent)
                g.hand = sign
                await B.herringbone(name, entities_dxf([ents]), cx, cy, g.rp, sign)
                rb = g.rp - P["body_inset"]
                rsp = min(rb, P["spigot_in"] - P["spigot_gap"] - abs(c))   # inside the spigot for z < spigot_h
                # core below the teeth + 45 deg envelope, as one revolve intersected with the teeth
                sh = max(P["spigot_h"], P["neck_h"])
                csk_bed = P["axle_head"] + P["axle_clear"] * math.sqrt(2)
                cg = max(0.0, min(P["relief_gear"], rsp - csk_bed - 0.4))
                # with root fillets the chamfer starts 0.1 mm lower so it never coincides with the
                # root circle the fillets are tangent to (avoids a degenerate boolean)
                zc = zt - (0.1 if P["root_fillet"] > 0 else 0.0)
                env = [(0, -1), (rsp - cg, -1), (rsp - cg, 0), (rsp, cg), (rsp, sh), (rb, sh + (rb - rsp)), (rb, zc),
                       (g.rp + 1.6, zc + 1.6 + P["body_inset"]), (g.rp + 1.6, ztop + 1), (0, ztop + 1)]
                await B.revolve_profile(cx, cy, env, body_name=f"env{i}")
                await B.ex("solid.combine", target=name, tools=[f"env{i}"], operation="intersect")
                if P["root_fillet"] > 0:      # meet the filleted teeth face-to-face instead of overlapping them
                    core = [(0, 0), (rsp - cg, 0), (rsp, cg), (rsp, sh), (rb, sh + (rb - rsp)), (rb, zt), (0, zt)]
                else:
                    core = [(0, 0), (rsp - cg, 0), (rsp, cg), (rsp, sh), (rb, sh + (rb - rsp)), (rb, zt + 1.0), (0, zt + 1.0)]
                await B.revolve_profile(cx, cy, core, body_name=f"core{i}")
                await B.ex("solid.combine", target=name, tools=[f"core{i}"], operation="join")
                # bore: 45 deg countersink for the axle head, then clearance bore
                ha, hr, cl = P["axle_head"], P["axle_r"], P["axle_clear"]
                k = cl * math.sqrt(2)
                bore = [(0, -0.5), (ha + k + 0.5, -0.5), (hr + cl, ha - hr + k - cl + 0.0),
                        (hr + cl, ztop + 1), (0, ztop + 1)]
                await B.revolve_profile(cx, cy, bore, operation="cut", targets=[name])
                if P["collar_h"] > 0:
                    col = [(hr + cl, ztop - 0.5), (P["collar_r"], ztop - 0.5), (P["collar_r"], ztop + P["collar_h"]),
                           (hr + cl, ztop + P["collar_h"])]
                    await B.revolve_profile(cx, cy, col, body_name=f"collar{i}")
                    await B.ex("solid.combine", target=name, tools=[f"collar{i}"], operation="join")
                # guard against silent geometry failures: a real gear is at least ~70 % of its disc
                mv = await B.call("measure", {"body": name})
                vol = mv["bodies"][0]["volume_mm3"]
                expect = math.pi * (g.rp - P["dedendum"]) ** 2 * ztop
                if vol < 0.7 * expect:
                    raise RuntimeError(f"{name}: volume {vol:.0f} mm3 is far below the expected ~{expect:.0f} mm3 (teeth lost?)")
                B.log.append({"gear": name, "elapsed": round(time.time() - t0, 1), "volume_mm3": round(vol, 1)})
            # ---------- housing + ring ----------
            ring_ents = tooth_entities(NR, M, -P["backlash"], P["dedendum"], P["addendum"], 0.0)
            await B.herringbone("Ring", entities_dxf([ring_ents], [P["ring_band_r"]]), 0, 0, M * NR / 2, 1)
            rb_ = P["ring_bore"]
            env = [(rb_, zt - 1), (P["ring_band_r"] + 1, zt - 1), (P["ring_band_r"] + 1, ztop + 1),
                   (23.5, ztop + 1), (23.5, zt + rb_ - 23.5), (rb_, zt)]
            await B.revolve_profile(0, 0, env, body_name="ringenv")
            await B.ex("solid.combine", target="Ring", tools=["ringenv"], operation="intersect")
            hr_, sm, ht = P["housing_r"], P["seat_mouth"], P["housing_top"]
            # funnel-style spigot that drops into the basket, 45 deg shoulder resting on the rim
            si, so, sh = P["spigot_in"], P["basket_id"] / 2 - P["spigot_clear"], P["spigot_h"]
            zs = sh + (hr_ - so)                       # where the 45 deg shoulder meets the outer wall
            ch = P["relief_housing"]
            if P["thick_shoulder"]:
                # Thick wall above the spigot lip: the inside goes vertical just outside the moving
                # parts (instead of flaring parallel to the 45 deg shoulder, which left a 0.8 mm
                # knife-edge cone), then a 45 deg transition up into the ring keeps >= 0.8 mm
                # horizontal clearance to the gears' chamfered teeth. A fillet rounds the concave
                # corner where the shoulder meets the lip.
                r_move = max(abs(c) + g.rp - P["body_inset"] for g, (c, _) in zip(gears, res) if g.parent != -2)
                for g, (c, _) in zip(gears, res):
                    if g.parent == -2:
                        r_move = max(r_move, min(g.pins[0][0], POST_BODY_MAX_R) + P["post_r"])
                ri = r_move + P["body_gap"]
                zn = max(sh, P["neck_h"])          # bore stays at si up to here: no 45 deg neck at the shoulder
                z_cone0 = zt - 0.4
                z_cone1 = z_cone0 + (P["ring_band_r"] - 0.6 - ri)
                rf_ = P["shoulder_fillet"]
                # fillet between the vertical lip (r = so) and the 45 deg shoulder, centred outside the corner
                fc = (so + rf_, sh - rf_ * math.tan(math.radians(22.5)))
                arc = [(fc[0] - rf_ * math.cos(t), fc[1] + rf_ * math.sin(t))
                       for t in np.linspace(0, math.radians(45), 6)]
                house = [(si + ch, 0), (so, 0)] + arc + [(hr_, zs), (hr_, ht), (P["ring_band_r"] - 0.6, ht),
                         (P["ring_band_r"] - 0.6, z_cone1), (ri, z_cone0), (ri, zn + (ri - si)), (si, zn), (si, ch)]
            else:
                house = [(si + ch, 0), (so, 0), (so, sh), (hr_, zs), (hr_, ht), (P["ring_band_r"] - 0.6, ht),
                         (P["ring_band_r"] - 0.6, zt), (rb_, zt), (rb_, sh + (rb_ - si)), (si, sh), (si, ch)]
            await B.revolve_profile(0, 0, house, body_name="Housing")
            await B.ex("solid.combine", target="Housing", tools=["Ring"], operation="join")
            # fluted grip
            sk = await B.sketch({"origin": [0, 0, zs], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
            await B.ex("sketch.circle.center", center=[hr_ + 0.35, 0], radius=P["flute_r"])
            await B.finish()
            await B.ex("solid.extrude", sketch=sk, distance=ht - zs + 0.5, operation="cut", targets=["Housing"],
                       name="Flute")
            await B.ex("solid.pattern.circular", features=["Flute"], axis="Z", count=P["flute_n"])
            # ---------- carrier ----------
            ha, hr = P["axle_head"], P["axle_r"]
            axle_names = []
            centres = []
            for i, (g, (c, _)) in enumerate(zip(gears, res)):
                if g.parent == -2:
                    dn, b = g.pins[0]
                    d = min(dn, POST_BODY_MAX_R); q = d * np.exp(1j * b)   # post body; its needle may sit up to 0.3 mm further out
                    pn = min(P["post_r"], P["spigot_in"] - P["spigot_gap"] - d)      # necked inside the spigot zone
                    sh = max(P["spigot_h"], P["neck_h"])
                    cp = P["relief_post"]
                    prof = [(0, 0), (pn - cp, 0), (pn, cp), (pn, sh), (P["post_r"], sh + P["post_r"] - pn),
                            (P["post_r"], zw0 + 0.6), (0, zw0 + 0.6)]
                    await B.revolve_profile(q.real, q.imag, prof, body_name=f"post{i}")
                    if P["post_offset_neck"]:
                        off = max(0.0, d + P["post_r"] - (P["spigot_in"] - P["spigot_gap"]))
                        qs = (d - off) * np.exp(1j * b)
                        stub = [(0, 0), (P["post_r"] - cp, 0), (P["post_r"], cp), (P["post_r"], sh + 1.0), (0, sh + 1.0)]
                        await B.revolve_profile(qs.real, qs.imag, stub, body_name=f"stub{i}")
                        await B.ex("solid.combine", target=f"post{i}", tools=[f"stub{i}"], operation="join")
                    axle_names.append(f"post{i}"); centres.append((q.real, q.imag))
                    continue
                ca = P["relief_axle"]
                prof = [(0, 0), (ha - ca, 0), (ha - ca / 2, ca / 2), (hr, ha - hr), (hr, zw0 + 0.6), (0, zw0 + 0.6)]
                await B.revolve_profile(c.real, c.imag, prof, body_name=f"axle{i}")
                axle_names.append(f"axle{i}"); centres.append((c.real, c.imag))
            web = web_outline(centres, web_edges(gears, [complex(x, y) for x, y in centres]))
            sk = await B.sketch({"origin": [0, 0, zw0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
            await B.ex("sketch.insert_dxf", text=poly_dxf(web), tolerance=0.002)
            await B.finish()
            await B.ex("solid.extrude", sketch=sk, distance=P["web_t"], body_name="Carrier")
            # finger knob: 45 deg cone out of the web over the axle nearest the centre, concave top
            kc = min((c for c in centres), key=lambda q: math.hypot(*q)) if P["knob_at_r"] is None else \
                min((c for c in centres), key=lambda q: abs(math.hypot(*q) - P["knob_at_r"]))
            zw1 = zw0 + P["web_t"]; pad = P["bar_w"] / 2 + 0.2; rk = P["knob_r"]   # starts inside the web pad (no coincident edges)
            zk = zw1 + (rk - pad) + P["knob_h"]
            dimple = [(rk - 0.8, zk), ] + [(rk * 0.75 * (1 - t), zk - P["knob_dimple"] * math.sin(math.pi / 2 * t))
                                          for t in np.linspace(0.15, 1.0, 7)]
            knob = [(0, zw1 - 0.5), (pad, zw1 - 0.5), (pad, zw1), (rk, zw1 + rk - pad), (rk, zk - 0.8)] + dimple
            await B.revolve_profile(kc[0], kc[1], knob, body_name="Knob")
            await B.ex("solid.combine", target="Carrier", tools=axle_names, operation="join")
            await B.ex("solid.combine", target="Carrier", tools=["Knob"], operation="join")
            if P["dust_floor"]:
                fl = dust_floor_outline(gears, res)
                for k, part in enumerate(getattr(fl, "geoms", [fl])):
                    sk = await B.sketch({"origin": [0, 0, 0], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
                    await B.ex("sketch.insert_dxf", text=poly_dxf(part), tolerance=0.002)
                    await B.finish()
                    await B.ex("solid.extrude", sketch=sk, distance=P["floor_t"], body_name=f"Floor{k}")
                    await B.ex("solid.combine", target="Carrier", tools=[f"Floor{k}"], operation="join")
                B.log.append({"dust_floor_area_mm2": round(fl.area, 1)})
            # needle holes (all gears, one sketch)
            holes = []
            for g, (c, _) in zip(gears, res):
                for d, beta in g.pins:
                    z = c + d * np.exp(1j * beta)
                    holes.append((z.real, z.imag))
            if holes:
                sk = await B.sketch({"origin": [0, 0, -1], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
                for x, y in holes:
                    await B.ex("sketch.circle.center", center=[x, y], radius=P["needle_hole_d"] / 2)
                await B.finish()
                # blind holes from below: every needle is pushed up until it bottoms out, so all
                # 14 tips sit at the same height (cut every wire to needle_depth + protrusion)
                await B.ex("solid.extrude", sketch=sk, distance=P["needle_depth"] + 1, operation="cut",
                           targets=gear_names + ["Carrier"])
            # ---------- checks + export ----------
            bodies = await B.call("inspect_design", {"bodies": True})
            interf = await B.call("execute", {"command": "inspect.interference", "params": {}})
            out = {}
            for fmt, cmd, ext in (("3mf", "file.export_3mf", "3mf"), ("stl", "file.export_stl", "stl"),
                                  ("step", "file.export_step", "step")):
                path = os.path.join(out_dir, f"spirographic_wdt_51mm.{ext}")
                kw = {"path": path}
                if fmt == "3mf": kw["quality"] = "fine"
                if fmt == "stl": kw["quality"] = "fine"
                out[fmt] = await B.ex(cmd, **kw)
            os.makedirs(os.path.join(out_dir, "bodies"), exist_ok=True)
            for b in [n for n in gear_names] + ["Housing", "Carrier"]:
                await B.ex("file.export_stl", path=os.path.join(out_dir, "bodies", f"{b}.stl"), bodies=[b], chord=0.01)
            await B.ex("file.save_as", path=os.path.join(out_dir, "spirographic_wdt_51mm.sc"))
            return B.log, bodies, interf, out


def _sign_of(gears, i):
    return getattr(gears[i], "hand", 1)


def _shift(e, dx, dy):
    if e[0] == "LINE":
        return ("LINE", (e[1][0] + dx, e[1][1] + dy), (e[2][0] + dx, e[2][1] + dy))
    if e[0] == "SPLINE":
        return ("SPLINE", [(x + dx, y + dy) for x, y in e[1]])
    return ("ARCC", e[1], e[2], e[3], dx, dy)


if __name__ == "__main__":
    design = json.load(open(sys.argv[1]))
    out_dir = sys.argv[2]
    log, bodies, interf, out = asyncio.run(build(design, out_dir))
    json.dump({"log": log, "interference": interf, "export": out}, open(os.path.join(out_dir, "build_log.json"), "w"), indent=1)
    print(json.dumps(interf, indent=1)[:3000])
    print(json.dumps(out, indent=1))
