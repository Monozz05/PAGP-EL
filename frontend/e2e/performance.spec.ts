import { test, expect } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import type { Metrics } from "../src/CityViewport";
import type { StaticResult } from "../src/generated/StaticResult";

test.use({ trace: "off" });
function summary(sample: Metrics) {
  const sorted = [...sample.frameTimesMs].sort((a, b) => a - b);
  const percentile = (p: number) =>
    sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * p))];
  const mean = sorted.reduce((a, b) => a + b, 0) / sorted.length;
  return {
    ...sample,
    samples: sorted.length,
    median_frame_ms: percentile(0.5),
    p95_frame_ms: percentile(0.95),
    mean_frame_ms: mean,
    mean_camera_fps: 1000 / mean,
    median_camera_fps: 1000 / percentile(0.5),
  };
}

test("measured navigation, actual GPU job, cancellation and bounded renderer resources", async ({
  page,
  request,
  browser,
  context,
}) => {
  test.setTimeout(180_000);
  await mkdir("../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/screenshots", { recursive: true });
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  const start = performance.now();
  await page.goto("/?workspace=static");
  await expect(page.getByTestId("city-viewport")).toHaveAttribute(
    "data-ready",
    "true",
  );
  await expect(
    page.getByText("Static solve complete", { exact: true }),
  ).toBeVisible();
  await page.waitForFunction(
    () => (window.waveTwinCity?.snapshot().drawCalls ?? 0) > 0,
  );
  const firstReadyMs = performance.now() - start;
  await page.waitForTimeout(700);
  const presets = [];
  for (const preset of ["Performance", "Balanced", "Ultra"]) {
    await page.getByLabel("Quality", { exact: true }).selectOption(preset);
    await page.getByRole("button", { name: "Fit scene", exact: true }).click();
    // Shader/geometry warm-up is excluded from measured navigation samples.
    await page.evaluate(() => window.waveTwinCity!.orbit(700));
    const repeats = [];
    for (let i = 0; i < 3; i++) {
      await page.evaluate(() => window.waveTwinCity!.resetMetrics());
      await page.evaluate(() => window.waveTwinCity!.orbit(2500));
      repeats.push(
        summary(await page.evaluate(() => window.waveTwinCity!.snapshot())),
      );
    }
    presets.push({ preset, repeats });
  }
  await page.getByLabel("Quality", { exact: true }).selectOption("Balanced");
  await page.getByRole("button", { name: "Fit scene", exact: true }).click();
  await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  await page.evaluate(() => window.waveTwinCity!.orbit(2500));
  const before = summary(
    await page.evaluate(() => window.waveTwinCity!.snapshot()),
  );
  // UI submits a real isolated Sionna worker; measured interval covers its complete lifecycle.
  const posted = page.waitForResponse(
    (r) => r.url().endsWith("/api/jobs") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Run simulation", exact: true })
    .click();
  const submitted = await (await posted).json();
  await expect(
    page.getByRole("button", { name: "Cancel run", exact: true }),
  ).toBeVisible();
  await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  const orbit = page.evaluate(() => window.waveTwinCity!.orbit(45000));
  const clickStart = performance.now();
  await page.getByRole("button", { name: "Layers", exact: true }).click();
  await page.getByLabel("Selected labels", { exact: true }).uncheck();
  await expect(
    page.getByLabel("Selected labels", { exact: true }),
  ).not.toBeChecked();
  const interactionLatencyMs = performance.now() - clickStart;
  await expect(
    page.getByRole("button", { name: "Cancel run", exact: true }),
  ).toBeHidden({ timeout: 60_000 });
  await page.evaluate(() => window.waveTwinCity!.stopOrbit());
  await orbit;
  const during = summary(
    await page.evaluate(() => window.waveTwinCity!.snapshot()),
  );
  const status = await (
    await request.get(`http://127.0.0.1:8017/api/jobs/${submitted.id}`)
  ).json();
  expect(status.state).toBe("completed");
  const result: StaticResult = await (
    await request.get(`http://127.0.0.1:8017/api/jobs/${submitted.id}/result`)
  ).json();
  expect(result.adapter).toBe("cuda_ad_mono_polarized");
  expect(result.frame.paths.some((p) => p.kind === "los")).toBeTruthy();
  expect(result.frame.paths.some((p) => p.kind === "specular")).toBeTruthy();
  await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  await page.evaluate(() => window.waveTwinCity!.orbit(2500));
  const after = summary(
    await page.evaluate(() => window.waveTwinCity!.snapshot()),
  );
  await page.waitForTimeout(800);
  const idleBefore = await page.evaluate(
    () => window.waveTwinCity!.snapshot().frames,
  );
  await page.waitForTimeout(1500);
  const idleFrames =
    (await page.evaluate(() => window.waveTwinCity!.snapshot().frames)) -
    idleBefore;
  expect(idleFrames).toBeLessThanOrEqual(2);
  // Repeated material/geometry changes must dispose replaced WebGL buffers.
  const resourcesBefore = await page.evaluate(
    () => window.waveTwinCity!.snapshot().geometries,
  );
  for (let i = 0; i < 5; i++) {
    await page.getByLabel("Visualization mode").selectOption("Scientific");
    await page.getByLabel("Visualization mode").selectOption("Materials");
    await page.getByLabel("Visualization mode").selectOption("Architectural");
  }
  await page.waitForTimeout(500);
  const resourcesAfter = await page.evaluate(
    () => window.waveTwinCity!.snapshot().geometries,
  );
  expect(resourcesAfter).toBeLessThanOrEqual(resourcesBefore + 2);
  await page.getByRole("button", { name: "Explorer", exact: true }).click();
  await page.getByRole("button", { name: "Fit scene", exact: true }).click();
  await page
    .getByRole("button", { name: "Simulation Lab", exact: true })
    .click();
  await page.waitForTimeout(300);
  await page.screenshot({
    path: "../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/screenshots/11-completed-static-simulation.png",
  });
  // Real cancellation, then a new solve verifies that the worker's GPU lease was released.
  await page.getByLabel("Maximum reflections", { exact: true }).fill("3");
  await page.getByLabel("Samples per source", { exact: true }).fill("1000000");
  const cancelPost = page.waitForResponse(
    (r) => r.url().endsWith("/api/jobs") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Run simulation", exact: true })
    .click();
  const cancellation = await (await cancelPost).json();
  await expect(
    page.getByRole("button", { name: "Cancel run", exact: true }),
  ).toBeVisible();
  let cancellationStage = "";
  await expect
    .poll(
      async () => {
        const s = await (
          await request.get(`http://127.0.0.1:8017/api/jobs/${cancellation.id}`)
        ).json();
        cancellationStage = s.stage;
        return /Initial full trace|Measured full recomputation/.test(s.stage);
      },
      { timeout: 30_000, intervals: [100] },
    )
    .toBe(true);
  await page.getByRole("button", { name: "Cancel run", exact: true }).click();
  await expect(page.getByText("Run cancelled", { exact: true })).toBeVisible({
    timeout: 20_000,
  });
  const cancelled = await (
    await request.get(`http://127.0.0.1:8017/api/jobs/${cancellation.id}`)
  ).json();
  expect(cancelled.state).toBe("cancelled");
  const resumeResponse = await request.post("http://127.0.0.1:8017/api/jobs", {
    data: result.config,
  });
  const resume = await resumeResponse.json();
  await expect
    .poll(
      async () =>
        (
          await (
            await request.get(`http://127.0.0.1:8017/api/jobs/${resume.id}`)
          ).json()
        ).state,
      { timeout: 60_000, intervals: [500] },
    )
    .toBe("completed");
  // Capture a separate navigation trace, outside performance sampling.
  await context.tracing.start({ screenshots: true, snapshots: true });
  await page.evaluate(() => window.waveTwinCity!.orbit(1800));
  await context.tracing.stop({ path: "../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/navigation-trace.zip" });
  const evidence = {
    captured_at: new Date().toISOString(),
    browser: browser.version(),
    viewport: page.viewportSize(),
    scene_sha256: result.frame.scene_sha256,
    first_ready_ms: firstReadyMs,
    workload:
      "Fixed-radius camera orbit at 0.18 radians/s; 3 Ã— 2.5s per preset after 0.7s warm-up; no OS GPU preferences changed.",
    method:
      "Intervals between actual R3F render callbacks, not simulation update rate. Worker-active interval includes initialization, JIT, solver and response handling.",
    presets,
    before,
    during,
    after,
    idle_interval_ms: 1500,
    idle_rendered_frames: idleFrames,
    interface_interaction_ms: interactionLatencyMs,
    resourcesBefore,
    resourcesAfter,
    solver_result: result,
    cancelled_job: cancelled,
    cancellation_stage: cancellationStage,
    post_cancellation_completed_run: resume.id,
    page_errors: errors,
  };
  const file = `../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/performance-${Date.now()}.json`;
  await writeFile(file, JSON.stringify(evidence, null, 2));
  console.log(
    JSON.stringify({
      file,
      adapter: before.adapter.renderer,
      presets: presets.map((p) => ({
        preset: p.preset,
        fps: p.repeats.map((r) => r.mean_camera_fps),
      })),
      before_fps: before.mean_camera_fps,
      during_fps: during.mean_camera_fps,
      after_fps: after.mean_camera_fps,
      idleFrames,
      resourcesBefore,
      resourcesAfter,
      interactionLatencyMs,
    }),
  );
  expect(errors).toEqual([]);
  expect(before.mean_camera_fps).toBeGreaterThanOrEqual(30);
  expect(during.mean_camera_fps).toBeGreaterThanOrEqual(30);
});
