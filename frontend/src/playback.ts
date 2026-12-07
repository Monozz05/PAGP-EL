import type { DynamicFrame, EntityState } from "./generated/DynamicFrame";

export type DisplayClock = {
  alpha: number;
  started: number;
  durationMs: number;
  playing: boolean;
  interpolate: boolean;
};
export function nextFrame(index: number, count: number, loop: boolean) {
  return index + 1 < count ? index + 1 : loop && count > 0 ? 0 : index;
}
export function interpolatedPose(
  pose: EntityState,
  next: EntityState | undefined,
  alpha: number,
): EntityState {
  if (!next) return pose;
  const t = Math.max(0, Math.min(1, alpha));
  const yawDifference = Math.atan2(
    Math.sin(next.orientation_rad[0] - pose.orientation_rad[0]),
    Math.cos(next.orientation_rad[0] - pose.orientation_rad[0]),
  );
  return {
    ...pose,
    position_m: pose.position_m.map(
      (p, i) => p + (next.position_m[i] - p) * t,
    ) as [number, number, number],
    orientation_rad: [pose.orientation_rad[0] + yawDifference * t, 0, 0],
  };
}
export function framePoses(frame: Pick<DynamicFrame, "frame" | "vehicle_poses"> | null) {
  return frame ? [...frame.vehicle_poses, ...frame.frame.entities] : [];
}
