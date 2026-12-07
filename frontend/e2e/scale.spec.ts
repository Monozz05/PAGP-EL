import { test, expect } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import type { UrbanScene } from "../src/generated/UrbanScene";

const out = path.resolve(process.env.WAVE_TWIN_EVIDENCE ?? "../docs/phase10/browser/regression/phase8/screenshots");
test("B2 city navigation, actual geometry, presets and scene disposal", async ({
  page,
  request,
}) => {
  test.setTimeout(180000);
  await mkdir(out, { recursive: true });
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/?workspace=static");
  await expect(page.getByTestId("city-viewport")).toHaveAttribute(
    "data-ready",
    "true",
  );
  const start = performance.now();
  await page
    .getByLabel("Urban scene")
    .selectOption("bengaluru-indiranagar-1200");
  await expect(page.getByTestId("city-viewport")).toHaveAttribute(
    "data-ready",
    "true",
    { timeout: 45000 },
  );
  await page.waitForFunction(() => !!window.waveTwinCity);
  const loadMs = performance.now() - start;
  const scene: UrbanScene = await (
    await request.get("/api/scenes/bengaluru-indiranagar-1200")
  ).json();
  const shot = async (n: string) => {
    await page.waitForTimeout(300);
    await page.screenshot({ path: path.join(out, n + ".png") });
  };
  await shot("01-b2-aerial");
  await shot("20-scene-selection");
  await page.getByRole("button", { name: "Top-down", exact: true }).click();
  await shot("03-road-network");
  const b = scene.objects.find(
    (o) =>
      o.category === "building" &&
      Math.abs(o.center_m[0]) < 30 &&
      Math.abs(o.center_m[1]) < 30,
  )!;
  const p = await page.evaluate((p) => window.waveTwinCity!.project(p), [
    b.center_m[0],
    b.center_m[1],
    b.height_m!,
  ] as [number, number, number]);
  await page.mouse.click(...p);
  await page
    .getByRole("button", { name: "Focus selection", exact: true })
    .click();
  await shot("02-architectural-detail");
  await page.getByRole("button", { name: "Street", exact: true }).click();
  await shot("04-street");
  await page.getByRole("button", { name: "Fit scene", exact: true }).click();
  await page.getByLabel("Visualization mode").selectOption("Scientific");
  await shot("09-rf-geometry");
  await page.getByLabel("Visualization mode").selectOption("Materials");
  await shot("10-materials");
  await page.getByLabel("Visualization mode").selectOption("Architectural");
  await page.getByRole("button", { name: /TX TX-01/ }).click();
  await page.getByRole("button", { name: "Focus entity", exact: true }).click();
  await page.getByLabel("Path type").selectOption("All");
  await shot("08-genuine-propagation");
  const metrics = [];
  for (const [i, quality] of ["Performance", "Balanced", "Ultra"].entries()) {
    await page.getByLabel("Quality", { exact: true }).selectOption(quality);
    await page.getByRole("button", { name: "Fit scene", exact: true }).click();
    await page.waitForTimeout(300);
    await page.evaluate(() => window.waveTwinCity!.resetMetrics());
    await page.evaluate(() => window.waveTwinCity!.orbit(2500));
    const m = await page.evaluate(() => window.waveTwinCity!.snapshot());
    const times = m.frameTimesMs.slice().sort((a, b) => a - b);
    metrics.push({
      quality,
      ...m,
      medianCallbackMs: times[Math.floor(times.length * 0.5)],
      p95CallbackMs: times[Math.floor(times.length * 0.95)],
    });
    await shot(`${16 + i}-${quality.toLowerCase()}`);
  }
  await page.getByLabel("Quality", { exact: true }).selectOption("Balanced");
  await page.getByRole("button", { name: "Scene panel", exact: true }).click();
  await page.getByRole("button", { name: "Inspector", exact: true }).click();
  await shot("19-clean-city");
  const resources = [];
  for (const id of [
    "bengaluru-indiranagar-300",
    "bengaluru-indiranagar-1200",
    "bengaluru-indiranagar-300",
    "bengaluru-indiranagar-1200",
  ]) {
    await page.getByLabel("Urban scene").selectOption(id);
    await expect(page.getByTestId("city-viewport")).toHaveAttribute(
      "data-ready",
      "true",
      { timeout: 45000 },
    );
    await page.waitForTimeout(300);
    await page.waitForFunction(() => !!window.waveTwinCity);
    resources.push({
      id,
      ...(await page.evaluate(() => window.waveTwinCity!.snapshot())),
    });
  }
  const before = await page.evaluate(
    () => window.waveTwinCity!.snapshot().frames,
  );
  await page.waitForTimeout(500);
  const idleFrames =
    (await page.evaluate(() => window.waveTwinCity!.snapshot().frames)) -
    before;
  await writeFile(
    path.join(out, "renderer.json"),
    JSON.stringify(
      {
        loadMs,
        metrics,
        resources,
        idleFrames,
        errors,
        scope:
          "Actual headless Chromium render callback intervals; not guaranteed displayed FPS",
      },
      null,
      2,
    ),
  );
  expect(errors).toEqual([]);
  expect(idleFrames).toBe(0);
  expect(resources[1].geometries).toBe(resources[3].geometries);
});
