// Phase 10 final screenshots and navigation recording from the real local application.
// Usage (from frontend/): node tools/phase10-screenshots.mjs <outdir> [baseURL] [--video] [--only=<prefix>]
// Every view opens an existing recording; nothing is computed. Writes manifest.json beside the images.
import { chromium } from '@playwright/test';
import { mkdir, writeFile, readFile } from 'node:fs/promises';
import path from 'node:path';
import { Buffer } from 'node:buffer';

const args = process.argv.slice(2);
const positional = args.filter((a) => !a.startsWith('--'));
const out = path.resolve(positional[0] ?? '../docs/phase10/screenshots/final');
const base = positional[1] ?? 'http://127.0.0.1:4173';
const B2 = 'bengaluru-indiranagar-1200';
await mkdir(out, { recursive: true });
const browser = await chromium.launch({ channel: 'chrome' });
const viewport = { width: 1440, height: 900 };

const cityReady = (page, minTriangles = 1) =>
  page.waitForFunction((n) => (window.waveTwinCity?.snapshot().drawCalls ?? 0) > 0 && (window.waveTwinCity?.snapshot().triangles ?? 0) >= n, minTriangles, { timeout: 120000 });
const settle = (page, ms = 2500) => page.waitForTimeout(ms);
const researchReady = async (page) => {
  await page.locator('.research-empty').waitFor({ state: 'detached', timeout: 60000 }).catch(() => {});
  await page.locator('canvas').first().waitFor({ timeout: 60000 });
  await settle(page, 3500);
};

