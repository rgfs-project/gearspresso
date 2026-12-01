"""Raster-render a design from above and below in headless SolidCraft, from mesh files.

SolidCraft's CPU render profile caps a scene at 262144 triangles, so pass body STLs decimated to
fit (revision 5: cad/bodies/*.stl decimated with trimesh's simplify_quadric_decimation to about
258k triangles in total: Housing 80k, Carrier 58k, each gear 30k).

usage: python render_mesh.py <out_dir> <dir with *.stl>   ->  out_dir/top.png, out_dir/bottom.png
The renders in renders/alt_rev5_*.png were then framed and toned to match the older renders.
"""
import asyncio, glob, json, os, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

out_dir, mesh_dir = (os.path.abspath(p) for p in sys.argv[1:3])
CLI = os.environ.get("SOLIDCRAFT_CLI") or \
    sorted(glob.glob(os.path.expanduser("~/.cache/solidcraft/cli/*/**/solidcraft-cli"), recursive=True))[-1]
VIEWS = (("top", 0.62), ("bottom", -0.62))      # camera pitch, rad; yaw -90 deg, 210 mm away, 30 deg fov


async def main():
    os.makedirs(out_dir, exist_ok=True)
    srv = StdioServerParameters(command=CLI, args=["mcp", "--headless", "--allow-path", out_dir, "--allow-path", mesh_dir],
                                env=dict(os.environ))
    async with stdio_client(srv) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()

            async def ex(cmd, params):
                res = await s.call_tool("call_command", {"id": cmd, "params": params})
                text = "".join(getattr(c, "text", "") for c in res.content)
                if res.is_error:
                    raise RuntimeError(f"{cmd}: {text[:600]}")
                return text

            for f in sorted(glob.glob(os.path.join(mesh_dir, "*.stl"))):
                await ex("file.insert_mesh", {"path": f})
            for name, pitch in VIEWS:
                await ex("render.camera.set", {"camera": {"target": [0, 0, 10], "yaw": -1.5708, "pitch": pitch,
                                                          "distance": 210, "fov": 0.5236}})
                st = await ex("render.start", {})          # raster; progressive and sky environments are not supported headless
                job = json.loads(st[st.find("{"):]).get("job")
                for _ in range(400):
                    q = await ex("render.status", {"job": job})
                    d = json.loads(q[q.find("{"):])
                    if d.get("frame") or d.get("error"):
                        break
                    await asyncio.sleep(2)
                if d.get("error"):
                    raise RuntimeError(f"render {name}: {d['error']}")
                await ex("render.export", {"path": os.path.join(out_dir, f"{name}.png"), "overwrite": True})
                print("wrote", os.path.join(out_dir, f"{name}.png"), flush=True)


asyncio.run(main())
