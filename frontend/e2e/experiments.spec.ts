import { test, expect } from '@playwright/test';
import { mkdir } from 'node:fs/promises';

test('actual frozen experiments, bounded progress and configuration inspection', async ({ page }) => {
  const out = '../docs/phase10/browser/screenshots/final';
  await mkdir(out, { recursive: true });
  await page.goto('/?workspace=experiments');
  await expect(page.getByRole('heading', { name: 'Experiment library' })).toBeVisible();
  await expect(page.getByRole('button', { name: /p9-final-v2/ })).toBeVisible();
  await page.screenshot({ path: `${out}/01-experiment-selection.png`, fullPage: true });
  await page.getByRole('button', { name: /p9-final-v2/ }).click();
  await expect(page.getByRole('heading', { name: 'p9-final-v2' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Inspect t0000', exact: true })).toBeVisible();
  // Full-page captures include the published figure; wait until it has actually loaded.
  const published = page.locator('.experiment-figure img');
  await expect(published).toBeVisible({ timeout: 30000 });
  await expect.poll(() => published.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);
  await page.screenshot({ path: `${out}/03-actual-progress.png`, fullPage: true });
  await page.getByRole('button', { name: 'Inspect t0000', exact: true }).click();
  await expect(page.locator('.experiment-inspector pre')).toContainText('scenario');
  await page.locator('.experiment-inspector').scrollIntoViewIfNeeded();
  await page.screenshot({ path: `${out}/02-experiment-configuration.png`, fullPage: true });
  // Server-side filters apply to the whole frozen plan before pagination.
  const filter = page.getByRole('textbox', { name: 'Search trials' });
  const rows = page.locator('.experiment-table').first().locator('tbody tr');
  await filter.fill('DISTANCE');
  await expect(page.locator('.experiment-pagination')).toContainText('matching');
  await expect(rows).not.toHaveCount(0);
  for (const row of await rows.all()) await expect(row).toContainText('DISTANCE');
  await filter.fill('no-matching-trial');
  await expect(rows).toHaveText(['No trial matches these filters.']);
  await filter.fill('');
  await page.getByRole('combobox', { name: 'Filter Backend' }).selectOption('CUDA');
  await page.getByRole('combobox', { name: 'Filter Receivers' }).selectOption('16');
  await expect(page.locator('.experiment-pagination')).toContainText('of 10 matching');
  for (const row of await rows.all()) await expect(row).toContainText('CUDA');
  await page.getByRole('button', { name: 'Clear filters' }).click();
  await expect(page).toHaveURL(/plan=p9-final-v2/);
  await page.getByRole('button', { name: 'Next', exact: true }).click();
  await expect(page.locator('.experiment-pagination')).toContainText('Trials 51');
});

test('actual analyzed results retain null semantics, paired charts and filtered exports', async ({ page }) => {
  await page.goto('/?workspace=experiments');
  await page.getByRole('button', { name: /p9-final-v2/ }).click();
  const results = page.locator('.experiment-results');
  await expect(results.getByText(/verified trials/)).toBeVisible();
  await expect(results.getByRole('img', { name: 'Complete process time for exactly paired trials' })).toBeVisible();
  await results.getByRole('textbox').fill('DISTANCE');
  await expect(results.locator('.experiment-results-table tbody tr')).not.toHaveCount(0);
  for (const row of await results.locator('.experiment-results-table tbody tr').all()) await expect(row).toContainText('DISTANCE');
  const download = page.waitForEvent('download');
  await results.getByRole('button', { name: 'Export filtered CSV' }).click();
  expect((await download).suggestedFilename()).toBe('p9-final-v2-filtered-results.csv');
  await results.screenshot({ path: '../docs/phase10/browser/screenshots/final/05-method-results.png' });
  await results.getByRole('textbox').fill('E03');
  await results.screenshot({ path: '../docs/phase10/browser/screenshots/final/07-obstruction-results.png' });
});

test('sealed B2 trial renders recorded city and exact frame beside results', async ({ page }) => {
  test.setTimeout(90000);
  let sceneRequests = 0;
  page.on('request', request => {
    if (request.url().includes('/api/dynamic/scenes/bengaluru-indiranagar-1200')) sceneRequests += 1;
  });
  await page.goto('/?workspace=experiments');
  await page.getByRole('button', { name: /p9-final-v2/ }).click();
  const results = page.locator('.experiment-results');
  await results.getByRole('textbox').fill('bengaluru-indiranagar-1200');
  await results.getByRole('button', { name: /^View t\d+ in 3D$/ }).first().click();
  const replay = page.locator('.experiment-replay');
  await expect(replay.getByText(/Displayed frame 0/)).toBeVisible({timeout:60000});
  await expect(replay.locator('canvas')).toBeVisible();
  await page.waitForFunction(() => (window.waveTwinCity?.snapshot().triangles ?? 0) > 1000);
  await replay.getByRole('button', { name: 'Next frame', exact:true }).click();
  await expect(replay.getByText(/Displayed frame 1/)).toBeVisible();
  expect(sceneRequests).toBe(1);
  await replay.screenshot({path:'../docs/phase10/browser/screenshots/final/15-recorded-b2-city.png'});
  await expect(page.getByRole('alert')).toHaveCount(0);
});

test('final verified publication shows checksum-bound figures and tables', async ({ page }) => {
  test.setTimeout(120000);
  const out = '../docs/phase10/browser/screenshots/final';
  await mkdir(out, { recursive: true });
  await page.goto('/?workspace=experiments');
  await page.getByRole('button', { name: /p9-final-v2/ }).click();
  const results = page.locator('.experiment-results');
  await expect(results.getByText(/^Matrix analysis/)).toBeVisible({ timeout: 30000 });
  const publication = page.getByRole('region', { name: 'Final figures and tables' });
  await expect(publication).toBeVisible({ timeout: 30000 });
  const figure = publication.getByRole('combobox', { name: 'Published figure' });
  const table = publication.getByRole('combobox', { name: 'Published table' });
  const captures: [string, string, string][] = [
    ['16-final-matrix-summary', '08-all-path-channel', 'T01-experiment-groups'],
    ['17-electromagnetic-accuracy', '04-distance-refit-coefficients', 'T05-accuracy'],
    ['18-path-discovery', '06-reflection-birth-timeline', 'T09-discovery'],
    ['19-adapt-vs-round-robin', '11-budget-p9-scheduling-1', 'T07-scheduling-missing-paths'],
    ['20-cpu-cuda-performance', '16-backend-complete-process', 'T10-cpu-cuda-end-to-end'],
    ['21-receiver-scalability', '17-receiver-population', 'T13-scalability'],
    ['22-b1-b2-scalability', '18-b1-b2-scene-cost', 'T13-scalability'],
    ['23-accuracy-cost', '10-observed-pareto', 'T11-speed-vs-full'],
    ['24-ablations', '24-ablations', 'T08-scheduling'],
    ['25-held-out', '25-heldout-family-2', 'T15-held-out'],
    ['26-kernel-benchmark', '15-kernel-microbenchmark', 'T12-kernel-benchmark'],
    ['27-coverage-study', '26-coverage-runtime-resolution', 'T17-coverage'],
  ];
  for (const [shot, figureName, tableName] of captures) {
    await figure.selectOption(figureName);
    await table.selectOption(tableName);
    const image = publication.locator('.experiment-figure img');
    await expect(image).toHaveAttribute('src', new RegExp(`/publication/figures/${figureName}$`));
    await expect.poll(() => image.evaluate((img: HTMLImageElement) => img.complete && img.naturalWidth > 0)).toBe(true);
    await expect(publication.locator('table tbody tr').first()).toBeVisible();
    await publication.screenshot({ path: `${out}/${shot}.png` });
  }
  await expect(page.getByRole('alert')).toHaveCount(0);
});
