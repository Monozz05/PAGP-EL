import { test, expect } from '@playwright/test';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

test('local production viewport, controls, contracts and idle rendering', async ({ page, browser }) => {
  const errors: string[] = [];
  const externalRequests: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/*', route => {
    const url = new URL(route.request().url());
    if (url.protocol === 'http:' && url.hostname !== '127.0.0.1') {
      externalRequests.push(url.origin);
      return route.abort();
    }
    return route.continue();
  });
  await page.goto('/?workspace=validation');
  await expect(page.getByText('Local API connected')).toBeVisible();
  await expect(page.getByTestId('viewport')).toHaveAttribute('data-ready', 'true');
  await expect(page.getByRole('heading', { name: 'Compatibility coordinate workspace' })).toBeVisible();
  await page.getByRole('button', { name: 'Top', exact: true }).click();
  await expect(page.getByRole('button', { name: 'Top', exact: true })).toHaveAttribute('aria-pressed', 'true');
  await page.getByLabel('Quality').selectOption('Performance');
  await page.getByRole('button', { name: 'Reset view' }).click();
  await page.getByRole('button', { name: 'Scene panel' }).click();
  await expect(page.getByRole('button', { name: 'Scene panel' })).toHaveAttribute('aria-expanded', 'false');
  await page.getByRole('button', { name: 'Scene panel' }).click();
  await page.getByRole('button', { name: 'Perspective', exact: true }).click();
  // Deliberately measure rendered frames, not requestAnimationFrame cadence.
  await page.waitForTimeout(700);
  const before = await page.evaluate(() => window.waveTwinGraphics!.renderedFrames());
  await page.waitForTimeout(700);
  const after = await page.evaluate(() => window.waveTwinGraphics!.renderedFrames());
  expect(after - before).toBeLessThanOrEqual(2);
  const graphics = await page.evaluate(() => window.waveTwinGraphics!.info);
  expect(graphics.webgl).toContain('WebGL 2');
  expect(errors).toEqual([]);
  expect(externalRequests).toEqual([]);
  await mkdir(path.resolve('../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/legacy'), { recursive: true });
  await writeFile(path.resolve('../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/legacy/browser-compatibility.json'), JSON.stringify({
    captured_at: new Date().toISOString(), browser: browser.version(), graphics,
    viewport: { width: 1440, height: 1000 }, idle_interval_ms: 700,
    idle_rendered_frames: after - before, page_errors: errors, external_requests: externalRequests,
    purpose: 'Empty-workspace compatibility check, not an urban FPS benchmark',
  }, null, 2));
  await page.screenshot({ path: '../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/legacy/workspace.png', fullPage: true });
});

test('actual solver fixture remains explicitly labeled and inspectable', async ({ page, request }) => {
  const response = await request.get('http://127.0.0.1:8017/api/compatibility');
  const data = await response.json();
  test.skip(!data.report?.frame, 'No actual Sionna fixture frame available');
  await page.goto('/?workspace=validation');
  await page.getByRole('button', { name: 'Open validation fixture' }).click();
  await expect(page.getByText('VALIDATION FIXTURE · FREE SPACE', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'PATH Computed LOS' }).click();
  await expect(page.getByRole('heading', { name: 'Computed propagation path' })).toBeVisible();
  const ns = (data.report.frame.paths[0].delay_s * 1e9).toFixed(4);
  await expect(page.getByText(ns + ' ns')).toBeVisible();
  await page.screenshot({ path: '../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/legacy/solver-fixture.png', fullPage: true });
});

test('backend failure displays an error without invented results', async ({ page }) => {
  await page.route('**/api/**', route => route.abort());
  await page.goto('/?workspace=validation');
  await expect(page.getByText('API unavailable', { exact: true })).toBeVisible();
  await expect(page.getByText('Backend unavailable', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Open validation fixture' })).toHaveCount(0);
});

test('narrow viewport does not overflow horizontally', async ({ page }) => {
  await page.setViewportSize({ width: 760, height: 1000 });
  await page.goto('/?workspace=validation');
  await expect(page.getByTestId('viewport')).toHaveAttribute('data-ready', 'true');
  const width = await page.evaluate(() => ({ scroll: document.body.scrollWidth, window: innerWidth }));
  expect(width.scroll).toBeLessThanOrEqual(width.window);
});

