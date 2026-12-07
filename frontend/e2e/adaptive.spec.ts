import { test, expect, type Page } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
const evidence = path.resolve("../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/screenshots");
const stamp = "20261206T190810Z";
const id = (scenario: string, label = "adapt-b6") =>
  `p5-${scenario}-${label}-r0-${stamp}`;
async function open(page: Page, scenario: string, label = "adapt-b6") {
  const identity = id(scenario, label),
    select = page.getByLabel("Research recording", { exact: true });
  for (let n = 0; n < 20; n++) {
    if (
      await select
        .locator("option")
        .evaluateAll(
          (a, id) => a.some((o) => (o as HTMLOptionElement).value === id),
          identity,
        )
    )
      break;
    const count = await select.locator("option").count();
    await page.getByRole("button", { name: "Load older recordings" }).click();
    await expect
      .poll(() => select.locator("option").count())
      .toBeGreaterThan(count);
  }
  await select.selectOption(identity);
  await expect(page.locator(".research-accounting")).toContainText("ADAPT:");
  await expect(page.locator(".research-viewport canvas")).toBeVisible();
}
async function seek(page: Page, index: number) {
  const slider = page.getByRole("slider", { name: "Research frame" });
  await slider.focus();
  await slider.press("Home");
  for (let i = 0; i < index; i++) await slider.press("ArrowRight");
  await expect(page.locator("output")).toContainText(`Frame ${index} /`);
  await expect(page.locator(".research-accounting")).toContainText("ADAPT:");
  await page.waitForTimeout(200);
}
async function shot(page: Page, name: string) {
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(evidence, name + ".png") });
}
test("adaptive risk, allocation, fallback, paired measured charts and exact playback", async ({
  page,
  request,
}) => {
  test.setTimeout(120000);
  await mkdir(evidence, { recursive: true });
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/?workspace=research");
  await open(page, "p5-urban-multi");
  await expect(page.getByLabel("Research method", { exact: true })).toHaveValue(
    "ADAPT",
  );
  await shot(page, "01-adapt-selection");
  await page
    .getByText("Adaptive policy and advanced controls", { exact: true })
    .click();
  await expect(page.getByLabel("max_refresh_age", { exact: true })).toHaveValue(
    "12",
  );
  await shot(page, "02-policy-configuration");
  await page
    .getByText("Adaptive policy and advanced controls", { exact: true })
    .click();
  await seek(page, 8);
  await page.getByLabel("Path colour").selectOption("Receiver risk");
  await expect(page.getByLabel("Active path legend")).toContainText(
    "not RF power or confidence",
  );
  await expect(page.getByLabel("Active path legend")).toHaveCount(1);
  await page.getByText("Scheduler inspector", { exact: true }).click();
  await page.getByLabel("Scheduler receiver").selectOption("rx-fast");
  await shot(page, "03-receiver-risk");
  await page.getByLabel("Scheduler receiver").selectOption("rx-stable");
  await expect(page.locator(".risk-score")).toContainText("Low heuristic risk");
  await shot(page, "04-low-risk-receiver");
  await page.getByLabel("Scheduler receiver").selectOption("rx-fast");
  await shot(page, "06-feature-contributions");
  await page
    .getByText("Allocation by receiver", { exact: true })
    .scrollIntoViewIfNeeded();
  await shot(page, "07-budget-allocation");
  await open(page, "p5-urban-multi", "adapt-b1");
  await seek(page, 8);
  await expect(page.getByTestId("scheduler-inspector")).toContainText(
    "Insufficient budget",
  );
  await page
    .getByText("Current candidates deferred / cycle remaining", { exact: true })
    .scrollIntoViewIfNeeded();
  await shot(page, "08-search-backlog");
  await open(page, "p5-controlled-alternating");
  await seek(page, 9);
  await page.getByLabel("Scheduler receiver").selectOption("rx-fast");
  await expect(page.locator(".risk-score")).toContainText(
    "High heuristic risk",
  );
  await page.locator(".risk-score").scrollIntoViewIfNeeded();
  await shot(page, "05-high-risk-receiver");
  await open(page, "p4-reflection-entry");
  await seek(page, 7);
  await page.getByLabel("Path colour").selectOption("Provenance");
  const reflection = (
    await page.getByLabel("Inspect path").locator("option").allTextContents()
  ).find((t) => t.startsWith("specular"))!;
  await page.getByLabel("Inspect path").selectOption({ label: reflection });
  await expect(page.locator(".research-inspector")).toContainText(
    "new_reflection at frame 7",
  );
  await page.getByLabel("Inspect path").scrollIntoViewIfNeeded();
  await shot(page, "09-independent-discovery");
  await open(page, "p3-urban-reflections");
  await seek(page, 1);
  await expect(page.getByTestId("scheduler-inspector")).toContainText(
    "near_grazing_outside_verified_reuse_domain",
  );
  await page
    .getByTestId("scheduler-inspector")
    .locator("summary")
    .first()
    .scrollIntoViewIfNeeded();
  await shot(page, "10-mandatory-fallback");
  await open(page, "p5-urban-multi");
  await seek(page, 8);
  await page.getByText("Scheduler inspector", { exact: true }).click();
  await page
    .getByLabel("Reference recording")
    .selectOption(id("p5-urban-multi", "full"));
  await expect(page.getByTestId("research-comparison")).toContainText(
    "FULL / ADAPT",
  );
  await page.getByTestId("research-comparison").scrollIntoViewIfNeeded();
  await shot(page, "11-full-versus-adapt");
  for (const label of ["refit-k4", "discover-b6", "round-b6"]) {
    await page
      .getByLabel("Reference recording")
      .selectOption(id("p5-urban-multi", label));
    await expect(page.getByTestId("research-comparison")).toContainText(
      "not ground truth",
    );
  }
  await expect(page.getByTestId("research-comparison")).toContainText(
    "ROUND_ROBIN / ADAPT",
  );
  await shot(page, "12-fixed-versus-adapt");
  await page
    .getByLabel("Reference recording")
    .selectOption(id("p5-urban-multi", "full"));
  await page
    .getByText("Measured history and accuracy-cost charts", { exact: true })
    .click();
  await page.getByRole("button", { name: "Load recorded charts" }).click();
  await expect(page.getByTestId("adaptive-charts")).toBeVisible();
  await page.getByTestId("accuracy-cost").scrollIntoViewIfNeeded();
  await shot(page, "13-accuracy-cost");
  const history = await (
    await request.get(
      `http://127.0.0.1:8017/api/research/runs/${id("p5-urban-multi")}/scheduler-history?reference=${id("p5-urban-multi", "full")}`,
    )
  ).json();
  expect(history.points).toHaveLength(17);
  await page
    .getByText("Measured history and accuracy-cost charts", { exact: true })
    .click();
  await page.getByLabel("Reference recording").selectOption("");
  await page.getByLabel("Path colour").selectOption("Receiver risk");
  await page.getByRole("button", { name: "Perspective", exact: true }).click();
  await seek(page, 0);
  const video = page.evaluate(async () => {
    const canvas = document.querySelector(
      ".research-viewport canvas",
    ) as HTMLCanvasElement;
    const stream = canvas.captureStream(30),
      recorder = new MediaRecorder(stream, {
        mimeType: "video/webm;codecs=vp8",
      }),
      chunks: Blob[] = [];
    recorder.ondataavailable = (e) => {
      if (e.data.size) chunks.push(e.data);
    };
    const done = new Promise<number[]>((resolve) => {
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        resolve(
          Array.from(new Uint8Array(await new Blob(chunks).arrayBuffer())),
        );
      };
    });
    recorder.start();
    setTimeout(() => recorder.stop(), 4500);
    return done;
  });
  await page.getByRole("button", { name: "Play replay", exact: true }).click();
  await page.waitForTimeout(2500);
  await page.getByRole("button", { name: "Pause replay", exact: true }).click();
  await shot(page, "14-urban-playback");
  const bytes = await video;
  expect(bytes.length).toBeGreaterThan(10000);
  await writeFile(
    path.join(evidence, "urban-adaptive-playback.webm"),
    Buffer.from(bytes),
  );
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
  await page.waitForTimeout(1000);
  await page
    .locator("video")
    .screenshot({ path: path.join(evidence, "video-inspection.png") });
});

