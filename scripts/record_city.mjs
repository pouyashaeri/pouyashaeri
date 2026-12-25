// Copyright (c) 2026 Pouya Shaeri. All rights reserved. See LICENSE.
// Records the real Three.js Commit City page (headless browser) into PNG frames for the README animation.
// usage: node scripts/record_city.mjs <url> <outDir> [frames] [channel]
import { chromium } from 'playwright';
import fs from 'node:fs';

const [url, outDir, nArg, channel] = process.argv.slice(2);
const N = +(nArg || 48);
fs.mkdirSync(outDir, { recursive: true });
const browser = await chromium.launch({
  channel: channel || undefined,
  args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--disable-gpu-sandbox'],
});
const page = await browser.newPage({ viewport: { width: 1100, height: 650 }, deviceScaleFactor: 1.6 });
page.on('pageerror', e => console.error('page error:', e.message));
await page.goto(url, { waitUntil: 'networkidle' });
await page.waitForFunction(() => window.__ready && window.__frame, null, { timeout: 120000 });
for (let i = 0; i < N; i++) {
  await page.evaluate(([i, n]) => window.__frame(i, n), [i, N]);
  await page.screenshot({ path: `${outDir}/f${String(i).padStart(3, '0')}.png` });
  if (i % 8 === 0) console.log(`frame ${i + 1}/${N}`);
}
await browser.close();
