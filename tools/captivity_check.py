"""Captivity test: can any part fall out of the print-in-place mechanism?

For each moving part (and the whole moving assembly), push it in every escape direction
and find, by bisection, how far it can travel before it collides with whatever is
supposed to hold it (SolidCraft exact interference). A finite "free play" means the part is
captive; free travel past LIMIT mm means it could fall out.

usage: python captivity_check.py cad/spirographic_wdt_51mm.sc [out.json]
JOBS=n runs the tests in n SolidCraft sessions side by side (about 1.5 GB each; default 1).
"""
import asyncio, glob, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(__file__))
from build_cad import Builder

LIMIT = 5.0      # mm: travelling this far without a collision = the part escapes
TOL = 0.02       # bisection resolution, mm

# gear bodies are named Gear<i>_<teeth>T by build_cad.py; take them from the bodies/ folder next to the
# design file, so the test follows whatever gear train was built (revision 4 default if it isn't there)
_bodies = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), "bodies") if len(sys.argv) > 1 else ""
GEARS = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(_bodies, "Gear*.stl"))) or \
    ["Gear1_12T", "Gear2_12T", "Gear3_14T", "Gear4_20T"]
MOVING = GEARS + ["Carrier"]
BODIES = MOVING + ["Housing"]


def tests():
    t = []
    for g in GEARS:
        t += [(f"{g} drops out the bottom", [g], [0, 0, -1]),
              (f"{g} lifts out the top", [g], [0, 0, 1])]
    t += [("Carrier pulled up (knob lifted)", ["Carrier"], [0, 0, 1]),
          ("Carrier pushed down (knob pressed)", ["Carrier"], [0, 0, -1]),
          ("Carrier slides sideways (x)", ["Carrier"], [1, 0, 0]),
          ("Carrier slides sideways (y)", ["Carrier"], [0, 1, 0])]
    t += [("Whole moving assembly drops out the bottom", MOVING, [0, 0, -1]),
          ("Whole moving assembly lifts out the top", MOVING, [0, 0, 1]),
          ("Whole moving assembly slides sideways (x)", MOVING, [1, 0, 0]),
          ("Whole moving assembly slides sideways (y)", MOVING, [0, 1, 0])]
    return t


async def collides(B, moved, d, dist):
    cp = (await B.ex("edit.checkpoint"))["checkpoint"]
    await B.ex("solid.move", bodies=moved, translate=[d[0] * dist, d[1] * dist, d[2] * dist])
    # only a moved part against one that stayed can be a new collision, so the other pairs are left out
    r = await B.ex("inspect.interference", bodies=moved, against=[b for b in BODIES if b not in moved])
    await B.ex("edit.restore_checkpoint", checkpoint=cp)
    assert not r.get("pairs_not_checked") and not r.get("skipped_pairs"), "a pair was left unchecked"
    hits = [(i["a"], i["b"], round(i.get("volume", i.get("volume_mm3", 0)), 4)) for i in r["interferences"]
            if (i["a"] in moved) != (i["b"] in moved)]      # moved part vs a part that stayed
    return hits


async def run(path, todo, full_check):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    cli = os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli") or \
        sorted(glob.glob(os.path.expanduser("~/.cache/solidcraft/cli/*/solidcraft-cli")))[-1]
    path = os.path.abspath(path)
    server = StdioServerParameters(command=cli, args=["mcp", "--headless", "--allow-path", os.path.dirname(path)],
                                   env=dict(os.environ))
    out = []
    async with stdio_client(server) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            B = Builder(s)
            await B.call("open", {"path": path})
            if full_check:
                base = await B.ex("inspect.interference")
                assert base["count"] == 0 and base["checked"] == len(BODIES), "parts overlap as printed"
            for name, moved, d in todo:
                far = await collides(B, moved, d, LIMIT)
                if not far:
                    out.append({"test": name, "captive": False, "free_play_mm": None, "held_by": []})
                    print(f"ESCAPES  {name}", flush=True)
                    continue
                lo, hi = 0.0, LIMIT
                while hi - lo > TOL:
                    mid = (lo + hi) / 2
                    if await collides(B, moved, d, mid): hi = mid
                    else: lo = mid
                held = await collides(B, moved, d, hi + 0.05)
                by = sorted({b if a in moved else a for a, b, _ in held})
                out.append({"test": name, "captive": True, "free_play_mm": round(hi, 2), "held_by": by})
                print(f"captive  {name}: free play {hi:.2f} mm, stopped by {', '.join(by)}", flush=True)
    return out


async def run_all(path, jobs):
    t = tests()
    parts = await asyncio.gather(*(run(path, t[k::jobs], k == 0) for k in range(jobs)))
    done = {r["test"]: r for p in parts for r in p}
    return [done[name] for name, _, _ in t]


if __name__ == "__main__":
    res = asyncio.run(run_all(sys.argv[1], int(os.environ.get("JOBS", 1))))
    ok = all(r["captive"] for r in res)
    print("ALL PARTS CAPTIVE" if ok else "SOME PART CAN FALL OUT")
    if len(sys.argv) > 2:
        json.dump({"limit_mm": LIMIT, "all_captive": ok, "tests": res}, open(sys.argv[2], "w"), indent=1)
