import { test, expect } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
const out = path.resolve("../docs/phase10/browser/regression/phase8/regression/phase7/screenshots");
test("genuine coverage workspace, binary replay, cell inspection and profiler", async ({
  page,
  request,
}) => {
  test.setTimeout(120000);
  await mkdir(out, { recursive: true });
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const list = await (await request.get("/api/coverage")).json();
  const runs = list.runs.filter(
    (r: { state: string }) => r.state === "completed",
  );
  await page.goto("/?workspace=coverage");
  await page
    .getByLabel("Saved map", { exact: true })
    .selectOption("p7-urban-preview");
  await expect(page.locator("canvas")).toBeVisible();
  await expect(page.locator(".coverage-legend")).toContainText("1.5 m");
  const shot = async (name: string) => {
    await page.waitForTimeout(250);
    await page.screenshot({ path: path.join(out, name + ".png") });
  };
  await expect(page.getByRole("combobox", {name:"Scene",exact:true})).toHaveValue("bengaluru-indiranagar-300");
  await expect(page.locator(".coverage-legend")).not.toContainText("Different job selected");
  await shot("01-workspace");
  await shot("02-perspective");
  await page.getByRole("button", { name: "Top-down", exact: true }).click();
  await shot("03-top-down");
  await page.waitForFunction(() => !!window.waveTwinCity);
  const p = await page.evaluate(() =>
    window.waveTwinCity!.project([74.4694, -30.6998, 1.5]),
  );
  await page.mouse.click(p[0] + 12, p[1] + 12);
  await expect(page.getByTestId("coverage-cell")).toBeVisible();
  await shot("05-cell-inspection");
  await page.getByRole("button", { name: "Street", exact: true }).click();
  await shot("04-street");
  await page.getByRole("button", { name: "Perspective", exact: true }).click();
  await page.getByLabel("Coverage opacity").fill("0.35");
  await shot("08-opacity");
  await page.getByLabel("Automatic colour range").uncheck();
  await shot("09-fixed-scale");
  for (const [match, name] of [
    ["urban-5-5-", "06-height"],
    ["urban-2-1-5-", "07-resolution"],
    ["verified-controlled-0-", "10-before"],
    ["verified-controlled-8-", "11-during"],
    ["verified-controlled-16-", "12-after"],
  ]) {
    const r = runs.find((r: { id: string }) => r.id.includes(match));
    if (r) {
      await page.getByLabel("Saved map", { exact: true }).selectOption(r.id);
      await expect(page.locator(".coverage-job")).toContainText(
        "Saved immutable",
      );
      await expect(page.locator(".coverage-legend")).not.toContainText("Different job selected");
      await page.waitForTimeout(200);
      await shot(name);
    }
  }
  await page
    .getByLabel("Saved map", { exact: true })
    .selectOption("p7-urban-preview");
  await page.waitForTimeout(1000);
  await page.reload();
  await page
    .getByLabel("Saved map", { exact: true })
    .selectOption("p7-urban-preview");
  await expect(page.locator("canvas")).toBeVisible();
  await expect(page.locator(".coverage-legend")).not.toContainText("Different job selected");
  await shot("13-retrieval");
  await shot("14-statistics");
  await page.getByRole("button", { name: "Map execution profile", exact: true }).click();
  await expect(page.getByRole("dialog")).toContainText(
    "Native Sionna coverage computation",
  );
  await shot("15-profiler");
  await page.getByRole("button", { name: "Return to city" }).click();
  await page.getByRole("button", { name: "Collapse panels" }).click();
  await shot("16-clean-city");
  await page.evaluate(() => window.waveTwinCity!.resetMetrics());
  await page.evaluate(() => window.waveTwinCity!.orbit(2000));
  const metrics = await page.evaluate(() => window.waveTwinCity!.snapshot());
  const texture = await page.evaluate(() => window.waveTwinCoverage);
  await writeFile(
    path.join(out, "renderer.json"),
    JSON.stringify(
      {
        metrics,
        texture,
        scope: "Render callbacks during controlled orbit, not visible FPS",
        errors,
      },
      null,
      2,
    ),
  );
  expect(errors).toEqual([]);
});

