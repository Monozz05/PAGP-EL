import { test, expect } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import type { UrbanScene } from "../src/generated/UrbanScene";

const evidence = "../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/screenshots";
test.beforeAll(async () => {
  await mkdir(evidence, { recursive: true });
});

test("urban workstation fits a narrow browser without horizontal overflow", async ({
  page,
}) => {
  await page.setViewportSize({ width: 760, height: 900 });
  await page.goto("/?workspace=static");
  await expect(page.getByTestId("city-viewport")).toHaveAttribute(
    "data-ready",
    "true",
  );
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth <= innerWidth + 1,
    ),
  ).toBe(true);
  const canvas = await page.locator("canvas").boundingBox();
  expect(canvas!.height).toBeGreaterThanOrEqual(400);
  await page.screenshot({
    path: `${evidence}/13-narrow-workstation.png`,
    fullPage: true,
  });
});

test("real city, cameras, selection, layers and genuine persisted paths", async ({
  page,
  request,
}) => {
  test.setTimeout(90_000);
  const errors: string[] = [],
    external: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.route("**/*", (route) => {
    const url = new URL(route.request().url());
    if (
      ["http:", "https:"].includes(url.protocol) &&
      url.hostname !== "127.0.0.1"
    ) {
      external.push(url.href);
      return route.abort();
    }
    return route.continue();
  });
  const response = await request.get(
    "http://127.0.0.1:8017/api/scenes/bengaluru-indiranagar-300",
  );
  expect(response.ok()).toBeTruthy();
  const scene: UrbanScene = await response.json();
  await page.goto("/?workspace=static");
  await expect(page.getByTestId("city-viewport")).toHaveAttribute(
    "data-ready",
    "true",
  );
  await expect(
    page.getByText("Static solve complete", { exact: true }),
  ).toBeVisible();
  await expect(page.locator("canvas")).toBeVisible();
  await page.waitForTimeout(1000);
  await page.screenshot({ path: `${evidence}/01-city-overview.png` });
  await page.getByRole("button", { name: "Top-down", exact: true }).click();
  await page.waitForTimeout(350);
  expect(
    await page.evaluate(() => window.waveTwinCity!.camera().orthographic),
  ).toBe(true);
  await page.screenshot({ path: `${evidence}/03-top-down.png` });
  const tx = scene.defaults.entities.find((e) => e.kind === "transmitter")!;
  const rx = scene.defaults.entities.find((e) => e.id === "rx-01")!;
  const mid = tx.position_m.map((v, i) => (v + rx.position_m[i]) / 2) as [
    number,
    number,
    number,
  ];
  const rayPoint = await page.evaluate(
    (p) => window.waveTwinCity!.project(p),
    mid,
  );
  await page.mouse.click(...rayPoint);
  await expect(
    page.getByRole("heading", { name: "Line of sight", exact: true }),
  ).toBeVisible();
  // Actual raycast selection, through the rendered building roof.
  const building = scene.objects.find(
    (o) =>
      o.category === "building" &&
      Math.abs(o.center_m[0]) < 35 &&
      Math.abs(o.center_m[1]) < 35,
  )!;
  const position = await page.evaluate((p) => window.waveTwinCity!.project(p), [
    building.center_m[0],
    building.center_m[1],
    building.height_m!,
  ] as [number, number, number]);
  await page.mouse.click(...position);
  await expect(
    page.getByRole("heading", { name: building.name, exact: true }),
  ).toBeVisible();
  await page.screenshot({ path: `${evidence}/07-building-inspector.png` });
  await page
    .getByRole("button", { name: "Focus selection", exact: true })
    .click();
  await page.waitForTimeout(350);
  await page.screenshot({ path: `${evidence}/02-detailed-perspective.png` });
  await page.getByRole("button", { name: "Street", exact: true }).click();
  await page.waitForTimeout(350);
  await page.screenshot({ path: `${evidence}/04-street-level.png` });
  await page.getByRole("button", { name: "Fit scene", exact: true }).click();
  await page.getByLabel("Visualization mode").selectOption("Scientific");
  await page.waitForTimeout(350);
  await page.screenshot({ path: `${evidence}/05-scientific-geometry.png` });
  await page.getByLabel("Visualization mode").selectOption("Materials");
  await page.waitForTimeout(350);
  await page.screenshot({ path: `${evidence}/06-materials.png` });
  await page.getByLabel("Visualization mode").selectOption("Architectural");
  await page.getByRole("button", { name: /TX TX-01/ }).click();
  await expect(
    page.getByRole("heading", { name: "TX-01", exact: true }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Focus entity", exact: true }).click();
  await page.waitForTimeout(350);
  await page.screenshot({ path: `${evidence}/08a-transmitter.png` });
  await page.getByRole("button", { name: /RX RX-01/ }).click();
  await page.getByRole("button", { name: "Focus entity", exact: true }).click();
  await page.waitForTimeout(350);
  await page.screenshot({ path: `${evidence}/08b-receiver.png` });
  await page.getByRole("button", { name: "Fit scene", exact: true }).click();
  await page.getByLabel("Path type").selectOption("LOS");
  await page
    .getByRole("button", { name: /Inspect rx-01-path-/ })
    .first()
    .click();
  await expect(
    page.getByRole("heading", { name: "Line of sight", exact: true }),
  ).toBeVisible();
  await page.screenshot({ path: `${evidence}/09-actual-los.png` });
  await page.getByLabel("Path type").selectOption("Reflected");
  await page
    .getByRole("button", { name: /Inspect rx-01-path-/ })
    .first()
    .click();
  await expect(
    page.getByRole("heading", { name: "Specular reflection", exact: true }),
  ).toBeVisible();
  await page.screenshot({ path: `${evidence}/10-actual-reflection.png` });
  await page.getByLabel("Receiver filter").selectOption("rx-02");
  await expect(
    page.getByRole("button", { name: /Inspect rx-02-path-/ }),
  ).toHaveCount(1);
  await page.getByLabel("Path color").selectOption("Gain");
  await page.getByLabel("Path color").selectOption("Delay");
  await expect(page.locator(".path-legend")).toContainText("ns");
  await page.getByRole("button", { name: "Layers", exact: true }).click();
  const before = await page.evaluate(
    () => window.waveTwinCity!.snapshot().triangles,
  );
  await page.getByLabel("Buildings", { exact: true }).uncheck();
  await page.waitForTimeout(200);
  const after = await page.evaluate(
    () => window.waveTwinCity!.snapshot().triangles,
  );
  expect(after).toBeLessThan(before);
  await page.getByLabel("Buildings", { exact: true }).check();
  for (const label of [
    "Roads & ground",
    "Transmitters & receivers",
    "Propagation paths",
    "Reflection points",
    "Selected labels",
    "Solver mesh edges",
    "Visual details & pavements",
  ]) {
    const toggle = page.getByLabel(label, { exact: true });
    const checked = await toggle.isChecked();
    await toggle.setChecked(!checked);
    await toggle.setChecked(checked);
  }
  await page.getByRole("button", { name: "Scene panel", exact: true }).click();
  await page.getByRole("button", { name: "Inspector", exact: true }).click();
  await page.getByRole("button", { name: /^Propagation/ }).click();
  await page.getByRole("button", { name: "Fit scene", exact: true }).click();
  await page.waitForTimeout(400);
  await page.screenshot({ path: `${evidence}/12-panels-collapsed.png` });
  expect(errors).toEqual([]);
  expect(external).toEqual([]);
  await writeFile(
    "../docs/phase10/browser/regression/phase8/regression/phase7/regression/phase6/regression/phase5/regression/phase4/regression/phase3/regression/phase2/phase1-regression/browser-visual-checks.json",
    JSON.stringify(
      {
        errors,
        external,
        scene_sha256: scene.scene_sha256,
        graphics: await page.evaluate(() => window.waveTwinCity!.snapshot()),
      },
      null,
      2,
    ),
  );
});

test("backend failure, invalid settings and stale result protection", async ({
  page,
}) => {
  await page.goto("/?workspace=static");
  await expect(
    page.getByText("Static solve complete", { exact: true }),
  ).toBeVisible();
  await page
    .getByRole("button", { name: "Simulation Lab", exact: true })
    .click();
  await page.getByLabel("Carrier frequency (GHz)", { exact: true }).fill("0");
  await expect(
    page.getByText("Configuration edited", { exact: true }),
  ).toBeVisible();
  await expect(page.getByRole("button", { name: /Inspect rx-/ })).toHaveCount(
    0,
  );
  await page
    .getByRole("button", { name: "Run simulation", exact: true })
    .click();
  await expect(page.getByRole("alert")).toContainText("422");
  await page.route("**/api/**", (route) => route.abort());
  await page.reload();
  // Phase 10: connection state moved from the per-workspace topbar to the application shell.
  await expect(page.getByRole("status").filter({ hasText: "API offline" })).toBeVisible();
  await expect(
    page.getByRole("alert").filter({ hasText: "Local API unavailable." }),
  ).toBeVisible();
  await expect(
    page.getByText("Local scene unavailable", { exact: true }),
  ).toBeVisible();
  await expect(
    page.getByRole("button", { name: "Run simulation", exact: true }),
  ).toBeDisabled();
});
