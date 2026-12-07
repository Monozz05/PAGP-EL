// Phase 10 browser/rendering measurement of the real local application (no mock data).
// Usage (from frontend/): node tools/phase10-perf.mjs <label> [baseURL] [--headed]
// Writes ../docs/phase10/performance/<label>-<UTC stamp>.json. Measures rendering and UI
// responsiveness only; it never starts a solver job (the GET-only evidence server is used).
import { chromium } from '@playwright/test';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const label = process.argv[2] ?? 'run';
const base = process.argv[3] && !process.argv[3].startsWith('--') ? process.argv[3] : 'http://127.0.0.1:4173';
const headed = process.argv.includes('--headed');
const viewport = { width: 1440, height: 900 };
const stamp = new Date().toISOString().replace(/[-:]/g, '').replace(/\.\d+Z$/, 'Z');
const outDir = path.resolve('../docs/phase10/performance');
await mkdir(outDir, { recursive: true });

const browser = await chromium.launch({ channel: 'chrome', headless: !headed });
const context = await browser.newContext({ viewport });
await context.addInitScript(() => {
  window.__longTasks = [];
  try {
    new PerformanceObserver(list => { for (const e of list.getEntries()) window.__longTasks.push([e.startTime, e.duration]); })
      .observe({ type: 'longtask', buffered: true });
  } catch { /* longtask unsupported */ }
});
const page = await context.newPage();
const errors = [];
page.on('pageerror', e => errors.push(e.message));

const stats = values => {
  if (!values.length) return null;
  const s = [...values].sort((a, b) => a - b);
  const q = p => s[Math.min(s.length - 1, Math.floor(s.length * p))];
  const mean = s.reduce((a, b) => a + b, 0) / s.length;
  return { samples: s.length, median_ms: q(0.5), p95_ms: q(0.95), p99_ms: q(0.99), max_ms: s[s.length - 1], mean_ms: mean };
};
const now = () => page.evaluate(() => performance.now());
const longTasksSince = t => page.evaluate(t0 => window.__longTasks.filter(([s]) => s >= t0), t);
const heap = () => page.evaluate(() => performance.memory ? { used_mb: performance.memory.usedJSHeapSize / 2 ** 20, total_mb: performance.memory.totalJSHeapSize / 2 ** 20 } : null);
const cityReady = () => page.waitForFunction(() => (window.waveTwinCity?.snapshot().drawCalls ?? 0) > 0, null, { timeout: 120000 });

async function navigation(name, extra = {}) {
  // Warm-up orbit is excluded; three measured orbit repeats of 2.5 s each.
  await page.evaluate(() => window.waveTwinCity.orbit(700));
  const repeats = [];
  for (let i = 0; i < 3; i++) {
    await page.evaluate(() => window.waveTwinCity.resetMetrics());
    const t0 = await now();
    await page.evaluate(() => window.waveTwinCity.orbit(2500));
    const snap = await page.evaluate(() => window.waveTwinCity.snapshot());
    const lt = await longTasksSince(t0);
    repeats.push({ rendered_frames: snap.frames, elapsed_ms: snap.elapsedMs, frame_interval: stats(snap.frameTimesMs),
      draw_calls: snap.drawCalls, triangles: snap.triangles, geometries: snap.geometries, textures: snap.textures,
      pixel_ratio: snap.pixelRatio, canvas: snap.canvas, long_tasks: lt.length, long_task_ms: lt.reduce((a, [, d]) => a + d, 0) });
  }
  await page.evaluate(() => window.waveTwinCity.resetMetrics());
  await page.waitForTimeout(1500);
  const idle = await page.evaluate(() => window.waveTwinCity.snapshot().frames);
  const adapter = await page.evaluate(() => window.waveTwinCity.snapshot().adapter);
  return { name, adapter, orbit_repeats: repeats, idle_rendered_frames_1500ms: idle, heap: await heap(), ...extra };
}

