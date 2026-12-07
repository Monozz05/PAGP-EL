import { describe, expect, it, vi, afterEach } from "vitest";
import { readFileSync, readdirSync } from "node:fs";
import type { DynamicRun } from "./generated/DynamicRun";
import type { DynamicFrame } from "./generated/DynamicFrame";
import { FrameCache, validateDynamicFrame } from "./dynamic-api";
import { interpolatedPose, nextFrame } from "./playback";
import { vehicleParts } from "./vehicle-geometry";
import { enuToRender } from "./coordinates";
import { Matrix4, Vector3 } from "three";

const root = "../data/dynamic-runs/";
const identity = readdirSync(root)
  .filter((n) => n.startsWith("phase2-urban-multiple-"))
  .sort()
  .at(-1)!;
const run = JSON.parse(
  readFileSync(root + identity + "/run.json", "utf8"),
) as DynamicRun;
const frame = (index: number) =>
  JSON.parse(
    readFileSync(
      root + identity + `/frames/${index.toString().padStart(5, "0")}.json`,
      "utf8",
    ),
  ) as DynamicFrame;
afterEach(() => vi.unstubAllGlobals());

describe("deterministic recorded playback", () => {
  it("advances, ends and loops only within available frames", () => {
    expect(nextFrame(0, 17, false)).toBe(1);
    expect(nextFrame(16, 17, false)).toBe(16);
    expect(nextFrame(16, 17, true)).toBe(0);
    expect(nextFrame(0, 0, true)).toBe(0);
  });
  it("presentation interpolation takes shortest yaw arc and leaves stored data unchanged", () => {
    const original = frame(0).vehicle_poses[0],
      next = structuredClone(original);
    original.orientation_rad[0] = Math.PI - 0.1;
    next.orientation_rad[0] = -Math.PI + 0.1;
    next.position_m[0] += 10;
    const result = interpolatedPose(original, next, 0.5);
    expect(result.position_m[0] - original.position_m[0]).toBeCloseTo(5);
    expect(result.orientation_rad[0]).toBeCloseTo(Math.PI);
    expect(original.orientation_rad[0]).toBeCloseTo(Math.PI - 0.1);
  });
  it("maps ENU heading to renderer heading without mirroring", () => {
    for (const yaw of [0, Math.PI / 2, -Math.PI / 2, Math.PI]) {
      const actual = new Vector3(1, 0, 0)
        .applyMatrix4(new Matrix4().makeRotationY(yaw))
        .toArray();
      const expected = enuToRender([Math.cos(yaw), Math.sin(yaw), 0]);
      actual.forEach((v, i) => expect(v).toBeCloseTo(expected[i], 12));
    }
  });
  it("rejects mismatched run, pose endpoints, clock, fixture purpose and nonfinite data", () => {
    expect(
      validateDynamicFrame(frame(0), run).frame.paths.length,
    ).toBeGreaterThan(0);
    for (const mutate of [
      (f: DynamicFrame) => {
        f.frame.run_id = "other";
      },
      (f: DynamicFrame) => {
        f.frame.paths[0].vertices_m[0][0] += 1;
      },
      (f: DynamicFrame) => {
        f.frame.simulation_time_s = 1;
      },
      (f: DynamicFrame) => {
        f.frame.purpose = "compatibility_fixture";
      },
      (f: DynamicFrame) => {
        f.frame.paths[0].coefficient_real = Infinity;
      },
    ]) {
      const bad = frame(0);
      mutate(bad);
      expect(() => validateDynamicFrame(bad, run)).toThrow();
    }
  });
  it("bounded cache serializes requests and never calls the solver during seeks", async () => {
    let active = 0,
      peak = 0;
    const urls: string[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string, options: RequestInit) => {
        active++;
        peak = Math.max(peak, active);
        urls.push(url);
        expect(options.method).toBeUndefined();
        await new Promise((r) => setTimeout(r, 3));
        active--;
        return {
          ok: true,
          json: async () => frame(Number(url.split("/").at(-1))),
        };
      }),
    );
    const cache = new FrameCache(run);
    await Promise.all([
      cache.get(0),
      cache.get(1),
      cache.get(2),
      cache.get(3),
      cache.get(4),
    ]);
    expect(peak).toBe(1);
    expect(cache.size).toBe(3);
    expect(cache.byteSize).toBeLessThanOrEqual(12 * 1024 * 1024);
    expect(urls.every((u) => u.includes("/frames/"))).toBe(true);
    cache.close();
    expect(cache.size).toBe(0);
    await expect(cache.get(0)).rejects.toThrow("closed");
  });
  it("procedural models have finite bounded geometry and explicit material groups", () => {
    for (const [model, dimensions] of [
      ["car", [4.4, 1.8, 1.5]],
      ["van", [4.8, 1.9, 2.4]],
      ["bus", [8, 2.2, 3.2]],
    ] as const) {
      const parts = vehicleParts(dimensions, model);
      expect(parts.length).toBe(6);
      let vertices = 0;
      for (const p of parts) {
        const values = p.geometry.getAttribute("position");
        vertices += values.count;
        expect([...values.array].every(Number.isFinite)).toBe(true);
        p.geometry.dispose();
        p.material.dispose();
      }
      expect(vertices).toBeLessThan(5000);
    }
  });
});
