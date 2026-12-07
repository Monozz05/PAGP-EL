import { test, expect } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
const out = path.resolve("../docs/phase10/browser/regression/phase8/screenshots");

test("B2 actual million-cell map, multi-transmitter and recorded snapshots", async ({
  page,
  request,
}) => {
  test.setTimeout(120000);
  await mkdir(out, { recursive: true });
  const library = await (await request.get("/api/coverage")).json();
  const choose = (label: string) =>
    library.runs.find(
      (r: { id: string; state: string }) =>
        r.id.startsWith("p8-coverage-" + label + "-") &&
        r.state === "completed",
    ).id as string;
  const five = choose("cell-5"),
    one = choose("cell-1");
  await page.goto("/?workspace=coverage");
  const load = async (id: string) => {
    await page.getByLabel("Saved map", { exact: true }).selectOption(id);
    await expect(
      page.getByRole("combobox", { name: "Scene", exact: true }),
    ).toHaveValue("bengaluru-indiranagar-1200");
    await expect(page.locator(".coverage-legend")).not.toContainText(
      "Different job selected",
    );
    await page.waitForFunction(() => !!window.waveTwinCity);
    await page.waitForTimeout(400);
  };
  await load(five);
  await page.getByRole("button", { name: "Top-down", exact: true }).click();
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(out, "11-b2-radio-map.png") });
  const result = await (
    await request.get(`/api/coverage/${five}/result`)
  ).json();
  const bytes = await (
    await request.get(`/api/coverage/${five}/file/gain.f32`)
  ).body();
  const gains = new Float32Array(
    bytes.buffer.slice(bytes.byteOffset, bytes.byteOffset + bytes.byteLength),
  );
  const mask = await (
    await request.get(`/api/coverage/${five}/file/mask.u8`)
  ).body();
  const [, rows, cols] = result.shape,
    c = result.config;
  const index = gains.findIndex(
    (g, i) =>
      g > 0 &&
      mask[i] === 3 &&
      Math.abs(
        ((i % cols) + 0.5 - cols / 2) * c.cell_size_m -
          c.transmitters[0].position_m[0],
      ) > 20,
  );
  expect(index).toBeGreaterThanOrEqual(0);
  const position: [number, number, number] = [
    c.center_m[0] + ((index % cols) + 0.5 - cols / 2) * c.cell_size_m,
    c.center_m[1] + (Math.floor(index / cols) + 0.5 - rows / 2) * c.cell_size_m,
    c.height_m,
  ];
  const p = await page.evaluate(
    (p) => window.waveTwinCity!.project(p),
    position,
  );
  await page.mouse.click(...p);
  await expect(page.getByTestId("coverage-cell")).toBeVisible();
  await page.screenshot({ path: path.join(out, "12-b2-cell-inspection.png") });
  await load(one);
  const large = await (await request.get(`/api/coverage/${one}/result`)).json();
  expect(large.shape).toEqual([1, 1000, 1000]);
  await page.screenshot({ path: path.join(out, "23-million-cell-map.png") });
  await load(choose("multi"));
  await page.getByLabel("Metric", { exact: true }).selectOption("assignment");
  await page.screenshot({ path: path.join(out, "22-two-transmitters.png") });
  await page.getByLabel("Metric", { exact: true }).selectOption("rss");
  for (const i of [0, 2, 4]) {
    await load(choose("snapshot-" + i));
    await expect(page.locator(".coverage-legend")).toContainText(
      "Locked snapshot",
    );
  }
  await page.screenshot({ path: path.join(out, "13-b2-dynamic-map.png") });
  await writeFile(
    path.join(out, "coverage.json"),
    JSON.stringify(
      {
        five,
        one,
        inspectedIndex: index,
        inspectedPosition: position,
        shape: large.shape,
        renderer: await page.evaluate(() => window.waveTwinCity!.snapshot()),
        texture: await page.evaluate(() => window.waveTwinCoverage),
      },
      null,
      2,
    ),
  );
});
