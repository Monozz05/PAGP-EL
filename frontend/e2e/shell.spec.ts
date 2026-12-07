import { test, expect, type Page } from '@playwright/test';
import { mkdir, writeFile } from 'node:fs/promises';

// Phase 10 application shell. Read-only aware: assertions follow the mode reported by /api/app/status.
const out = '../docs/phase10/browser/shell';
const WORKSPACES: [string, string, string][] = [
  ['Overview', '/', 'Overview'],
  ['Scene Studio', '/?workspace=scene', 'Scene Studio'],
  ['Simulation Lab', '/?workspace=dynamic', 'Simulation Lab · Dynamic scenarios'],
  ['Coverage Analysis', '/?workspace=coverage', 'Coverage Analysis'],
  ['Method Comparison', '/?workspace=comparison', 'Method Comparison'],
  ['Experiments', '/?workspace=experiments', 'Experiments'],
  ['Results & Analytics', '/?workspace=results', 'Results & Analytics'],
  ['GPU Profiler', '/?workspace=gpu', 'GPU Profiler'],
  ['Project Library', '/?workspace=library', 'Project Library'],
  ['Settings', '/?workspace=settings', 'Settings'],
];
const mode = async (page: Page) => (await (await page.request.get('/api/app/status')).json()).mode as string;
const watch = (page: Page) => {
  const errors: string[] = [];
  page.on('pageerror', (e) => errors.push(e.message));
  return errors;
};

test('sidebar navigates all ten workspaces, keeps history and legacy URLs', async ({ page }) => {
  const errors = watch(page);
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'WAVE TWIN', level: 1 })).toBeVisible();
  const nav = page.getByRole('navigation', { name: 'Workspaces' });
  for (const [label, url, title] of WORKSPACES) {
    await nav.getByRole('link', { name: label, exact: true }).click();
    await expect(page).toHaveTitle(`${title} · WAVE TWIN`);
    await expect(nav.getByRole('link', { name: label, exact: true })).toHaveAttribute('aria-current', 'page');
    expect(new URL(page.url()).search).toBe(new URL(url, 'http://x').search);
  }
  await page.goBack();
  await expect(page).toHaveTitle('Project Library · WAVE TWIN');
  await page.goto('/?workspace=static');
  await expect(nav.getByRole('link', { name: 'Scene Studio', exact: true })).toHaveAttribute('aria-current', 'page');
  await page.goto('/?workspace=analytics');
  await expect(page).toHaveTitle('Results & Analytics · WAVE TWIN');
  await page.goto('/?workspace=nonsense');
  await expect(page).toHaveTitle('Overview · WAVE TWIN');
  expect(errors).toEqual([]);
});

test('deep links open exact evidence and missing evidence is reported, not substituted', async ({ page }) => {
  await page.goto('/?workspace=experiments&plan=p9-final-v2&trial=t0000');
  await expect(page.locator('.experiment-inspector')).toContainText('Trial t0000');
  await page.goto('/?workspace=coverage&map=p8-coverage-multi-20261207T053548Z');
  await expect(page.locator('.wt-context')).toContainText('p8-coverage-multi-20261207T053548Z', { timeout: 30000 });
  await page.goto('/?workspace=results&section=backend');
  await expect(page.getByRole('heading', { name: 'CPU and custom CUDA' })).toBeVisible();
  await page.goto('/?workspace=dynamic&run=does-not-exist');
  await expect(page.getByText(/does-not-exist/).first()).toBeVisible({ timeout: 30000 });
});

test('settings persist locally, stay small and have visible effects', async ({ page }) => {
  await page.goto('/?workspace=settings');
  await page.getByRole('combobox', { name: 'Default playback speed' }).selectOption('2');
  await page.getByRole('combobox', { name: 'Navigation sidebar' }).selectOption('true');
  await expect(page.locator('.wt-app')).toHaveClass(/wt-collapsed/);
  await page.reload();
  await expect(page.getByRole('combobox', { name: 'Default playback speed' })).toHaveValue('2');
  await expect(page.locator('.wt-app')).toHaveClass(/wt-collapsed/);
  const stored = await page.evaluate(() => localStorage.getItem('wave-twin.preferences.v1') ?? '');
  expect(stored.length).toBeLessThan(1024);
  expect(Object.keys(JSON.parse(stored)).sort()).toEqual(
    ['defaultCamera', 'entityLabels', 'pixelRatioCap', 'playbackSpeed', 'quality', 'shadows', 'sidebarCollapsed'],
  );
  await page.goto('/?workspace=research');
  // The preference is a real default: a newly opened Simulation Lab view starts at 2x.
  await expect(page.getByRole('combobox', { name: 'Playback speed' })).toHaveValue('2');
  await page.goto('/?workspace=settings');
  await page.getByRole('button', { name: 'Reset to defaults' }).click();
  await expect(page.locator('.wt-app')).not.toHaveClass(/wt-collapsed/);
  await expect(page.getByRole('combobox', { name: 'Default playback speed' })).toHaveValue('1');
});

