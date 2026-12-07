import { test, expect, type Page } from "@playwright/test";
import { mkdir, writeFile, readFile } from "node:fs/promises";
import path from "node:path";
const evidence = path.resolve("../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/screenshots");

test("recorded CUDA profiler null metrics and clean city visual recheck", async ({
  page,
}) => {
  const identity = JSON.parse(
    await readFile(path.resolve("../docs/phase6/screenshots/renderer.json"), "utf8"),
  ).run;
  await page.goto("/?workspace=research");
  await page
    .getByLabel("Research recording", { exact: true })
    .selectOption(identity);
  await expect(page.locator(".research-viewport canvas")).toBeVisible();
  await seek(page, 3);
  await page.getByRole("button", { name: "Perspective", exact: true }).click();
  await page
    .getByRole("button", { name: "Collapse controls", exact: true })
    .click();
  await page.waitForTimeout(400);
  await shot(page, "15-clean-city");
  await page.getByRole("button", { name: "Frame execution profile", exact: true }).click();
  await page
    .getByLabel("Recorded benchmark")
    .selectOption("kernels-20261206T195849Z");
  await page
    .getByRole("heading", {
      name: "Numerical correctness & measured operation speedup",
      exact: true,
    })
    .scrollIntoViewIfNeeded();
  await expect(page.getByRole("dialog")).toContainText("Not defined");
  await expect(page.getByRole("dialog")).not.toContainText("undefined");
  await shot(page, "13-numerical-correctness");
});
async function seek(page: Page, index: number) {
  const slider = page.getByRole("slider", { name: "Research frame" });
  await slider.focus();
  await slider.press("Home");
  for (let i = 0; i < index; i++) await slider.press("ArrowRight");
  await expect(page.locator("output")).toContainText(`Frame ${index} /`);
  await page.waitForTimeout(250);
}
async function shot(page: Page, name: string) {
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(evidence, name + ".png") });
}
test("custom CUDA urban execution, profiler evidence and replay", async ({
  page,
  request,
}) => {
  test.setTimeout(150000);
  await mkdir(evidence, { recursive: true });
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/?workspace=research");
  await page
    .getByLabel("Research scenario", { exact: true })
    .selectOption("p5-urban-multi");
  await page
    .getByLabel("Research method", { exact: true })
    .selectOption("ADAPT");
  await page
    .getByLabel("Execution backend", { exact: true })
    .selectOption("CPU");
  await shot(page, "01-cpu-selection");
  await page
    .getByLabel("Execution backend", { exact: true })
    .selectOption("CUDA");
  await shot(page, "02-cuda-selection");
  const posted = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/research/runs") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Compute recording", exact: true })
    .click();
  const run = await (await posted).json();
  expect(run.execution.backend).toBe("CUDA");
  expect(run.execution.strict).toBe(true);
  await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  const orbit = page.evaluate(() => window.waveTwinCity!.orbit(90000));
  const start = performance.now();
  await page.getByLabel("Path colour").selectOption("Provenance");
  const interactionMs = performance.now() - start;
  await expect(page.locator(".research-config")).toContainText(
    "completed / 17 of 17 frames",
    { timeout: 90000 },
  );
  await page.evaluate(() => window.waveTwinCity!.stopOrbit());
  await orbit;
  const metrics = await page.evaluate(() => window.waveTwinCity!.snapshot());
  const mean =
    metrics.frameTimesMs.reduce((a, b) => a + b, 0) /
    metrics.frameTimesMs.length;
  await writeFile(
    path.join(evidence, "renderer.json"),
    JSON.stringify(
      {
        run: run.id,
        interactionMs,
        mean_callback_fps: 1000 / mean,
        ...metrics,
      },
      null,
      2,
    ),
  );
  expect(1000 / mean).toBeGreaterThanOrEqual(30);
  await page.getByRole("button", { name: "Perspective", exact: true }).click();
  await seek(page, 3);
  await page
    .getByText("Execution & kernel diagnostics", { exact: true })
    .click();
  await expect(page.getByTestId("actual-backend")).toContainText("CUDA_HYBRID");
  await shot(page, "03-genuine-cuda");
  const frame = await (
    await request.get(
      `http://127.0.0.1:8017/api/research/runs/${run.id}/frames/3`,
    )
  ).json();
  expect(frame.execution.kernels).toContain("visibility_pairs");
  expect(frame.execution.work_items).toBeGreaterThan(0);
  expect(frame.accounting.validated_reused_paths).toBeGreaterThan(0);
  await page.getByText("Scheduler inspector", { exact: true }).click();
  await page.getByLabel("Scheduler receiver").selectOption("rx-fast");
  await page.getByText("Scheduler inspector", { exact: true }).click();
  await page.waitForTimeout(300);
  await page.locator(".research-viewport canvas").hover();
  await page.mouse.wheel(0, 600);
  await page.waitForTimeout(300);
  await shot(page, "04-urban-propagation");
  await shot(page, "07-kernel-inspector");
  await shot(page, "08-thread-block-launch");
  await page
    .getByText("Complete frame timing breakdown", { exact: true })
    .click();
  await shot(page, "12-frame-breakdown");
  await seek(page, 12);
  await expect(page.locator(".gpu-inspector")).toContainText(
    "Sionna FULL executed",
  );
  await shot(page, "14-full-fallback");
  await seek(page, 3);
  await page.getByRole("button", { name: "Frame execution profile", exact: true }).click();
  const dialog = page.getByRole("dialog", { name: "GPU Profiler" });
  await expect(dialog).toContainText("NVIDIA GeForce");
  await shot(page, "05-gpu-profiler");
  await shot(page, "06-device-telemetry");
  const options = await page
    .getByLabel("Recorded benchmark")
    .locator("option")
    .evaluateAll((a) => a.map((o) => (o as HTMLOptionElement).value));
  const micro = options.find((x) => x.startsWith("kernels-"))!;
  await page.getByLabel("Recorded benchmark").selectOption(micro);
  await shot(page, "10-crossover");
  await shot(page, "11-transfer-overhead");
  await dialog
    .getByText("Numerical correctness & measured operation speedup", {
      exact: true,
    })
    .scrollIntoViewIfNeeded();
  await shot(page, "13-numerical-correctness");
  const pipeline = options.find((x) => x === "pipeline-20261206T200048Z")!;
  await page.getByLabel("Recorded benchmark").selectOption(pipeline);
  await page.getByLabel("Recorded benchmark").scrollIntoViewIfNeeded();
  await shot(page, "09-cpu-gpu-comparison");
  await page
    .getByRole("button", { name: "Return to city", exact: true })
    .click();
  const video = page
    .locator(".research-viewport canvas")
    .evaluate(async (c) => {
      const stream = (c as HTMLCanvasElement).captureStream(24);
      const chunks: Blob[] = [];
      const recorder = new MediaRecorder(stream, {
        mimeType: "video/webm;codecs=vp8",
      });
      recorder.ondataavailable = (e) => {
        if (e.data.size) chunks.push(e.data);
      };
      const result = new Promise<number[]>((resolve) => {
        recorder.onstop = async () => {
          stream.getTracks().forEach((t) => t.stop());
          resolve(
            Array.from(new Uint8Array(await new Blob(chunks).arrayBuffer())),
          );
        };
      });
      recorder.start();
      setTimeout(() => recorder.stop(), 4000);
      return result;
    });
  await page.getByRole("button", { name: "Play replay", exact: true }).click();
  await page.waitForTimeout(2200);
  await page.getByRole("button", { name: "Pause replay", exact: true }).click();
  const bytes = await video;
  expect(bytes.length).toBeGreaterThan(10000);
  await writeFile(
    path.join(evidence, "cuda-recorded-playback.webm"),
    Buffer.from(bytes),
  );
  await page
    .getByText("Execution & kernel diagnostics", { exact: true })
    .click();
  await page
    .getByRole("button", { name: "Collapse controls", exact: true })
    .click();
  await shot(page, "15-clean-city");
  expect(errors).toEqual([]);
  await page.setContent(
    '<video muted controls style="width:100%;max-height:95vh"></video>',
  );
  await page.locator("video").evaluate(
    (v, src) => {
      (v as HTMLVideoElement).src = src;
    },
    "data:video/webm;base64," + Buffer.from(bytes).toString("base64"),
  );
  await expect
    .poll(() =>
      page.locator("video").evaluate((v) => (v as HTMLVideoElement).videoWidth),
    )
    .toBeGreaterThan(0);
  await page.locator("video").evaluate((v) => (v as HTMLVideoElement).play());
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(evidence, "video-inspection.png") });
});
