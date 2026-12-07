import { test, expect, type Page } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import type { ResearchRun } from "../src/generated/ResearchRun";
const evidence = path.resolve("../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/screenshots");
const api = "http://127.0.0.1:8017/api/research";
let runs: ResearchRun[] = [];
test.beforeAll(async ({ request }) => {
  await mkdir(evidence, { recursive: true });
  runs = [];
  for (let offset = 0; offset < 2000; offset += 100) {
    const batch = (
      await (await request.get(api + "/runs?offset=" + offset)).json()
    ).runs;
    runs.push(...batch);
    if (batch.length < 100) break;
  }
});
function recording(scenario: string, label = "discover-filtered") {
  const run = runs.find(
    (r) => r.id === `p4-${scenario}-${label}-r0-20261206T181430Z`,
  );
  expect(run).toBeTruthy();
  return run!;
}
async function open(page: Page, scenario: string, label = "discover-filtered") {
  const run = recording(scenario, label);
  for (let attempt = 0; attempt < 20; attempt++) {
    if (
      await page
        .getByLabel("Research recording", { exact: true })
        .locator("option")
        .evaluateAll(
          (options, id) =>
            options.some((o) => (o as HTMLOptionElement).value === id),
          run.id,
        )
    )
      break;
    const before = await page
      .getByLabel("Research recording", { exact: true })
      .locator("option")
      .count();
    await page.getByRole("button", { name: "Load older recordings" }).click();
    await expect
      .poll(() =>
        page
          .getByLabel("Research recording", { exact: true })
          .locator("option")
          .count(),
      )
      .toBeGreaterThan(before);
  }
  await page
    .getByLabel("Research recording", { exact: true })
    .selectOption(run.id);
  await expect(page.locator(".research-accounting")).toContainText(
    run.method.id + ":",
  );
  await expect(page.locator(".research-viewport canvas")).toBeVisible();
  await page.waitForFunction(
    () => (window.waveTwinCity?.snapshot().drawCalls ?? 0) > 0,
  );
  return run;
}
async function seek(page: Page, index: number) {
  const slider = page.getByRole("slider", { name: "Research frame" });
  await slider.focus();
  await slider.press("Home");
  for (let i = 0; i < index; i++) await slider.press("ArrowRight");
  await expect(page.locator("output")).toContainText(`Frame ${index} /`);
  await page.waitForTimeout(250);
}
async function shot(page: Page, name: string) {
  await expect(page.locator(".research-viewport canvas")).toBeVisible();
  await page.waitForTimeout(250);
  await page.screenshot({ path: path.join(evidence, name + ".png") });
}
test("discovery births, restoration, selected diagnostics, budgets and paired comparisons", async ({
  page,
  request,
}) => {
  test.setTimeout(100_000);
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/?workspace=research");
  await open(page, "p3-los-obstruction");
  await expect(
    page.getByLabel("Candidate search diagnostics"),
  ).not.toBeChecked();
  await expect(page.getByLabel("Research method", { exact: true })).toHaveValue(
    "DISCOVER",
  );
  await shot(page, "01-discover-selection");
  await seek(page, 1);
  await expect(page.locator(".research-accounting")).toContainText("1 reused");
  await shot(page, "02-initial-los");
  await seek(page, 6);
  await expect(page.locator(".research-accounting")).toContainText("0 reused");
  await shot(page, "03-los-disappearance");
  await seek(page, 11);
  await expect(page.locator(".research-accounting")).toContainText(
    "1 restored",
  );
  await page.getByLabel("Inspect path").selectOption({ index: 1 });
  await expect(page.locator(".research-inspector")).toContainText(
    "restored at frame 11",
  );
  await shot(page, "04-restored-los");
  await page.getByLabel("Inspect path").selectOption("");
  await page.getByLabel("Path colour").selectOption("Provenance");
  await expect(page.getByLabel("Active path legend")).toHaveCount(1);
  await expect(page.getByLabel("Active path legend")).toContainText("Restored");
  await shot(page, "09-provenance-colours");
  await page.getByLabel("Path colour").selectOption("Delay");
  await expect(page.getByLabel("Active path legend")).not.toContainText(
    "Restored",
  );
  await page.getByLabel("Path colour").selectOption("Provenance");
  const run = await open(page, "p4-reflection-entry");
  await seek(page, 7);
  const option = (
    await page.getByLabel("Inspect path").locator("option").allTextContents()
  ).find((t) => t.startsWith("specular"))!;
  await page.getByLabel("Inspect path").selectOption({ label: option });
  await expect(page.locator(".research-inspector")).toContainText(
    "new_reflection at frame 7",
  );
  await shot(page, "05-new-reflection");
  await shot(page, "06-selected-surface");
  await page.getByLabel("Candidate search diagnostics").check();
  await page.getByLabel("Selected candidate").selectOption({ index: 1 });
  await expect(page.getByTestId("candidate-inspector")).toContainText(
    "accepted",
  );
  await page.getByTestId("candidate-inspector").scrollIntoViewIfNeeded();
  await shot(page, "07-candidate-inspector");
  await page
    .getByLabel("Reference recording")
    .selectOption(recording("p4-reflection-entry", "full").id);
  await expect(page.getByTestId("research-comparison")).toContainText(
    "FULL / DISCOVER",
  );
  await page.getByTestId("research-comparison").scrollIntoViewIfNeeded();
  await shot(page, "11-full-versus-discover");
  await page.getByText("Measured component timings", { exact: true }).click();
  await page
    .locator(".research-inspector details")
    .filter({
      has: page.getByText("Measured component timings", { exact: true }),
    })
    .scrollIntoViewIfNeeded();
  await shot(page, "14-computation-times");
  await page.getByText("Measured component timings", { exact: true }).click();
  await page
    .getByLabel("Reference recording")
    .selectOption(recording("p4-reflection-entry", "refit-off").id);
  await expect(page.getByTestId("research-comparison")).toContainText(
    "REFIT / DISCOVER",
  );
  await expect(page.getByTestId("research-comparison")).toContainText(
    "not ground truth",
  );
  await shot(page, "12-refit-versus-discover");
  const mismatch = await request.post(api + "/compare", {
    data: {
      reference_run_id: recording("p3-los-birth", "full").id,
      method_run_id: run.id,
      frame_index: 7,
    },
  });
  expect(mismatch.status()).toBe(409);
  await open(page, "p3-los-birth");
  await seek(page, 1);
  await page.getByLabel("Selected candidate").selectOption({ index: 0 });
  await expect(page.getByTestId("candidate-inspector")).toContainText(
    "segment_obstructed",
  );
  await page.getByTestId("candidate-inspector").scrollIntoViewIfNeeded();
  await shot(page, "08-rejected-candidate");
  await open(page, "p4-reflection-entry", "discover-budget-0");
  await seek(page, 7);
  await expect(page.getByTestId("discovery-statistics")).toContainText(
    "TRUNCATED",
  );
  await page.getByLabel("Candidate budget").scrollIntoViewIfNeeded();
  await page.getByTestId("discovery-statistics").scrollIntoViewIfNeeded();
  await shot(page, "10-search-budget");
  await page.getByLabel("Candidate search diagnostics").uncheck();
  await open(page, "p3-urban-reflections");
  await seek(page, 1);
  await expect(page.locator(".research-inspector")).toContainText(
    "near_grazing_outside_verified_reuse_domain",
  );
  await shot(page, "15-grazing-fallback");
  expect(errors).toEqual([]);
});