test('project library pages, filters and opens recordings', async ({ page }) => {
  await page.goto('/?workspace=library');
  const pager = page.locator('.wt-pager');
  await expect(pager).toContainText(/^.*1–25 of \d+ recordings/);
  const total = Number((await pager.textContent())!.match(/of (\d+)/)![1]);
  expect(total).toBeGreaterThan(25);
  await pager.getByRole('button', { name: 'Next' }).click();
  await expect(pager).toContainText('26–50');
  await page.getByRole('textbox', { name: 'Search recordings' }).fill('p8-b2-r16');
  // Debounced server-side search: wait until the page reflects the filtered total.
  await expect(pager).not.toContainText(`of ${total} recordings`);
  await expect(pager).toContainText(/^.*1–\d+ of \d+ recordings/);
  for (const row of await page.locator('.wt-table tbody tr').all()) await expect(row).toContainText('p8-b2-r16');
  await page.getByRole('combobox', { name: 'Filter by state' }).selectOption('failed');
  await expect(page.locator('.wt-table tbody')).toContainText(/No recording matches|failed/);
  await page.getByRole('tab', { name: 'Coverage maps' }).click();
  await expect(page).toHaveURL(/tab=coverage/);
  const link = page.locator('.wt-table tbody a.wt-link').first();
  const id = (await link.textContent())!;
  await link.click();
  await expect(page).toHaveURL(new RegExp(`workspace=coverage&map=${id}`));
});

test('read-only server disables job actions with explanations', async ({ page }) => {
  await page.goto('/');
  test.skip((await mode(page)) !== 'read-only', 'Only meaningful against the GET-only evidence server');
  await expect(page.getByRole('status').filter({ hasText: 'Read-only evidence' }).first()).toBeVisible();
  const posts: string[] = [];
  page.on('request', (r) => { if (r.method() === 'POST') posts.push(r.url()); });
  await page.goto('/?workspace=coverage');
  await expect(page.getByRole('button', { name: 'Generate coverage' })).toBeDisabled();
  await page.goto('/?workspace=research');
  await expect(page.getByRole('button', { name: 'Compute recording' })).toBeDisabled();
  await page.goto('/?workspace=research&run=p3-los-obstruction-refit-k4-20261206T164652Z&reference=p3-los-obstruction-full-20261206T164652Z');
  await expect(page.locator('.wt-context')).toContainText('p3-los-obstruction-refit-k4', { timeout: 30000 });
  await page.goto('/?workspace=dynamic');
  await expect(page.getByText(/Read-only evidence server/).first()).toBeVisible({ timeout: 30000 });
  await page.waitForTimeout(1500);
  expect(posts).toEqual([]);
});

test('results show the verbatim claims register and scoped findings', async ({ page }) => {
  await page.goto('/?workspace=results&view=claims');
  const claims = page.locator('.res-claim');
  await expect(claims).toHaveCount(20);
  await expect(claims.filter({ hasText: 'C11' })).toContainText('Not supported');
  await expect(claims.filter({ hasText: 'C20' })).toContainText('No validated rule');
  await page.getByRole('tab', { name: 'Findings' }).click();
  await page.getByRole('button', { name: /ADAPT against ROUND_ROBIN/ }).click();
  await expect(page).toHaveURL(/section=scheduling/);
  const image = page.locator('.res-figure img');
  await expect.poll(() => image.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);
  await expect(page.locator('.res-table tbody tr').first()).toBeVisible();
});

test('GPU profiler separates live, historical and operation-level evidence', async ({ page }) => {
  await page.goto('/?workspace=gpu');
  await expect(page.getByRole('heading', { name: 'GPU Profiler', level: 1 })).toBeVisible();
  await expect(page.getByText(/Live · device-wide/)).toBeVisible();
  await expect(page.getByText('AUTO backend unavailable')).toBeVisible();
  const kernel = page.locator('.wt-table').first();
  await expect(kernel.getByText('Not defined')).toHaveCount(2);
  await expect(page.getByText(/Operation-level only; not frame or application speedup/)).toBeVisible();
  await expect(page.getByText(/crossover point|crossover threshold/i)).toHaveCount(0);
});

test('demonstrations open only verified real recordings', async ({ page }) => {
  await page.goto('/?workspace=demos');
  const cards = page.locator('.demo-card');
  await expect(cards).toHaveCount(11);
  await expect(page.getByText('Recording available')).toHaveCount(11, { timeout: 30000 });
  await expect(page.getByText('Missing', { exact: true })).toHaveCount(0);
  await cards.nth(9).getByRole('link', { name: 'Open' }).click();
  await expect(page).toHaveURL(/workspace=coverage&map=p8-coverage-multi/);
});