const shots = [
  ['01-overview', '/', 'Overview: scenes, evidence, quick actions', async (p) => { await p.getByText('Recent research recordings').waitFor(); await settle(p, 2000); }],
  ['02-demonstrations', '/?workspace=demos', 'Eleven verified demonstrations', async (p) => { await p.getByText('Recording available').nth(10).waitFor({ timeout: 30000 }); }],
  ['03-scene-b1', '/?workspace=scene', 'Scene Studio, B1 perspective', async (p) => { await cityReady(p); await settle(p); }],
  ['04-scene-b1-selection', '/?workspace=scene', 'B1 building selected in the inspector', async (p) => {
    await cityReady(p);
    await p.locator('details:has(> summary:has-text("Buildings")) .tree-item').nth(2).click();
    await settle(p);
  }],
  ['05-scene-b2-aerial', `/?workspace=scene&scene=${B2}&camera=top`, 'B2 aerial (top-down)', async (p) => { await cityReady(p, 40000); await settle(p, 4000); }],
  ['06-scene-b2-street', `/?workspace=scene&scene=${B2}&camera=street`, 'B2 street level', async (p) => { await cityReady(p, 40000); await settle(p, 4000); }],
  ['07-scene-b2-perspective', `/?workspace=scene&scene=${B2}`, 'B2 perspective with scaled shadow frustum', async (p) => { await cityReady(p, 40000); await settle(p, 4000); }],
  ['08-scene-b2-static-solve', `/?workspace=scene&scene=${B2}&run=p8-b2-static-verified`, 'Recorded B2 static full-recomputation paths', async (p) => { await cityReady(p, 40000); await p.getByText('Static solve complete').waitFor({ timeout: 60000 }).catch(() => {}); await settle(p, 4000); }],
  ['09-immersive-b2', `/?workspace=scene&scene=${B2}&camera=top`, 'Immersive viewport (Esc exits)', async (p) => {
    await cityReady(p, 40000);
    await p.getByRole('button', { name: 'Immersive viewport (Esc to exit)' }).click();
    await settle(p, 4000);
  }],
  ['10-dynamic-b2-replay', '/?workspace=dynamic&run=p8-b2-intersection-recorded', 'Dynamic B2 intersection replay (recorded frames), follow camera on the recorded vehicle', async (p) => {
    await cityReady(p, 40000);
    await p.getByRole('button', { name: 'Entities', exact: true }).click();
    await p.getByRole('button', { name: /turn-car/ }).first().click();
    await p.getByRole('button', { name: 'Follow vehicle', exact: true }).click();
    await p.getByRole('button', { name: 'Play recording', exact: true }).click();
    await settle(p, 3000);
    await p.getByRole('button', { name: 'Pause playback', exact: true }).click();
    await settle(p, 1000);
  }],
  ['11-research-los-obstruction', '/?workspace=research&run=p3-los-obstruction-refit-k4-20261206T164652Z&frame=6', 'REFIT frame 6: reused LOS path fails validation while blocked (0 paths, no FULL call)', researchReady],
  ['12-research-full-fallback', '/?workspace=research&run=p3-los-obstruction-refit-k4-20261206T164652Z&frame=4', 'REFIT frame 4: periodic refresh recomputed by FULL and labelled', researchReady],
  ['13-research-discover', '/?workspace=research&run=p4-p4-reflection-entry-discover-k4-r0-20261206T181430Z&frame=7', 'DISCOVER frame 7: reflection found without a FULL call (2 paths)', researchReady],
  ['14-research-b2-multireceiver', '/?workspace=research&run=p8-b2-r16-v8-adapt-cuda-0-20261207T050430Z&frame=2', 'B2 16 receivers, ADAPT/CUDA frame 2: FULL fallback, near-grazing outside verified reuse domain', async (p) => { await researchReady(p); await settle(p, 3000); }],
  ['15-coverage-b2', '/?workspace=coverage&map=p8-coverage-multi-20261207T053548Z', 'B2 native coverage, two transmitters, 5 m cells', async (p) => { await p.waitForFunction(() => window.waveTwinCoverage?.textureBytes > 0, null, { timeout: 120000 }); await settle(p, 3000); }],
  ['16-coverage-b1', '/?workspace=coverage&map=p8-baseline-coverage', 'B1 native coverage', async (p) => { await p.waitForFunction(() => window.waveTwinCoverage?.textureBytes > 0, null, { timeout: 120000 }); await settle(p, 3000); }],
  ['17-comparison', '/?workspace=comparison', 'Strict FULL pairing in Method Comparison', async (p) => {
    await p.getByRole('textbox', { name: 'Search scenario groups' }).fill('LOS blockage');
    await p.getByRole('button', { name: /LOS blockage and restoration/ }).click();
    await p.getByRole('radio', { name: 'Method recording p3-los-obstruction-refit-k4-20261206T164652Z' }).check();
    await p.getByRole('radio', { name: 'Reference recording p3-los-obstruction-full-20261206T164652Z' }).check();
    await settle(p, 800);
  }],
  ['18-experiments', '/?workspace=experiments&plan=p9-final-v2', 'Experiments with evidence roles', async (p) => { await p.getByRole('button', { name: 'Inspect t0000', exact: true }).waitFor({ timeout: 60000 }); }],
  ['19-experiments-filtered', '/?workspace=experiments&plan=p9-final-v2', 'Server-side filters: CUDA, 16 receivers', async (p) => {
    await p.getByRole('button', { name: 'Inspect t0000', exact: true }).waitFor({ timeout: 60000 });
    await p.getByRole('combobox', { name: 'Filter Backend' }).selectOption('CUDA');
    await p.getByRole('combobox', { name: 'Filter Receivers' }).selectOption('16');
    await p.locator('.experiment-pagination').getByText(/matching/).waitFor();
  }],
  ['20-experiments-trial', '/?workspace=experiments&plan=p9-final-v2&trial=t0253', 'Trial inspector (recorded configuration)', async (p) => {
    await p.locator('.experiment-inspector dl').waitFor({ timeout: 60000 });
    await p.locator('.experiment-inspector').scrollIntoViewIfNeeded();
    await settle(p, 800);
  }],
  ['21-results-accuracy', '/?workspace=results&section=accuracy', 'Finding: electromagnetic accuracy against FULL', async (p) => { await p.waitForFunction(() => [...document.querySelectorAll('.res-figure img')].every((i) => i.complete && i.naturalWidth > 0)); await settle(p, 800); }],
  ['22-results-claims', '/?workspace=results&view=claims', 'Claims register (verbatim)', async (p) => { await p.locator('.res-claim').nth(19).waitFor(); }],
  ['23-results-backend', '/?workspace=results&section=backend', 'Finding: CPU and custom CUDA', async (p) => { await p.waitForFunction(() => [...document.querySelectorAll('.res-figure img')].every((i) => i.complete && i.naturalWidth > 0)); await settle(p, 800); }],
  ['24-gpu-profiler', '/?workspace=gpu', 'GPU Profiler: live vs historical, operation-level', async (p) => { await p.getByText(/Sampled /).first().waitFor({ timeout: 30000 }); await settle(p, 800); }],
  ['25-library', '/?workspace=library', 'Project Library, bounded pages', async (p) => { await p.locator('.wt-pager').waitFor(); }],
  ['26-settings', '/?workspace=settings', 'Settings', async (p) => { await p.getByText('Backend connection').waitFor(); }],
  ['27-api-offline', '/', 'API unavailable: explicit banner, no substituted data', async (p) => { await p.getByText('Local API unavailable.').waitFor({ timeout: 30000 }); await settle(p, 500); }, { offline: true }],
];

