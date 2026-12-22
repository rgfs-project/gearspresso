// Still renders in headless Chromium. usage: node still.js <scene-dir with stl/, design.js, node_modules> <out-dir>
const { chromium } = require("playwright");
const fs = require("fs"), path = require("path");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".stl": "application/octet-stream" };
const VIEWS = { iso_top: { yaw: 0.45, pitch: 0.85, dist: 165, tz: 9, needles: false }, iso_bottom: { yaw: 0.45, pitch: -0.75, dist: 200, tz: 2 },
                bottom: { yaw: 0, pitch: -1.5699, dist: 150, needles: true }, side: { yaw: 0.3, pitch: 0.06, dist: 165, tz: 2, ghost: 0.25 } };
(async () => {
  const [dir, out] = process.argv.slice(2).map((p) => path.resolve(p));
  const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const p = await b.newPage({ viewport: { width: 960, height: 600 }, deviceScaleFactor: 2 });
  p.on("pageerror", (e) => console.error("pageerror:", e.message));
  await p.route("http://scene.local/**", (route) => {
    const f = path.join(dir, decodeURIComponent(new URL(route.request().url()).pathname));
    if (!f.startsWith(dir) || !fs.existsSync(f)) return route.fulfill({ status: 404, body: "" });
    route.fulfill({ status: 200, contentType: TYPES[path.extname(f)] || "application/octet-stream", body: fs.readFileSync(f) });
  });
  await p.goto("http://scene.local/still.html");
  await p.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
  for (const [n, v] of Object.entries(VIEWS)) {
    await p.evaluate((v) => window.shot(v), v);
    await (await p.$("#gl")).screenshot({ path: `${out}/${n}.png` });
  }
  await b.close();
})();
