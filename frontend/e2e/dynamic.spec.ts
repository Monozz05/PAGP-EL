import { test, expect, type Page } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import type { DynamicRun } from "../src/generated/DynamicRun";
const root = path.resolve(
  path.dirname(fileURLToPath(import.meta.url)),
  "../../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2",
);
const evidence = path.join(root, "screenshots");
const api = "http://127.0.0.1:8017/api/dynamic";
test.use({ trace: "off" });
test.beforeAll(async () => {
  await mkdir(evidence, { recursive: true });
});
async function ready(page: Page) {
  await page.goto("/?workspace=dynamic");
  await expect
    .poll(
      () =>
        page.evaluate(
          () => window.waveTwinDynamic?.().frame?.frame.frame_index,
        ),
      { timeout: 20000 },
    )
    .toBe(0);
  await page.waitForTimeout(700);
}
async function shot(page: Page, name: string) {
  await page.screenshot({ path: path.join(evidence, name + ".png") });
}
async function seek(page: Page, index: number) {
  const slider = page.getByRole("slider", { name: "Playback timeline" });
  await slider.focus();
  await slider.press("Home");
  for (let i = 0; i < index; i++) await slider.press("ArrowRight");
  await expect
    .poll(() => page.evaluate(() => window.waveTwinDynamic!().index))
    .toBe(index);
  await page.waitForTimeout(120);
}
async function openRecording(page: Page, scenario: string) {
  // The library is served in bounded pages of 30; accumulated regression recordings can push
  // the Phase 2 baselines beyond the first page, so page until the baseline is found.
  let run: DynamicRun | undefined;
  let pages = -1; // number of older pages to load after the first
  while (!run) {
    pages++;
    const response = await page.request.get(api + "/runs?offset=" + pages * 30);
    const runs = (await response.json()).runs as DynamicRun[];
    if (runs.length === 0) break;
    run = runs.find(
      (r) =>
        r.scenario.id === scenario &&
        r.state === "completed" &&
        r.id.startsWith("phase2-"),
    );
  }
  expect(run).toBeTruthy();
  await page.getByRole("button", { name: "Recordings", exact: true }).click();
  // Wait for each library page before the next click: a refresh that resolves after an older
  // page would reset the list and detach the target (observed once recordings span pages).
  const listed = (offset: number) =>
    page.waitForResponse((r) => r.url().endsWith("/api/dynamic/runs?offset=" + offset) && r.ok());
  const records = page.locator(".dyn-record");
  const [first] = await Promise.all([
    listed(0),
    page.getByRole("button", { name: "Refresh recordings", exact: true }).click(),
  ]);
  let shown = ((await first.json()).runs as unknown[]).length;
  await expect(records).toHaveCount(shown); // refreshed first page rendered
  for (let i = 0; i < pages; i++) {
    await Promise.all([
      listed(shown),
      page.getByRole("button", { name: "Load older recordings", exact: true }).click(),
    ]);
    await expect(records).not.toHaveCount(shown);
    shown = await records.count();
  }
  run = run!;
  await page.locator(".dyn-record").filter({ hasText: run.id }).click();
  await expect
    .poll(() => page.evaluate(() => window.waveTwinDynamic!().runId))
    .toBe(run.id);
  await expect
    .poll(() =>
      page.evaluate(() => window.waveTwinDynamic!().frame?.frame.frame_index),
    )
    .toBe(0);
  return run;
}
function stats(sample: { frameTimesMs: number[]; [key: string]: unknown }) {
  const values = [...sample.frameTimesMs].sort((a, b) => a - b);
  return {
    ...sample,
    summary: {
      samples: values.length,
      mean_fps: values.length
        ? 1000 / (values.reduce((a, b) => a + b, 0) / values.length)
        : null,
      median_ms: values[Math.floor(values.length * 0.5)] ?? null,
      p95_ms: values[Math.floor(values.length * 0.95)] ?? null,
    },
  };
}
async function orbit(page: Page, duration = 2000) {
  return stats(
    await page.evaluate(async (ms) => {
      window.waveTwinCity!.resetMetrics();
      await window.waveTwinCity!.orbit(ms);
      return window.waveTwinCity!.snapshot();
    }, duration),
  );
}