const manifestPath = path.join(out, 'manifest.json');
const manifest = await readFile(manifestPath, 'utf8').then((s) => JSON.parse(s).shots).catch(() => []);
const upsert = (entry) => { const i = manifest.findIndex((m) => m.file === entry.file); if (i >= 0) manifest[i] = entry; else manifest.push(entry); };
const writeManifest = () => writeFile(manifestPath, JSON.stringify({ base, browser: 'Chrome (Playwright)', note: 'Real local application and recorded evidence; nothing computed for these captures.', shots: [...manifest].sort((x, y) => x.file.localeCompare(y.file)) }, null, 2));
const only = (args.find((a) => a.startsWith('--only=')) ?? '').slice(7); // e.g. --only=17, or --only=none with --video
for (const [name, url, caption, prepare, options = {}] of shots) {
  if (only && !name.startsWith(only)) continue;
  const context = await browser.newContext({ viewport });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  if (options.offline) await page.route('**/api/**', (r) => r.abort());
  const t0 = Date.now();
  let status = 'captured';
  try {
    await page.goto(base + url, { waitUntil: 'load' });
    await prepare(page);
    // Capture only after the shell has its real connection state (never the transient "Connecting").
    await page.waitForFunction(() => !(document.querySelector('.wt-mode')?.textContent ?? '').includes('Connecting'), null, { timeout: 30000 });
  } catch (e) {
    status = 'incomplete: ' + String(e.message ?? e).split('\n')[0];
  }
  const file = `${name}.png`;
  await page.screenshot({ path: path.join(out, file) });
  upsert({ file, url, caption, status, viewport, elapsed_ms: Date.now() - t0, page_errors: errors, captured_at: new Date().toISOString() });
  console.log(name, status, errors.length ? errors : '');
  await context.close();
}

await writeManifest();