test("coverage submission, responsive generation, cache hit, binary and exports", async ({
  page,
  request,
}) => {
  test.setTimeout(90000);
  await mkdir(out, { recursive: true });
  await page.goto("/?workspace=coverage");
  await page
    .getByLabel("Saved map", { exact: true })
    .selectOption("p7-urban-preview");
  await expect(page.locator("canvas")).toBeVisible();
  await page
    .getByRole("combobox", { name: "Scene", exact: true })
    .selectOption("dynamic-free-space");
  await page.getByText("Advanced configuration", { exact: true }).click();
  await page
    .getByRole("spinbutton", { name: "Seed", exact: true })
    .fill(String(Date.now() % 1000000000));
  await page
    .getByRole("textbox", {
      name: "Transmitters JSON (blank restores defaults)",
      exact: true,
    })
    .fill('[{"id":"tx-01","position_m":[-10,0,8],"power_dbm":30}]');
  await page
    .getByRole("button", { name: "Generate coverage", exact: true })
    .click();
  await expect(page.getByLabel("Saved map", { exact: true })).toHaveValue(/^coverage-/);
  const id = await page.getByLabel("Saved map", { exact: true }).inputValue();
  const start = Date.now();
  await page.getByRole("button", { name: "Top-down", exact: true }).click();
  const interactionMs = Date.now() - start;
  await expect
    .poll(
      async () =>
        (await (await request.get(`/api/coverage/${id}`)).json()).state,
      { timeout: 45000 },
    )
    .toBe("completed");
  await expect(page.locator(".coverage-legend")).toContainText("Static scene");
  await page.waitForTimeout(1200);
  const result = await (await request.get(`/api/coverage/${id}/result`)).json();
  const cached = await (
    await request.post("/api/coverage", { data: result.config })
  ).json();
  expect(cached.id).toBe(id);
  expect(
    (await request.get(`/api/coverage/${id}/file/arrays.npz`)).ok(),
  ).toBeTruthy();
  const csv = await request.get(`/api/coverage/${id}/export.csv`);
  expect(await csv.text()).toContain("gain_linear,gain_db,power_w,power_dbm");
  await page.getByText("Comparison & exports", { exact: true }).click();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: "Export discrete map PNG" }).click();
  const download = await downloadPromise;
  await download.saveAs(path.join(out, "exported-map.png"));
  await page.getByRole("button", { name: "Perspective", exact: true }).click();
  await page.waitForTimeout(300);
  const video = await page.evaluate(async () => {
    const canvas = document.querySelector("canvas")!;
    const stream = canvas.captureStream(20);
    const recorder = new MediaRecorder(stream, { mimeType: "video/webm" });
    const chunks: BlobPart[] = [];
    recorder.ondataavailable = (e) => chunks.push(e.data);
    const stopped = new Promise<void>((resolve) => {
      recorder.onstop = () => resolve();
    });
    recorder.start();
    const stopTimer = setTimeout(() => recorder.stop(), 3500);
    await window.waveTwinCity!.orbit(2500);
    await stopped;
    clearTimeout(stopTimer);
    await stopped;
    stream.getTracks().forEach((t) => t.stop());
    return Array.from(
      new Uint8Array(
        await new Blob(chunks, { type: "video/webm" }).arrayBuffer(),
      ),
    );
  });
  await writeFile(
    path.join(out, "coverage-navigation.webm"),
    Buffer.from(video),
  );
  await writeFile(
    path.join(out, "generation.json"),
    JSON.stringify(
      {
        id,
        interactionMs,
        cachedId: cached.id,
        videoBytes: video.length,
        timings: result.timings_s,
      },
      null,
      2,
    ),
  );
  expect(video.length).toBeGreaterThan(1000);
  await page.setContent(
    '<video muted controls style="width:100%;height:90vh"></video>',
  );
  await page.locator("video").evaluate(
    (element, src) => {
      (element as HTMLVideoElement).src = src;
    },
    "data:video/webm;base64," + Buffer.from(video).toString("base64"),
  );
  await page.waitForFunction(() => {
    const v = document.querySelector("video")!;
    return v.readyState >= 2 && v.videoWidth > 0;
  });
  await page.locator("video").evaluate((element) => {
    (element as HTMLVideoElement).currentTime = 0.5;
  });
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(out, "17-video-inspection.png") });
});