test("saved dynamic city, vehicles, cameras, timeline, exact and interpolated playback", async ({
  page,
  context,
}) => {
  const errors: string[] = [];
  const external: string[] = [];
  let solves = 0;
  page.on("pageerror", (e) => errors.push(e.message));
  page.on("request", (r) => {
    if (r.method() === "POST" && r.url().endsWith("/dynamic/runs")) solves++;
    if (r.url().startsWith("http") && new URL(r.url()).hostname !== "127.0.0.1")
      external.push(r.url());
  });
  await ready(page);
  await openRecording(page, "urban-multiple");
  await page.getByRole("button", { name: "Scenario", exact: true }).click();
  await shot(page, "06-scenario-configuration");
  await page.getByRole("button", { name: "Entities", exact: true }).click();
  await shot(page, "01-urban-multiple");
  await page.getByRole("button", { name: /car-01.*car/ }).click();
  await page
    .getByRole("button", { name: "Follow vehicle", exact: true })
    .click();
  await page.waitForTimeout(1300);
  await shot(page, "03-vehicle-follow");
  await shot(page, "13-vehicle-inspector");
  await page.getByRole("button", { name: "Street", exact: true }).click();
  await page.waitForTimeout(350);
  await shot(page, "02-street-vehicle");
  await page.getByRole("button", { name: /rx-01.*receiver/ }).click();
  await page
    .getByRole("button", { name: "Follow receiver", exact: true })
    .click();
  await page.waitForTimeout(1300);
  await shot(page, "04-receiver-follow");
  await shot(page, "14-receiver-inspector");
  await page.getByRole("button", { name: "Exit follow", exact: true }).click();
  await page.getByRole("button", { name: "Top-down", exact: true }).click();
  await page.getByRole("button", { name: "Display", exact: true }).click();
  await expect(
    page.getByRole("checkbox", { name: "Trajectory overlays", exact: true }),
  ).toBeChecked();
  await page
    .getByRole("checkbox", { name: "Propagation paths", exact: true })
    .uncheck();
  await page.waitForTimeout(300);
  await shot(page, "05-route-overlays");
  await page
    .getByRole("checkbox", { name: "Propagation paths", exact: true })
    .check();
  await page.getByRole("button", { name: "Entities", exact: true }).click();
  await page.getByRole("button", { name: /van-01.*van/ }).click();
  await page
    .getByRole("button", { name: "Follow vehicle", exact: true })
    .click();
  await page.waitForTimeout(1000);
  await shot(page, "16-van-model");
  await page.getByRole("button", { name: /bus-01.*bus/ }).click();
  await page
    .getByRole("button", { name: "Follow vehicle", exact: true })
    .click();
  await page.waitForTimeout(1000);
  await shot(page, "17-bus-model");
  await page.getByRole("button", { name: "Perspective", exact: true }).click();
  await seek(page, 8);
  const exact = await page.evaluate(() => window.waveTwinDynamic!().frame);
  expect(exact!.frame.simulation_time_s).toBe(2);
  await shot(page, "12-timeline-playback");
  await page
    .getByRole("button", { name: "Previous frame", exact: true })
    .click();
  await expect
    .poll(() => page.evaluate(() => window.waveTwinDynamic!().index))
    .toBe(7);
  await page.getByRole("button", { name: "Next frame", exact: true }).click();
  await expect
    .poll(() => page.evaluate(() => window.waveTwinDynamic!().index))
    .toBe(8);
  await page
    .getByRole("button", { name: "Restart playback", exact: true })
    .click();
  await expect
    .poll(() => page.evaluate(() => window.waveTwinDynamic!().index))
    .toBe(0);
  await page.getByRole("checkbox", { name: "Loop", exact: true }).check();
  await page
    .getByRole("checkbox", { name: "Smooth visual motion", exact: true })
    .check();
  await page
    .getByRole("combobox", { name: "Playback speed" })
    .selectOption("0.5");
  await context.tracing.start({ screenshots: true, snapshots: true });
  await page.getByRole("button", { name: /car-01.*car/ }).click();
  await page
    .getByRole("button", { name: "Follow vehicle", exact: true })
    .click();
  await page.waitForTimeout(1000);
  await page
    .getByRole("button", { name: "Play recording", exact: true })
    .click();
  await expect(
    page.getByText(/VISUAL INTERPOLATION.*computed paths hidden/, {
      exact: false,
    }),
  ).toBeVisible();
  for (let i = 0; i < 4; i++) {
    await page.waitForTimeout(450);
    await shot(page, `playback-sequence-${i}`);
  }
  await page
    .getByRole("button", { name: "Pause playback", exact: true })
    .click();
  await context.tracing.stop({
    path: path.join(root, "recorded-playback-trace.zip"),
  });
  await expect(page.getByText(/EXACT COMPUTED STATE/)).toBeVisible();
  await seek(page, 16);
  await shot(page, "15-completed-saved-run");
  const snapshot = await page.evaluate(() => window.waveTwinDynamic!());
  expect(snapshot.cacheFrames).toBeLessThanOrEqual(3);
  expect(snapshot.cacheBytes).toBeLessThanOrEqual(12 * 1024 * 1024);
  await page.reload();
  await expect
    .poll(() =>
      page.evaluate(() => window.waveTwinDynamic?.().frame?.frame.frame_index),
    )
    .toBe(0);
  expect(solves).toBe(0);
  expect(errors).toEqual([]);
  expect(external).toEqual([]);
});