test("genuine urban discovery execution remains interactive and exact replay records video", async ({
  page,
}) => {
  test.setTimeout(100_000);
  await page.goto("/?workspace=research");
  await open(page, "p4-urban-near-reflections");
  await page.evaluate(() => window.waveTwinCity!.orbit(600));
  const posted = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/research/runs") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Compute recording", exact: true })
    .click();
  const submitted = await (await posted).json();
  await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  const orbit = page.evaluate(() => window.waveTwinCity!.orbit(45000));
  const started = performance.now();
  await page.getByLabel("Path colour").selectOption("Delay");
  await expect(page.getByLabel("Path colour")).toHaveValue("Delay");
  const interactionMs = performance.now() - started;
  await expect(page.locator(".research-config")).toContainText(
    "completed / 17 of 17 frames",
    { timeout: 90000 },
  );
  await page.evaluate(() => window.waveTwinCity!.stopOrbit());
  await orbit;
  const metrics = await page.evaluate(() => window.waveTwinCity!.snapshot());
  const samples = [...metrics.frameTimesMs].sort((a, b) => a - b);
  const mean = samples.reduce((a, b) => a + b, 0) / samples.length;
  await writeFile(
    path.join(evidence, "discovery-renderer.json"),
    JSON.stringify(
      {
        run: submitted.id,
        scope:
          "Actual render callbacks during complete DISCOVER worker lifecycle including initialization; independent of solver update rate",
        interactionMs,
        mean_camera_fps: 1000 / mean,
        median_ms: samples[Math.floor(samples.length * 0.5)],
        p95_ms: samples[Math.floor(samples.length * 0.95)],
        ...metrics,
      },
      null,
      2,
    ),
  );
  expect(samples.length).toBeGreaterThan(30);
  expect(1000 / mean).toBeGreaterThanOrEqual(30);
  await seek(page, 1);
  await expect(page.locator(".research-accounting")).toContainText("3 reused");
  const replay = page;
  await open(replay, "p4-urban-heldout-reflections");
  await replay.getByLabel("Path colour").selectOption("Provenance");
  // Native Chrome recording of the actual WebGL canvas; no ffmpeg dependency.
  const video = replay.evaluate(async () => {
    const canvas = document.querySelector(
      ".research-viewport canvas",
    ) as HTMLCanvasElement;
    const stream = canvas.captureStream(30);
    const recorder = new MediaRecorder(stream, {
      mimeType: "video/webm;codecs=vp8",
    });
    const chunks: Blob[] = [];
    recorder.ondataavailable = (e) => {
      if (e.data.size) chunks.push(e.data);
    };
    const finished = new Promise<number[]>((resolve) => {
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        resolve(
          Array.from(new Uint8Array(await new Blob(chunks).arrayBuffer())),
        );
      };
    });
    recorder.start();
    setTimeout(() => recorder.stop(), 4500);
    return finished;
  });
  await replay
    .getByRole("button", { name: "Play replay", exact: true })
    .click();
  await replay.waitForTimeout(2800);
  await replay
    .getByRole("button", { name: "Pause replay", exact: true })
    .click();
  await seek(replay, 10);
  await shot(replay, "13-urban-discovery-playback");
  await replay.waitForTimeout(1000);
  const bytes = await video;
  expect(bytes.length).toBeGreaterThan(10000);
  await writeFile(
    path.join(evidence, "urban-discovery-playback.webm"),
    Buffer.from(bytes),
  );
  await page.setContent(
    '<video muted controls style="width:100%;max-height:95vh"></video>',
  );
  await page.locator("video").evaluate(
    (element, source) => {
      const video = element as HTMLVideoElement;
      video.src = source;
    },
    "data:video/webm;base64," + Buffer.from(bytes).toString("base64"),
  );
  await expect
    .poll(() =>
      page.locator("video").evaluate((v) => (v as HTMLVideoElement).videoWidth),
    )
    .toBeGreaterThan(0);
  await page.locator("video").evaluate((v) => (v as HTMLVideoElement).play());
  await page.waitForTimeout(1000);
  await page
    .locator("video")
    .screenshot({ path: path.join(evidence, "video-inspection.png") });
});
