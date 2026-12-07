import { test, expect } from "@playwright/test";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";

const out = path.resolve("../docs/phase10/browser/regression/phase8/screenshots");
test("actual B2 multi-entity replay and follow camera", async ({
  page,
  request,
}) => {
  test.setTimeout(120000);
  await mkdir(out, { recursive: true });
  const library = await (await request.get("/api/research/runs")).json();
  const run = library.runs.find(
    (r: { scenario: { id: string }; method: { id: string }; state: string }) =>
      r.scenario.id === "p8-b2-r16-v8" &&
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
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(out, "07-multiple-receivers.png") });
  await page
    .getByLabel("Follow entity", { exact: true })
    .selectOption(run.scenario.vehicles[0].id);
  await page.getByRole("button", { name: "Street", exact: true }).click();
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(out, "06-vehicle-follow.png") });
  const first = await (
    await request.get(`/api/research/runs/${run.id}/frames/0`)
  ).json();
  const last = await (
    await request.get(`/api/research/runs/${run.id}/frames/4`)
  ).json();
  expect(first.state_sha256).not.toBe(last.state_sha256);
  await page.getByRole("button", { name: "Play replay", exact: true }).click();
  const video = await page.evaluate(async () => {
    const stream = document.querySelector("canvas")!.captureStream(20);
    const recorder = new MediaRecorder(stream, {
      mimeType: "video/webm;codecs=vp8",
    });
    const chunks: BlobPart[] = [];
    recorder.ondataavailable = (e) => chunks.push(e.data);
    const done = new Promise<void>((resolve) => {
      recorder.onstop = () => resolve();
    });
    recorder.start(200);
    setTimeout(() => recorder.stop(), 3500);
    await window.waveTwinCity!.orbit(2500);
    await done;
    stream.getTracks().forEach((t) => t.stop());
    return Array.from(
      new Uint8Array(
        await new Blob(chunks, { type: "video/webm" }).arrayBuffer(),
      ),
    );
  });
  expect(video.length).toBeGreaterThan(1000);
  await writeFile(path.join(out, "b2-replay.webm"), Buffer.from(video));
  await page.screenshot({ path: path.join(out, "05-moving-vehicles.png") });
  await page.getByRole("button", { name: "Frame execution profile", exact: true }).click();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(out, "14-b2-profiler.png") });
  await writeFile(
    path.join(out, "replay.json"),
    JSON.stringify(
      {
        run: run.id,
        firstState: first.state_sha256,
        lastState: last.state_sha256,
        videoBytes: video.length,
      },
      null,
      2,
    ),
  );
  await page.setContent(
    '<video muted controls style="width:100%;height:90vh"></video>',
  );
  await page.locator("video").evaluate(
    (el, src) => {
      (el as HTMLVideoElement).src = src;
    },
    "data:video/webm;base64," + Buffer.from(video).toString("base64"),
  );
  await page.waitForFunction(() => {
    const v = document.querySelector("video")!;
    return v.readyState >= 2 && v.videoWidth > 0;
  });
  await page.locator("video").evaluate(async (el) => {
    await (el as HTMLVideoElement).play();
  });
  await page.waitForFunction(
    () => document.querySelector("video")!.currentTime > 0.3,
  );
  await page.locator("video").evaluate((el) => {
    (el as HTMLVideoElement).pause();
  });
  await page.waitForTimeout(200);
  await page.screenshot({ path: path.join(out, "21-decoded-replay.png") });
});