test("controlled and urban recorded LOS transitions, reflection and scientific geometry", async ({
  page,
}) => {
  await ready(page);
  await openRecording(page, "urban-obstruction");
  await page
    .getByRole("button", { name: "Toggle scenario panel", exact: true })
    .click();
  await page.getByRole("button", { name: "Top-down", exact: true }).click();
  await page.waitForTimeout(350);
  for (const [index, name, los] of [
    [0, "07-unobstructed-los", true],
    [8, "08-blocked-los", false],
    [16, "09-restored-los", true],
  ] as const) {
    await seek(page, index);
    const f = await page.evaluate(() => window.waveTwinDynamic!().frame!);
    expect(f.frame.paths.some((p) => p.kind === "los")).toBe(los);
    expect(f.frame.paths.some((p) => p.kind === "specular")).toBe(true);
    await shot(page, name);
  }
  await page
    .getByRole("combobox", { name: "Path type" })
    .selectOption("Reflected");
  await page.locator(".dyn-path-list button").first().click();
  await shot(page, "10-dynamic-reflection");
  await page
    .getByRole("button", { name: "Toggle scenario panel", exact: true })
    .click();
  await page.getByRole("button", { name: "Entities", exact: true }).click();
  await page.getByRole("button", { name: /van-01.*van/ }).click();
  await page
    .getByRole("button", { name: "Follow vehicle", exact: true })
    .click();
  await page
    .getByRole("combobox", { name: "Rendering style" })
    .selectOption("Scientific");
  await page.waitForTimeout(1000);
  await shot(page, "18-moving-rf-cuboid");
  await page
    .getByRole("combobox", { name: "Rendering style" })
    .selectOption("Architectural");
  await openRecording(page, "controlled-reflection");
  await seek(page, 16);
  expect(
    (
      await page.evaluate(() => window.waveTwinDynamic!().frame!.frame.paths)
    ).some((p) => p.kind === "specular"),
  ).toBe(false);
  await openRecording(page, "controlled-obstruction");
  await seek(page, 8);
  expect(
    await page.evaluate(() =>
      window.waveTwinDynamic!().frame!.frame.paths.some(
        (p) => p.kind === "los",
      ),
    ),
  ).toBe(false);
});

