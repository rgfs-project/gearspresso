"""Minimal SolidCraft MCP client: run a list of tool calls in one headless session."""
import asyncio, json, os, shutil, glob, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

async def run(calls, allow=None):
    cli = os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli") or \
        (sorted(glob.glob(os.path.expanduser("~/.cache/solidcraft/cli/*/**/solidcraft-cli"), recursive=True)) or [None])[-1]
    cmd, args = (cli, ["mcp", "--headless"]) if cli else ("uvx", ["solidcraft", "mcp", "--headless"])
    for a in (allow or []):
        args += ["--allow-path", a]
    server = StdioServerParameters(command=cmd, args=args, env=dict(os.environ))
    out = []
    async with stdio_client(server) as (r, w):
        async with ClientSession(r, w) as s:
            info = await s.initialize()
            for name, a in calls:
                if name == "__tools__":
                    t = await s.list_tools()
                    out.append([(x.name, x.description[:300], json.dumps(x.input_schema)[:400]) for x in t.tools])
                    continue
                save = a.pop("_save", None) if isinstance(a, dict) else None
                res = await s.call_tool(name, a)
                txt = ""
                for c in res.content:
                    if getattr(c, "type", "") == "image" and save:
                        import base64
                        open(save, "wb").write(base64.b64decode(c.data)); txt += f"<image saved {save}>"
                    else:
                        txt += getattr(c, "text", f"<{c.type}>") + "\n"
                out.append({"tool": name, "error": res.is_error, "text": txt})
    return info, out

if __name__ == "__main__":
    calls = json.load(open(sys.argv[1]))
    info, out = asyncio.run(run(calls, sys.argv[2:]))
    for o in out:
        print(json.dumps(o, indent=1)[:int(1e6)])
