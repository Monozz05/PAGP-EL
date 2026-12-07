import { test, expect, type Page } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import type { ResearchRun } from "../src/generated/ResearchRun";
const evidence = path.resolve(
  "../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/screenshots",
);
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
async function open(page: Page, scenario: string, method = "REFIT") {
  const r =
    runs.find(
      (r) =>
        r.scenario.id === scenario &&
        r.method.id === method &&
        r.method.refresh_interval === 4 &&
        r.state === "completed" &&
        !r.id.includes("smoke"),
    ) ??
    runs.find(
      (r) =>
        r.scenario.id === scenario &&
        r.method.id === method &&
        r.state === "completed",
    );
  expect(r).toBeTruthy();
  for (let attempt = 0; attempt < 20; attempt++) {
    if (
      await page
        .getByLabel("Research recording", { exact: true })
        .locator("option")
        .evaluateAll(
          (options, id) =>
            options.some((o) => (o as HTMLOptionElement).value === id),
          r!.id,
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
    .selectOption(r!.id);
  await expect(page.locator(".research-accounting")).toContainText(
    method + ":",
  );
  return r!;
}
async function seek(page: Page, index: number) {
  const slider = page.getByRole("slider", { name: "Research frame" });
  await slider.focus();
  await slider.press("Home");
  for (let i = 0; i < index; i++) await slider.press("ArrowRight");
  await expect(page.locator("output")).toContainText("Frame " + index + " /");
  await expect(page.locator(".research-accounting")).not.toContainText(
    "Select or compute",
  );
  await page.waitForTimeout(200);
}
async function shot(page: Page, name: string) {
  await expect(page.locator(".research-viewport canvas")).toBeVisible();
  await page.waitForTimeout(250);
  await page.screenshot({ path: path.join(evidence, name + ".png") });
}
test("research recordings, independent reuse, surfaces, diagnostics and paired metrics", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/?workspace=research");
  await expect(page.getByLabel("Research recording")).toBeVisible();
  await page.getByRole("button", { name: "Load older recordings" }).click();
  await open(page, "p3-moving-free", "DISTANCE");
  await page
    .getByLabel("Research method", { exact: true })
    .selectOption("DISTANCE");
  await expect(page.getByLabel("Research method", { exact: true })).toHaveValue(
    "DISTANCE",
  );
  await shot(page, "02-method-selection");
  await open(page, "p3-planar-motion", "FULL");
  await shot(page, "01-full-reference");
  await open(page, "p3-moving-free");
  await seek(page, 1);
  await page.getByLabel("Inspect path").selectOption({ index: 1 });
  await expect(page.locator(".research-inspector")).toContainText(
    "numpy_physics",
  );
  await shot(page, "03-reused-los");
  const method = await open(page, "p3-planar-motion");
  await seek(page, 1);
  await page.getByLabel("Inspect path").selectOption({
    label: (
      await page.getByLabel("Inspect path").locator("option").allTextContents()
    ).find((t) => t.startsWith("specular"))!,
  });
  await expect(page.locator(".research-inspector")).toContainText("validated");
  await shot(page, "04-reconstructed-reflection");
  await shot(page, "05-reflection-surface");
  await shot(page, "06-topology-inspector");
  const ref = runs.find(
    (r) =>
      r.method.id === "FULL" && r.scenario_sha256 === method.scenario_sha256,
  )!;
  await page.getByLabel("Reference recording").selectOption(ref.id);
  await expect(page.getByTestId("research-comparison")).toBeVisible();
  await shot(page, "09-paired-paths");
  await page.getByTestId("research-comparison").scrollIntoViewIfNeeded();
  await shot(page, "11-numerical-error");
  await page.getByText("Measured component timings", { exact: true }).click();
  await page
    .locator(".research-inspector details")
    .filter({
      has: page.getByText("Measured component timings", { exact: true }),
    })
    .scrollIntoViewIfNeeded();
  await shot(page, "12-computation-times");
  await seek(page, 4);
  await expect(page.locator(".research-accounting")).toContainText(
    "1 FULL calls",
  );
  await shot(page, "08-full-refresh");
  await open(page, "p3-los-obstruction");
  await seek(page, 6);
  await page.getByLabel("Rejected candidate diagnostics").check();
  await expect(page.locator(".research-rejection")).toContainText("invalid");
  await shot(page, "07-invalidated-candidate");
  await open(page, "p3-urban-los");
  await seek(page, 1);
  await page.getByRole("button", { name: "Play replay", exact: true }).click();
  await page.waitForTimeout(800);
  await page.getByRole("button", { name: "Pause replay", exact: true }).click();
  await seek(page, 5);
  await shot(page, "10-urban-playback");
  const metrics = await page.evaluate(() => window.waveTwinCity?.snapshot());
  await writeFile(
    path.join(evidence, "renderer-observation.json"),
    JSON.stringify(metrics, null, 2),
  );
  expect(errors).toEqual([]);
});
test("research job executes through API and persists genuine incremental frames", async ({
  page,
}) => {
  await page.goto("/?workspace=research");
  await page
    .getByLabel("Research scenario", { exact: true })
    .selectOption("p3-stationary-free");
  await page
    .getByRole("button", { name: "Compute recording", exact: true })
    .click();
  await expect(page.locator(".research-config")).toContainText(
    "completed / 17 of 17 frames",
    { timeout: 90000 },
  );
  await seek(page, 1);
  await expect(page.locator(".research-accounting")).toContainText("1 reused");
  await page.getByLabel("Inspect path").selectOption({ index: 1 });
  await expect(page.locator(".research-inspector")).toContainText(
    "numpy_physics",
  );
});