test("real worker pause resume cancel, responsive rendering and bounded replay", async ({
  page,
  request,
}) => {
  test.setTimeout(180000);
  await ready(page);
  await openRecording(page, "urban-multiple");
  const before = await orbit(page);
  await page.getByRole("button", { name: "Scenario", exact: true }).click();
  await page
    .getByRole("spinbutton", { name: "Duration (s)", exact: true })
    .fill("8");
  await page
    .getByRole("spinbutton", { name: "Time step (s)", exact: true })
    .fill("0.1");
  await expect(
    page.getByRole("button", { name: "Compute scenario", exact: false }),
  ).toBeEnabled();
  await page
    .getByRole("button", { name: "Compute scenario", exact: false })
    .click();
  await expect
    .poll(() => page.evaluate(() => window.waveTwinDynamic!().runId), {
      timeout: 15000,
    })
    .toMatch(/^dynamic-/);
  const id = await page.evaluate(() => window.waveTwinDynamic!().runId!);
  await expect
    .poll(
      async () =>
        ((await (await request.get(`${api}/runs/${id}`)).json()) as DynamicRun)
          .frames.length,
      { timeout: 30000 },
    )
    .toBeGreaterThan(1);
  await expect
    .poll(
      () =>
        page.evaluate(
          () => window.waveTwinDynamic?.().frame?.frame.frame_index ?? -1,
        ),
      { timeout: 10000 },
    )
    .toBeGreaterThanOrEqual(1);
  await shot(page, "11-live-simulation-progress");
  const during = await orbit(page);
  await page
    .getByRole("button", { name: "Pause computation", exact: true })
    .click();
  await expect
    .poll(
      async () =>
        ((await (await request.get(`${api}/runs/${id}`)).json()) as DynamicRun)
          .state,
      { timeout: 15000 },
    )
    .toBe("paused");
  const paused = (await (
    await request.get(`${api}/runs/${id}`)
  ).json()) as DynamicRun;
  await page.waitForTimeout(800);
  expect(
    ((await (await request.get(`${api}/runs/${id}`)).json()) as DynamicRun)
      .frames.length,
  ).toBe(paused.frames.length);
  const pausedNavigation = await orbit(page);
  await page
    .getByRole("checkbox", {
      name: "Follow latest during computation",
      exact: true,
    })
    .uncheck();
  await page.waitForTimeout(1000);
  const idleStart = await page.evaluate(
    () => window.waveTwinCity!.snapshot().frames,
  );
  await page.waitForTimeout(1500);
  const idleFrames =
    (await page.evaluate(() => window.waveTwinCity!.snapshot().frames)) -
    idleStart;
  expect(idleFrames).toBeLessThanOrEqual(2);
  await page
    .getByRole("button", { name: "Resume computation", exact: true })
    .click();
  await expect
    .poll(
      async () =>
        ((await (await request.get(`${api}/runs/${id}`)).json()) as DynamicRun)
          .frames.length,
      { timeout: 15000 },
    )
    .toBeGreaterThan(paused.frames.length);
  await page
    .getByRole("button", { name: "Cancel computation", exact: true })
    .click();
  await expect
    .poll(
      async () =>
        ((await (await request.get(`${api}/runs/${id}`)).json()) as DynamicRun)
          .state,
      { timeout: 15000 },
    )
    .toBe("cancelled");
  const cancelled = (await (
    await request.get(`${api}/runs/${id}`)
  ).json()) as DynamicRun;
  expect(cancelled.frames.length).toBeGreaterThan(paused.frames.length);
  expect(cancelled.frames.length).toBeLessThan(cancelled.expected_frames);
  await expect(
    page.getByRole("button", { name: "Compute scenario", exact: false }),
  ).toBeVisible();
  await page.getByRole("checkbox", { name: "Loop", exact: true }).check();
  await page
    .getByRole("checkbox", { name: "Smooth visual motion", exact: true })
    .check();
  await seek(page, 0);
  await page
    .getByRole("button", { name: "Play recording", exact: true })
    .click();
  await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  await page.waitForTimeout(3000);
  const playback = stats(
    await page.evaluate(() => window.waveTwinCity!.snapshot()),
  );
  await page
    .getByRole("button", { name: "Pause playback", exact: true })
    .click();
  await page
    .getByRole("checkbox", { name: "Smooth visual motion", exact: true })
    .uncheck();
  await seek(page, 0);
  await page.waitForTimeout(300);
  const resourcesBefore = await page.evaluate(
    () => window.waveTwinCity!.snapshot().geometries,
  );
  for (let i = 0; i < 12; i++)
    await seek(page, i % Math.min(10, cancelled.frames.length));
  await seek(page, 0);
  await page.waitForTimeout(500);
  const resourcesAfter = await page.evaluate(
    () => window.waveTwinCity!.snapshot().geometries,
  );
  expect(resourcesAfter).toBeLessThanOrEqual(resourcesBefore + 3);
  const after = await orbit(page);
  // A new real solve proves lease/context release after cooperative cancellation.
  const scenarios = (await (await request.get(api + "/scenarios")).json())
    .scenarios;
  const short = scenarios.find(
    (s: { id: string }) => s.id === "free-space-motion",
  );
  short.clock = { duration_s: 0.05, step_s: 0.05 };
  short.id = "post-cancel-" + Date.now();
  const accepted = await request.post(api + "/runs", { data: short });
  expect(accepted.status()).toBe(202);
  const recovery = (await accepted.json()) as DynamicRun;
  await expect
    .poll(
      async () =>
        (
          (await (
            await request.get(`${api}/runs/${recovery.id}`)
          ).json()) as DynamicRun
        ).state,
      { timeout: 30000 },
    )
    .toBe("completed");
  await writeFile(
    path.join(root, `performance-${Date.now()}.json`),
    JSON.stringify(
      {
        captured_at: new Date().toISOString(),
        workload:
          "1440x1000 headless Chrome; separate actual rendering and full CUDA worker",
        before,
        during,
        pausedNavigation,
        playback,
        after,
        idle_frames_1500ms: idleFrames,
        resources_before: resourcesBefore,
        resources_after: resourcesAfter,
        cancelled_run: cancelled,
        recovery_run: recovery.id,
        cache: await page.evaluate(() => ({
          frames: window.waveTwinDynamic!().cacheFrames,
          bytes: window.waveTwinDynamic!().cacheBytes,
        })),
      },
      null,
      2,
    ),
  );
});

test("invalid scenario, backend failure and narrow layout are explicit", async ({
  page,
}) => {
  await ready(page);
  await page.getByRole("button", { name: "Scenario", exact: true }).click();
  await page
    .getByRole("spinbutton", { name: "Time step (s)", exact: true })
    .fill("0.3");
  await expect(page.getByRole("alert")).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Compute scenario", exact: false }),
  ).toBeDisabled();
  await page
    .getByRole("spinbutton", { name: "Time step (s)", exact: true })
    .fill("0.25");
  await expect(
    page.getByRole("button", { name: "Compute scenario", exact: false }),
  ).toBeEnabled();
  await page.setViewportSize({ width: 760, height: 900 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
  await page.screenshot({
    path: path.join(evidence, "19-narrow-workstation.png"),
    fullPage: true,
  });
  await page.route("**/api/dynamic/scenarios", (route) => route.abort());
  await page.reload();
  await expect(page.getByRole("alert")).toBeVisible();
});
