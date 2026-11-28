// Render the how-to animation frame by frame in headless Chromium.
// usage: node capture.js <scene-dir> <out-dir> [step]
// Files are served from <scene-dir> through request interception (no web server).
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".stl": "application/octet-stream" };
(async () => {
  const [dir, out, stepArg] = process.argv.slice(2);
  const step = Number(stepArg || 1);
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
  const page = await browser.newPage({ viewport: { width: 800, height: 600 }, deviceScaleFactor: 1 });
  page.on("console", (m) => { if (m.type() === "error") console.error("page:", m.text()); });
  page.on("pageerror", (e) => console.error("pageerror:", e.message));
  await page.route("http://scene.local/**", (route) => {
    const rel = decodeURIComponent(new URL(route.request().url()).pathname);
    const file = path.join(dir, rel);
    if (!file.startsWith(path.resolve(dir)) || !fs.existsSync(file)) return route.fulfill({ status: 404, body: "" });
    route.fulfill({ status: 200, contentType: TYPES[path.extname(file)] || "application/octet-stream", body: fs.readFileSync(file) });
  });
  await page.goto("http://scene.local/index.html");
  await page.waitForFunction(() => window.ready === true, null, { timeout: 120000 });
  const frames = await page.evaluate(() => window.FRAMES);
  const el = await page.$("#wrap");
  let k = 0;
  for (let f = 0; f < frames; f += step) {
    await page.evaluate((f) => window.setFrame(f), f);
    await el.screenshot({ path: `${out}/f${String(k++).padStart(4, "0")}.png` });
  }
  console.log("frames", k);
  await browser.close();
})();