test('method comparison enforces strict pairing', async ({ page }) => {
  await page.goto('/?workspace=comparison');
  await page.getByRole('textbox', { name: 'Search scenario groups' }).fill('LOS blockage');
  // Click the named group: the search is debounced, so the first button may still be the default group.
  await page.getByRole('button', { name: /LOS blockage and restoration/ }).click();
  await page.getByRole('radio', { name: 'Method recording p3-los-obstruction-refit-k4-20261206T164652Z' }).check();
  await page.getByRole('radio', { name: 'Reference recording p3-los-obstruction-full-20261206T164652Z' }).check();
  await expect(page.locator('.wt-status', { hasText: 'Strict FULL pairing' })).toBeVisible();
  await page.getByRole('radio', { name: 'Reference recording p3-los-obstruction-distance-k4-20261206T164652Z' }).check();
  await expect(page.locator('.wt-status', { hasText: 'Not comparable' })).toBeVisible();
  await expect(page).toHaveURL(/reference=p3-los-obstruction-distance-k4/);
});

test('errors are explicit and recoverable; offline state is announced', async ({ page }) => {
  let fail = true;
  await page.route('**/api/app/overview', (r) => (fail ? r.fulfill({ status: 500, body: '{"detail":"fixture failure"}' }) : r.continue()));
  await page.goto('/');
  const alert = page.getByRole('alert').filter({ hasText: 'fixture failure' });
  await expect(alert.first()).toBeVisible();
  fail = false;
  await alert.first().getByRole('button', { name: 'Retry' }).click();
  await expect(page.getByRole('alert').filter({ hasText: 'fixture failure' })).toHaveCount(0);
  await page.route('**/api/app/status', (r) => r.abort());
  await page.getByRole('navigation', { name: 'Workspaces' }).getByRole('link', { name: 'Settings', exact: true }).click();
  await page.getByRole('button', { name: 'Refresh' }).click();
  await expect(page.getByText('Local API unavailable.')).toBeVisible();
});

test('keyboard access: skip link, focus, immersive mode and named controls', async ({ page }) => {
  await page.goto('/?workspace=results');
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', { name: 'Skip to workspace' })).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page).toHaveTitle('Results & Analytics · WAVE TWIN');
  await page.goto('/?workspace=scene');
  await page.getByRole('button', { name: 'Immersive viewport (Esc to exit)' }).click();
  await expect(page.locator('.wt-app')).toHaveClass(/wt-immersive/);
  // The workspace must fill the whole viewport (regression: hidden shell areas left a blank strip).
  const viewport = page.viewportSize()!;
  await expect.poll(async () => {
    const box = (await page.locator('.wt-main').boundingBox())!;
    return [Math.round(box.x), Math.round(box.y), Math.round(box.width), Math.round(box.height)];
  }).toEqual([0, 0, viewport.width, viewport.height]);
  await page.keyboard.press('Escape');
  await expect(page.locator('.wt-app')).not.toHaveClass(/wt-immersive/);
  for (const [, url] of WORKSPACES) {
    await page.goto(url);
    await page.waitForTimeout(1500);
    const unnamed = await page.evaluate(() =>
      [...document.querySelectorAll('button, a[href], select, input:not([type=hidden])')]
        .filter((e) => (e as HTMLElement).offsetParent !== null)
        .filter((e) => {
          const el = e as HTMLElement;
          const label = el.getAttribute('aria-label') || el.getAttribute('title') || el.textContent?.trim() ||
            (el.id && document.querySelector(`label[for="${el.id}"]`)?.textContent) || el.closest('label')?.textContent?.trim();
          return !label;
        })
        .map((e) => e.outerHTML.slice(0, 120)),
    );
    expect(unnamed, url).toEqual([]);
    const missingAlt = await page.locator('img:not([alt])').count();
    expect(missingAlt, url).toBe(0);
  }
});

test('responsive layout at the four target resolutions', async ({ page }) => {
  test.setTimeout(240000);
  await mkdir(`${out}/responsive`, { recursive: true });
  const report: unknown[] = [];
  for (const [w, h] of [[1280, 720], [1366, 768], [1440, 900], [1920, 1080]]) {
    await page.setViewportSize({ width: w, height: h });
    for (const [label, url] of WORKSPACES) {
      await page.goto(url);
      await page.waitForTimeout(1200);
      const m = await page.evaluate(() => ({
        overflowX: document.documentElement.scrollWidth - innerWidth,
        header: document.querySelector('.wt-header')!.getBoundingClientRect().height,
        sidebar: document.querySelector('.wt-sidebar')!.getBoundingClientRect().width,
        main: document.querySelector('.wt-main')!.getBoundingClientRect().width,
      }));
      report.push({ viewport: `${w}x${h}`, workspace: label, ...m });
      expect(m.overflowX, `${label} ${w}x${h}`).toBeLessThanOrEqual(0);
      expect(m.main, `${label} ${w}x${h}`).toBeGreaterThan(w * 0.6);
      await expect(page.getByRole('navigation', { name: 'Workspaces' })).toBeVisible();
    }
    await page.goto('/');
    await page.screenshot({ path: `${out}/responsive/overview-${w}x${h}.png` });
  }
  await writeFile(`${out}/responsive/layout.json`, JSON.stringify({ captured_at: new Date().toISOString(), report }, null, 2));
});