const results = [];
async function scenario(name, fn) {
  const before = errors.length;
  try { results.push(await fn()); }
  catch (e) { results.push({ name, failed: String(e.message ?? e).split('\n')[0] }); }
  results[results.length - 1].page_errors = errors.slice(before);
  console.log(name, results[results.length - 1].failed ? 'FAILED ' + results[results.length - 1].failed : 'ok');
}

await scenario('initial-application-load', async () => {
  const t0 = Date.now();
  await page.goto(base + '/', { waitUntil: 'load' });
  const loadMs = Date.now() - t0;
  await page.waitForLoadState('networkidle');
  const idleMs = Date.now() - t0;
  const resources = await page.evaluate(() => performance.getEntriesByType('resource')
    .filter(r => r.initiatorType === 'script' || r.name.endsWith('.js') || r.name.endsWith('.css'))
    .map(r => ({ name: new URL(r.name).pathname, kb: r.transferSize / 1024 })));
  return { name: 'initial-application-load', url: '/', load_event_ms: loadMs, network_idle_ms: idleMs,
    script_and_css_kb: resources.reduce((a, r) => a + r.kb, 0), resources, heap: await heap() };
});

await scenario('b1-scene-navigation', async () => {
  const t0 = Date.now();
  await page.goto(base + '/?workspace=static');
  await cityReady();
  return navigation('b1-scene-navigation', { scene_ready_ms: Date.now() - t0 });
});

await scenario('b2-scene-navigation', async () => {
  const t0 = Date.now();
  await page.getByLabel('Urban scene').selectOption('bengaluru-indiranagar-1200');
  await page.waitForTimeout(300);
  await cityReady();
  await page.waitForFunction(() => window.waveTwinCity.snapshot().triangles > 40000, null, { timeout: 120000 });
  return navigation('b2-scene-navigation', { scene_switch_ready_ms: Date.now() - t0 });
});

await scenario('b2-street-level', async () => {
  await page.getByRole('button', { name: 'Street', exact: true }).first().click();
  await page.waitForTimeout(1500);
  return navigation('b2-street-level');
});

await scenario('dynamic-recorded-playback', async () => {
  const t0 = Date.now();
  // Same recording as the before-measurement (it was then the default); pinned via deep link.
  const run = process.env.PERF_DYNAMIC_RUN ?? 'dynamic-8f003da0ec694181';
  await page.goto(base + '/?workspace=dynamic&run=' + run);
  await cityReady();
  const readyMs = Date.now() - t0;
  await page.waitForFunction(() => window.waveTwinDynamic?.().runId, null, { timeout: 60000 });
  const start = await page.evaluate(() => window.waveTwinDynamic());
  await page.evaluate(() => window.waveTwinCity.resetMetrics());
  const tl = await now();
  await page.getByRole('button', { name: /^Play recording$/ }).first().click();
  await page.waitForTimeout(5000);
  const end = await page.evaluate(() => window.waveTwinDynamic());
  const snap = await page.evaluate(() => window.waveTwinCity.snapshot());
  const lt = await longTasksSince(tl);
  await page.getByRole('button', { name: /^Pause/ }).first().click().catch(() => {});
  return { name: 'dynamic-recorded-playback', ready_ms: readyMs, run_id: start.runId, start_index: start.index, end_index: end.index,
    cache_frames: end.cacheFrames, rendered_frames_5s: snap.frames, frame_interval: stats(snap.frameTimesMs), draw_calls: snap.drawCalls,
    long_tasks: lt.length, long_task_ms: lt.reduce((a, [, d]) => a + d, 0), heap: await heap() };
});

await scenario('coverage-b2-rendering', async () => {
  const t0 = Date.now();
  await page.goto(base + '/?workspace=coverage');
  await cityReady();
  await page.waitForFunction(() => window.waveTwinCoverage?.textureBytes > 0, null, { timeout: 120000 });
  const cov = await page.evaluate(() => window.waveTwinCoverage);
  return navigation('coverage-b2-rendering', { ready_ms: Date.now() - t0, coverage: cov });
});

