// Phase 10 UI audit capture: real local application, GET-only evidence server.
// Usage (from frontend/): node tools/phase10-audit.mjs <outdir> [baseURL] [--shell] [--sizes=WxH,...]
// Without --shell: the original pre-Phase 10 entry points (kept for the before/after comparison).
import { chromium } from '@playwright/test';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const shell = process.argv.includes('--shell');
const pages = shell ? [
  ['overview', '/'], ['demos', '/?workspace=demos'], ['scene-b1', '/?workspace=scene'],
  ['scene-b2', '/?workspace=scene&scene=bengaluru-indiranagar-1200&camera=top'], ['dynamic', '/?workspace=dynamic'],
  ['research', '/?workspace=research'], ['coverage', '/?workspace=coverage'], ['comparison', '/?workspace=comparison'],
  ['experiments', '/?workspace=experiments'], ['results', '/?workspace=results'], ['gpu', '/?workspace=gpu'],
  ['library', '/?workspace=library'], ['settings', '/?workspace=settings'], ['validation', '/?workspace=validation'],
] : [
  ['dynamic', '/'], ['static', '/?workspace=static'], ['research', '/?workspace=research'],
  ['coverage', '/?workspace=coverage'], ['experiments', '/?workspace=experiments'], ['validation', '/?workspace=validation'],
];
const sizesArg = process.argv.find(a => a.startsWith('--sizes='));
const sizes = sizesArg ? sizesArg.slice(8).split(',').map(s => s.split('x').map(Number)) : [[1440, 900], [1280, 720]];
const positional = process.argv.slice(2).filter(a => !a.startsWith('--'));
const out = path.resolve(positional[0] ?? '../docs/phase10/screenshots/before');
const base = positional[1] ?? 'http://127.0.0.1:4173';
await mkdir(out, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome' });
const report = [];
for (const [w, h] of sizes) {
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('console', m => { if (m.type() === 'error') errors.push('console: ' + m.text()); });
  for (const [name, url] of pages) {
    errors.length = 0;
    const t0 = Date.now();
    await page.goto(base + url, { waitUntil: 'networkidle' }).catch(e => errors.push('goto: ' + e.message));
    await page.waitForTimeout(4000);
    const metrics = await page.evaluate(() => ({ scroll: document.documentElement.scrollWidth, inner: innerWidth,
      scrollH: document.documentElement.scrollHeight, innerH: innerHeight, title: document.title,
      overflowing: [...document.querySelectorAll('.wt-main *')].filter(e => e.scrollWidth > e.clientWidth + 2 && getComputedStyle(e).overflowX === 'visible' && e.getBoundingClientRect().right > innerWidth + 1).slice(0, 5).map(e => e.className?.toString?.() || e.tagName),
      graphics: window.waveTwinGraphics?.info ?? null }));
    const file = `${name}-${w}x${h}.png`;
    await page.screenshot({ path: path.join(out, file) });
    report.push({ name, url, viewport: [w, h], load_and_settle_ms: Date.now() - t0, file, errors: [...errors], ...metrics });
  }
  await page.close();
}
await browser.close();
await writeFile(path.join(out, 'audit.json'), JSON.stringify({ captured_at: new Date().toISOString(), base, report }, null, 2));
console.log(JSON.stringify(report.map(r => [r.name, r.viewport.join('x'), r.load_and_settle_ms, r.scroll > r.inner ? 'H-OVERFLOW' : 'ok', r.errors.length]), null, 0));
