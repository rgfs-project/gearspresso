"""Needle cut-to-length jig for 0.4 mm nozzle-cleaning needles (SolidCraft over MCP).

Snip the knurled handle off a needle, drop the bare wire into the hole for the protrusion you
want until it bottoms out, and snip it flush with the top. Every needle comes out
needle_depth + protrusion long; pushed up into its blind hole in Gearspresso until it stops,
each one sticks out exactly `protrusion` below the gears.

usage: python build_jig.py out_dir
"""
import asyncio, glob, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(__file__))
from build_cad import Builder, P

PROTRUSIONS = [14, 16, 18, 20]       # mm below the gears: pick about (basket depth - 5)
HOLE_D = 1.0                         # prints ~0.7-0.8: the 0.4 mm wire drops in freely
PITCH, DEPTH_Y = 11.0, 14.0
TEXT_H = 3.5


async def build(out_dir):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    cli = os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli") or \
        sorted(glob.glob(os.path.expanduser("~/.cache/solidcraft/cli/*/solidcraft-cli")))[-1]
    out_dir = os.path.abspath(out_dir); os.makedirs(out_dir, exist_ok=True)
    server = StdioServerParameters(command=cli, args=["mcp", "--headless", "--allow-path", out_dir], env=dict(os.environ))
    lengths = [P["needle_depth"] + p for p in PROTRUSIONS]
    H = max(lengths) + 1.5
    W = PITCH * len(PROTRUSIONS) + 4
    async with stdio_client(server) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            B = Builder(s)
            await B.ex("solid.box", length=W, width=DEPTH_Y, height=H, center=[0, 0, H / 2], body_name="NeedleJig")
            # holes: blind from the top, each exactly `length` deep
            for k, L in enumerate(lengths):
                x = (k - (len(lengths) - 1) / 2) * PITCH
                sk = await B.sketch({"origin": [0, 0, H], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
                await B.ex("sketch.circle.center", center=[x, 2.5], radius=HOLE_D / 2)
                await B.finish()
                await B.ex("solid.extrude", sketch=sk, distance=-L, operation="cut", targets=["NeedleJig"])
            # protrusion labels engraved on the top face, below each hole
            sk = await B.sketch({"origin": [0, 0, H], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]})
            for k, p in enumerate(PROTRUSIONS):
                x = (k - (len(PROTRUSIONS) - 1) / 2) * PITCH
                await B.ex("sketch.text", text=str(p), at=[x - 2.4, -4.6], height=TEXT_H)
            await B.finish()
            await B.ex("solid.extrude", sketch=sk, distance=-0.6, operation="cut", targets=["NeedleJig"])
            m = await B.call("measure", {})
            for ext, cmd in (("3mf", "file.export_3mf"), ("step", "file.export_step")):
                await B.ex(cmd, path=os.path.join(out_dir, f"needle_jig.{ext}"))
            await B.call("screenshot", {"axes": False, "grid": False,
                                        "camera": {"target": [0, 0, H / 2], "yaw": 0.5, "pitch": 0.75, "distance": 120}})
            return m, lengths, H, W


if __name__ == "__main__":
    m, lengths, H, W = asyncio.run(build(sys.argv[1]))
    print(json.dumps({"lengths_mm": lengths, "block_mm": [W, DEPTH_Y, H],
                      "volume_mm3": m["bodies"][0]["volume_mm3"]}, indent=1))