await scenario('experiment-results-loading', async () => {
  const t0 = Date.now();
  await page.goto(base + '/?workspace=experiments');
  await page.getByText('p9-final-v2', { exact: true }).first().click();
  await page.getByRole('table').first().waitFor({ timeout: 60000 });
  const tableMs = Date.now() - t0;
  const lt = await longTasksSince(0);
  return { name: 'experiment-results-loading', first_table_ms: tableMs, long_tasks: lt.length, long_task_ms: lt.reduce((a, [, d]) => a + d, 0), heap: await heap() };
});

await scenario('gpu-profiler-open', async () => {
  const t0 = Date.now();
  await page.goto(base + '/?workspace=gpu');
  const direct = await page.getByRole('heading', { name: /GPU Profiler/i }).first().waitFor({ timeout: 8000 }).then(() => true).catch(() => false);
  if (!direct) {
    await page.goto(base + '/?workspace=research');
    await page.getByRole('button', { name: 'GPU Profiler' }).first().click();
    await page.getByText(/telemetry|benchmark/i).first().waitFor({ timeout: 30000 });
  }
  return { name: 'gpu-profiler-open', route: direct ? '/?workspace=gpu' : '/?workspace=research (toggle)', open_ms: Date.now() - t0, heap: await heap() };
});

await scenario('workspace-switching', async () => {
  const sequence = ['static', 'coverage', 'experiments', 'research', 'static'];
  const times = [];
  for (const w of sequence) {
    const t0 = Date.now();
    await page.goto(base + '/?workspace=' + w);
    if (w === 'experiments') await page.getByText('p9-final-v2', { exact: true }).first().waitFor();
    else if (w === 'research') await page.waitForTimeout(0).then(() => page.locator('canvas').first().waitFor({ timeout: 60000 }));
    else await cityReady();
    times.push({ workspace: w, ready_ms: Date.now() - t0 });
  }
  return { name: 'workspace-switching', mode: 'full page navigation per workspace', times, heap: await heap() };
});

await scenario('in-app-workspace-switching', async () => {
  // Shell only: client-side navigation through the sidebar (no page reload).
  await page.goto(base + '/');
  const nav = page.getByRole('navigation', { name: 'Workspaces' });
  if (!(await nav.count())) return { name: 'in-app-workspace-switching', unavailable_reason: 'No application shell navigation in this build' };
  await page.getByRole('heading', { name: 'WAVE TWIN', level: 1 }).waitFor({ timeout: 30000 });
  const sequence = [['Scene Studio', 'city'], ['Coverage Analysis', 'city'], ['Experiments', 'table'], ['Results & Analytics', 'img'],
    ['GPU Profiler', 'table'], ['Project Library', 'table'], ['Scene Studio', 'city'], ['Overview', 'heading']];
  const times = [];
  for (const [label, ready] of sequence) {
    const t0 = Date.now();
    await nav.getByRole('link', { name: label, exact: true }).click();
    if (ready === 'city') await cityReady();
    else if (ready === 'table') await page.locator('.wt-main table').first().waitFor({ timeout: 60000 });
    else if (ready === 'img') await page.locator('.wt-main img').first().waitFor({ timeout: 60000 });
    else await page.getByRole('heading', { name: 'WAVE TWIN', level: 1 }).waitFor({ timeout: 60000 });
    times.push({ workspace: label, ready_ms: Date.now() - t0 });
  }
  return { name: 'in-app-workspace-switching', mode: 'client-side sidebar navigation', times, heap: await heap() };
});

const info = { label, base, headed, viewport, captured_at: new Date().toISOString(), browser: browser.version(),
  note: 'Rendering/UI measurements only. Render callbacks (rendered_frames) are counted from the renderer; they are not presented display frames. Not solver throughput.' };
await writeFile(path.join(outDir, `${label}-${stamp}.json`), JSON.stringify({ ...info, results }, null, 2));
await browser.close();
console.log(path.join(outDir, `${label}-${stamp}.json`));