if (args.includes('--video')) {
  // Navigation recording without ffmpeg: Chrome DevTools screencast frames of the real session
  // (sampled at <= 10 fps) are replayed at their recorded timestamps onto a canvas and encoded by
  // Chrome's MediaRecorder (VP8 WebM). Frames are not altered or synthesized.
  const context = await browser.newContext({ viewport });
  const page = await context.newPage();
  const cdp = await context.newCDPSession(page);
  const frames = [];
  cdp.on('Page.screencastFrame', async (f) => {
    const t = f.metadata.timestamp;
    if (!frames.length || t - frames[frames.length - 1].t >= 0.1) frames.push({ t, data: Buffer.from(f.data, 'base64') });
    await cdp.send('Page.screencastFrameAck', { sessionId: f.sessionId }).catch(() => {});
  });
  await cdp.send('Page.startScreencast', { format: 'jpeg', quality: 80, maxWidth: viewport.width, maxHeight: viewport.height });
  const nav = page.getByRole('navigation', { name: 'Workspaces' });
  const go = async (label) => { await nav.getByRole('link', { name: label, exact: true }).click(); await page.waitForTimeout(2500); };
  await page.goto(base + '/');
  await page.waitForTimeout(2500);
  await page.getByRole('link', { name: /Explore B2 aerial/ }).click();
  await cityReady(page, 40000);
  await page.evaluate(() => window.waveTwinCity.orbit(3000));
  await page.waitForTimeout(3500);
  await page.goto(base + '/?workspace=dynamic&run=p8-b2-intersection-recorded');
  await cityReady(page, 40000);
  await page.getByRole('button', { name: 'Play recording', exact: true }).click();
  await page.waitForTimeout(4000);
  for (const label of ['Coverage Analysis', 'Method Comparison', 'Experiments', 'Results & Analytics', 'GPU Profiler', 'Project Library', 'Settings', 'Overview']) await go(label);
  await cdp.send('Page.stopScreencast');
  await context.close();

  const encoder = await browser.newContext({ viewport });
  const player = await encoder.newPage();
  // Page and frames share one routed origin so the canvas stays origin-clean for captureStream.
  await player.route('http://frames.invalid/**', (r) => {
    const last = r.request().url().split('/').pop();
    return last === 'encoder.html'
      ? r.fulfill({ body: '<!doctype html><canvas></canvas>', contentType: 'text/html' })
      : r.fulfill({ body: frames[Number(last)].data, contentType: 'image/jpeg' });
  });
  await player.goto('http://frames.invalid/encoder.html');
  const times = frames.map((f) => f.t - frames[0].t);
  const encoded = await player.evaluate(async ({ times, width, height }) => {
    const canvas = document.querySelector('canvas');
    canvas.width = width; canvas.height = height;
    const g = canvas.getContext('2d');
    const load = (i) => new Promise((ok, fail) => { const im = new window.Image(); im.onload = () => ok(im); im.onerror = fail; im.src = 'http://frames.invalid/' + i; });
    const images = [];
    for (let i = 0; i < times.length; i++) images.push(await load(i));
    g.drawImage(images[0], 0, 0, width, height);
    const recorder = new window.MediaRecorder(canvas.captureStream(30), { mimeType: 'video/webm;codecs=vp8', videoBitsPerSecond: 4e6 });
    const chunks = [];
    recorder.ondataavailable = (e) => chunks.push(e.data);
    const done = new Promise((ok) => { recorder.onstop = ok; });
    recorder.start(1000);
    const start = performance.now();
    for (let i = 0; i < times.length; i++) {
      const wait = times[i] * 1000 - (performance.now() - start);
      if (wait > 0) await new Promise((ok) => setTimeout(ok, wait));
      g.drawImage(images[i], 0, 0, width, height);
    }
    await new Promise((ok) => setTimeout(ok, 500));
    recorder.stop();
    await done;
    const bytes = new Uint8Array(await new window.Blob(chunks, { type: 'video/webm' }).arrayBuffer());
    let s = '';
    for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
    return window.btoa(s);
  }, { times, ...viewport });
  await encoder.close();
  await writeFile(path.join(out, 'navigation-tour.webm'), Buffer.from(encoded, 'base64'));
  upsert({ file: 'navigation-tour.webm', caption: 'Navigation tour: Overview → B2 aerial orbit → dynamic B2 replay → workspaces',
    method: 'CDP screencast JPEG frames (<= 10 fps) replayed at recorded timestamps, encoded by Chrome MediaRecorder (VP8)',
    frames: frames.length, duration_s: Number(times[times.length - 1].toFixed(2)), viewport, captured_at: new Date().toISOString() });
  await writeManifest();
}
await browser.close();