test("genuine adaptive urban worker preserves responsive renderer and persisted policy", async ({
  page,
  request,
}) => {
  test.setTimeout(120000);
  await mkdir(evidence, { recursive: true });
  await page.goto("/?workspace=research");
  await open(page, "p5-urban-multi");
  const posted = page.waitForResponse(
    (r) =>
      r.url().endsWith("/api/research/runs") && r.request().method() === "POST",
  );
  await page
    .getByRole("button", { name: "Compute recording", exact: true })
    .click();
  const run = await (await posted).json();
  expect(run.method.id).toBe("ADAPT");
  expect(run.method.policy.name).toBe("p5-interpretable-v1");
  await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  const orbit = page.evaluate(() => window.waveTwinCity!.orbit(90000));
  const start = performance.now();
  await page.getByLabel("Path colour").selectOption("Receiver risk");
  await expect(page.getByLabel("Path colour")).toHaveValue("Receiver risk");
  const interactionMs = performance.now() - start;
  await expect(page.locator(".research-config")).toContainText(
    "completed / 17 of 17 frames",
    { timeout: 90000 },
  );
  await page.evaluate(() => window.waveTwinCity!.stopOrbit());
  await orbit;
  const metrics = await page.evaluate(() => window.waveTwinCity!.snapshot());
  const times = metrics.frameTimesMs;
  const mean = times.reduce((a, b) => a + b, 0) / times.length;
  await writeFile(
    path.join(evidence, "adaptive-renderer.json"),
    JSON.stringify(
      {
        run: run.id,
        interactionMs,
        mean_camera_fps: 1000 / mean,
        scope:
          "Actual render callbacks during owned ADAPT worker including initialization; renderer FPS independent of solver rate",
        ...metrics,
      },
      null,
      2,
    ),
  );
  expect(times.length).toBeGreaterThan(30);
  expect(1000 / mean).toBeGreaterThanOrEqual(30);
  await seek(page, 1);
  await page.getByText("Scheduler inspector", { exact: true }).click();
  await expect(page.getByTestId("scheduler-inspector")).toContainText(
    "Budget 6 / 6",
  );
  const f = await (
    await request.get(
      `http://127.0.0.1:8017/api/research/runs/${run.id}/frames/1`,
    )
  ).json();
  expect(f.schema_version).toBe("5.0");
  expect(f.scheduler.used_budget).toBe(6);
  expect(f.accounting.validated_reused_paths).toBeGreaterThan(0);
});
