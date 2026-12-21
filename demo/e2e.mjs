// Browser test for the built demo site.
// Serves the site, opens it in a real browser, runs the model on every sample
// image, and checks the boxes against the ones the Python model found
// (samples.json). Fails on any console error or mismatch.
//
//   node e2e.mjs ../_site            (Chromium from `npx playwright install`)
//   BROWSER_CHANNEL=msedge node e2e.mjs ../_site
import { createReadStream, existsSync, statSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { createServer } from "node:http";
import { extname, join, resolve } from "node:path";

import { chromium } from "playwright";

import { matchBoxes } from "./detect.js";

const MIN_IOU = 0.9;
const MAX_SCORE_GAP = 0.01;
// A box this close to the 0.25 threshold may show up on one side only.
const EDGE_MARGIN = 0.01;

const root = resolve(process.argv[2] ?? "../_site");
const types = { ".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".json": "application/json", ".onnx": "application/octet-stream" };

const server = createServer((req, res) => {
  const path = decodeURIComponent(new URL(req.url, "http://x").pathname);
  let file = join(root, path === "/" ? "index.html" : path);
  if (!file.startsWith(root) || !existsSync(file) || statSync(file).isDirectory()) {
    res.writeHead(404).end();
    return;
  }
  res.writeHead(200, { "content-type": types[extname(file)] ?? "application/octet-stream" });
  createReadStream(file).pipe(res);
});
await new Promise((r) => server.listen(0, "127.0.0.1", r));
const url = `http://127.0.0.1:${server.address().port}/`;

const samples = JSON.parse(await readFile(join(root, "samples.json"), "utf8"));
const browser = await chromium.launch(process.env.BROWSER_CHANNEL ? { channel: process.env.BROWSER_CHANNEL } : {});
const failures = [];
try {
  const page = await browser.newPage({ viewport: { width: 1200, height: 1000 } });
  page.on("console", (m) => m.type() === "error" && failures.push(`console: ${m.text()}`));
  page.on("pageerror", (e) => failures.push(`page error: ${e.message}`));
  await page.goto(url);
  await page.evaluate(() => window.__demo.ready);

  for (const [i, item] of samples.items.entries()) {
    const got = await page.evaluate((k) => window.__demo.detectSample(k), i);
    const m = matchBoxes(got, item.expected, MIN_IOU);
    const gaps = m.pairs.map((p) => Math.abs(p.got.score - p.want.score));
    const worstGap = gaps.length ? Math.max(...gaps) : 0;
    const worstIou = m.pairs.length ? Math.min(...m.pairs.map((p) => p.iou)) : 1;
    const hard = [...m.unmatchedGot, ...m.unmatchedWant].filter((b) => b.score > samples.conf + EDGE_MARGIN);
    const ok = worstGap <= MAX_SCORE_GAP && hard.length === 0;
    console.log(
      `${ok ? "ok  " : "FAIL"} ${item.name}: ${got.length} boxes in browser, ${item.expected.length} in Python, ` +
        `worst IoU ${worstIou.toFixed(3)}, worst score gap ${worstGap.toFixed(3)}, unmatched ${m.unmatchedGot.length + m.unmatchedWant.length}`,
    );
    if (!ok) {
      const fmt = (b) => `${b.cls}@${b.score.toFixed(3)} [${[b.x1, b.y1, b.x2, b.y2].map((v) => v.toFixed(1)).join(", ")}]`;
      console.log(`     only in browser: ${m.unmatchedGot.map(fmt).join("; ") || "-"}`);
      console.log(`     only in Python:  ${m.unmatchedWant.map(fmt).join("; ") || "-"}`);
      failures.push(`${item.name} differs from Python`);
    }
  }

  // The page itself: a sample is open and the summary sentence is filled in.
  const summary = await page.textContent("#summary");
  if (!/labelled defect/.test(summary ?? "")) failures.push(`summary not shown: "${summary}"`);
  const rows = await page.locator("#scoreRows tr").count();
  if (rows !== 2) failures.push(`expected 2 score rows, found ${rows}`);
  await page.screenshot({ path: "e2e-desktop.png", fullPage: true });
  await page.setViewportSize({ width: 390, height: 900 });
  await page.screenshot({ path: "e2e-mobile.png", fullPage: true });
} finally {
  await browser.close();
  server.close();
}

if (failures.length) {
  console.error(`\n${failures.length} problem(s):\n${failures.join("\n")}`);
  process.exit(1);
}
console.log(`\nAll ${samples.items.length} sample images match the Python model.`);
