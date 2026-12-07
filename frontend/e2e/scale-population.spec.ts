import { test, expect } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
test("64 recorded B2 receivers remain interactive with bounded replay resources", async ({
  page,
  request,
}) => {
  test.setTimeout(90000);
  const out = path.resolve("../docs/phase10/browser/regression/phase8/screenshots");
  await mkdir(out, { recursive: true });
  const list = await (await request.get("/api/research/runs")).json();
  const run = list.runs.find(
    (r: { scenario: { id: string }; method: { id: string }; state: string }) =>
      r.scenario.id === "p8-b2-r64-v8" &&
      r.method.id === "FULL" &&
      r.state === "completed",
  );
  expect(run).toBeTruthy();
  await page.goto("/?workspace=research");
  await page
    .getByLabel("Research recording", { exact: true })
    .selectOption(run.id);
  await expect(page.locator(".research-accounting")).toContainText("FULL:");
  await page.waitForFunction(
    () => (window.waveTwinCity?.snapshot().triangles ?? 0) > 40000,
  );
  await page.waitForTimeout(300);
  await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  await page.getByRole("button", { name: "Play replay", exact: true }).click();
  await page.evaluate(() => window.waveTwinCity!.orbit(3500));
  const metrics = await page.evaluate(() => window.waveTwinCity!.snapshot());
  const resources = [];
  for (const index of [0, 4, 0, 4]) {
    const slider = page.getByLabel("Research frame", { exact: true });
    await slider.focus();
    await slider.press(index === 0 ? "Home" : "End");
    await expect(page.locator("output")).toContainText(`Frame ${index} /`);
    await page.waitForTimeout(300);
    resources.push(
      await page.evaluate(() => window.waveTwinCity!.snapshot().geometries),
    );
  }
  await page.screenshot({ path: path.join(out, "24-64-receivers.png") });
  await writeFile(
    path.join(out, "population.json"),
    JSON.stringify(
      {
        run: run.id,
        receivers: run.scenario.receivers.length,
        vehicles: run.scenario.vehicles.length,
        metrics,
        resources,
      },
      null,
      2,
    ),
  );
  expect(resources[1]).toBe(resources[3]);
});
