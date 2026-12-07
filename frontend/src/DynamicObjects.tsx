/* eslint-disable react-hooks/immutability -- Instance matrices and camera controls are imperative Three.js resources. */
import { useEffect, useMemo, useRef, type RefObject } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import { Html, Line } from "@react-three/drei";
import {
  Color,
  Group,
  InstancedMesh,
  Matrix4,
  Quaternion,
  Vector3,
} from "three";
import type { OrbitControls } from "three-stdlib";
import type { Scenario, Vehicle } from "./generated/Scenario";
import type { DynamicFrame, EntityState } from "./generated/DynamicFrame";
import { enuToRender } from "./coordinates";
import { framePoses, interpolatedPose, type DisplayClock } from "./playback";
import { vehicleParts } from "./vehicle-geometry";

type Props = {
  scenario: Scenario;
  preview: EntityState[];
  frame: Pick<DynamicFrame, "frame" | "vehicle_poses"> | null;
  next: Pick<DynamicFrame, "frame" | "vehicle_poses"> | null;
  clock: RefObject<DisplayClock>;
  selected: string | null;
  follow: string | null;
  scientific: boolean;
  routes: boolean;
  labels: boolean;
  radiosVisible: boolean;
  onSelect: (id: string | null) => void;
  adaptive: boolean;
  quality: string;
};

function VehicleGroup({
  vehicles,
  poses,
  nextPoses,
  clock,
  selected,
  onSelect,
  scientific,
  labels,
}: {
  vehicles: Vehicle[];
  poses: EntityState[];
  nextPoses: EntityState[];
  clock: Props["clock"];
  selected: Props["selected"];
  onSelect: Props["onSelect"];
  scientific: boolean;
  labels: boolean;
}) {
  const first = vehicles[0]!;
  const parts = useMemo(
    () => vehicleParts(first.dimensions_m, first.model),
    [first],
  );
  const instances = useRef<(InstancedMesh | null)[]>([]);
  const highlight = useRef<Group>(null);
  const matrix = useMemo(() => new Matrix4(), []),
    rotation = useMemo(() => new Quaternion(), []);
  useEffect(
    () => () =>
      parts.forEach((p) => {
        p.geometry.dispose();
        p.material.dispose();
      }),
    [parts],
  );
  const { invalidate } = useThree();
  useEffect(() => {
    invalidate();
  }, [poses, nextPoses, selected, scientific, invalidate]);
  useFrame(() => {
    vehicles.forEach((v, i) => {
      const original = poses.find((p) => p.id === v.id);
      if (!original) return;
      const pose = interpolatedPose(
        original,
        nextPoses.find((p) => p.id === v.id),
        clock.current.interpolate && clock.current.playing
          ? clock.current.alpha
          : 0,
      );
      const position = new Vector3(...enuToRender(pose.position_m));
      rotation.setFromAxisAngle(new Vector3(0, 1, 0), pose.orientation_rad[0]);
      matrix.compose(position, rotation, new Vector3(1, 1, 1));
      instances.current.forEach((mesh, j) => {
        if (!mesh) return;
        mesh.setMatrixAt(i, matrix);
        mesh.setColorAt(
          i,
          new Color(parts[j]?.kind === "body" ? v.color : "#ffffff"),
        );
        mesh.instanceMatrix.needsUpdate = true;
        if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      });
      if (selected === v.id && highlight.current) {
        highlight.current.position.copy(position);
        highlight.current.quaternion.copy(rotation);
      }
    });
  });
  return (
    <>
      {parts.map((part, j) => (
        <instancedMesh
          key={part.kind}
          ref={(m) => {
            instances.current[j] = m;
          }}
          args={[part.geometry, part.material, vehicles.length]}
          visible={!scientific}
          frustumCulled={false}
          castShadow
          onClick={(e) => {
            e.stopPropagation();
            onSelect(vehicles[e.instanceId ?? 0].id);
          }}
        />
      ))}
      {vehicles.map((v) => {
        const pose = poses.find((p) => p.id === v.id);
        return pose && scientific ? (
          <mesh
            key={v.id}
            position={enuToRender([
              pose.position_m[0],
              pose.position_m[1],
              pose.position_m[2] + v.dimensions_m[2] / 2,
            ])}
            rotation={[0, pose.orientation_rad[0], 0]}
            onClick={(e) => {
              e.stopPropagation();
              onSelect(v.id);
            }}
          >
            <boxGeometry
              args={[v.dimensions_m[0], v.dimensions_m[2], v.dimensions_m[1]]}
            />
            <meshStandardMaterial color={v.color} wireframe />
          </mesh>
        ) : null;
      })}
      {vehicles.some((v) => v.id === selected) && (
        <group ref={highlight}>
          <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.07, 0]}>
            <ringGeometry
              args={[
                first.dimensions_m[0] * 0.57,
                first.dimensions_m[0] * 0.6,
                40,
              ]}
            />
            <meshBasicMaterial color="#77f1df" side={2} />
          </mesh>
          {labels && (
            <Html position={[0, first.dimensions_m[2] + 0.7, 0]} center>
              <span className="entity-label">{selected}</span>
            </Html>
          )}
        </group>
      )}
    </>
  );
}

function Radios({
  poses,
  nextPoses,
  clock,
  selected,
  onSelect,
  labels,
}: {
  poses: EntityState[];
  nextPoses: EntityState[];
  clock: Props["clock"];
  selected: Props["selected"];
  onSelect: Props["onSelect"];
  labels: boolean;
}) {
  const groups = useRef(new Map<string, Group>());
  useFrame(() => {
    for (const p of poses) {
      const display = interpolatedPose(
        p,
        nextPoses.find((n) => n.id === p.id),
        clock.current.playing && clock.current.interpolate
          ? clock.current.alpha
          : 0,
      );
      groups.current
        .get(p.id)
        ?.position.set(...enuToRender(display.position_m));
    }
  });
  return (
    <>
      {poses
        .filter((p) => p.kind !== "vehicle")
        .map((p) => (
          <group
            key={p.id}
            ref={(g) => {
              if (g) groups.current.set(p.id, g);
              else groups.current.delete(p.id);
            }}
            position={enuToRender(p.position_m)}
            onClick={(e) => {
              e.stopPropagation();
              onSelect(p.id);
            }}
          >
            {p.kind === "transmitter" ? (
              <>
                <mesh position={[0, -p.position_m[2] / 2, 0]}>
                  <cylinderGeometry args={[0.08, 0.14, p.position_m[2], 8]} />
                  <meshStandardMaterial color="#a1b7c4" />
                </mesh>
                <mesh>
                  <boxGeometry args={[0.4, 1.3, 0.7]} />
                  <meshStandardMaterial color="#e9f4f5" />
                </mesh>
              </>
            ) : (
              <>
                <mesh>
                  <boxGeometry args={[0.35, 0.22, 0.28]} />
                  <meshStandardMaterial color="#ffd19c" />
                </mesh>
                <mesh position={[0.1, 0.25, 0]}>
                  <cylinderGeometry args={[0.018, 0.018, 0.4, 6]} />
                  <meshStandardMaterial color="#c1d9e4" />
                </mesh>
              </>
            )}
            {selected === p.id && (
              <mesh rotation={[-Math.PI / 2, 0, 0]}>
                <ringGeometry args={[0.6, 0.68, 24]} />
                <meshBasicMaterial color="#76ecdd" side={2} />
              </mesh>
            )}
            {selected === p.id && labels && (
              <Html position={[0, 1, 0]} center>
                <span className="entity-label">
                  {p.id} · {p.position_m[2].toFixed(1)} m
                </span>
              </Html>
            )}
          </group>
        ))}
    </>
  );
}

export default function DynamicObjects(props: Props) {
  const {
    scenario,
    frame,
    next,
    clock,
    selected,
    follow,
    scientific,
    routes,
    labels,
    onSelect,
    adaptive,
    quality,
  } = props;
  const poses = useMemo(
    () => (frame ? framePoses(frame) : props.preview),
    [frame, props.preview],
  );
  const nextPoses = useMemo(() => framePoses(next), [next]);
  const groups = useMemo(() => {
    const map = new Map<string, Vehicle[]>();
    scenario.vehicles.forEach((v) => {
      const key = v.model + v.dimensions_m.join();
      map.set(key, [...(map.get(key) ?? []), v]);
    });
    return [...map.values()];
  }, [scenario]);
  const { camera, controls, invalidate, setDpr, gl } = useThree();
  const smooth = useRef({ active: false, slow: 0 });
  useEffect(() => {
    smooth.current.active = false;
    invalidate();
  }, [follow, invalidate]);
  useFrame((_, delta) => {
    const c = clock.current;
    c.alpha = c.playing
      ? Math.min(1, (performance.now() - c.started) / Math.max(1, c.durationMs))
      : 0;
    if (c.playing) invalidate();
    if (adaptive && c.playing) {
      smooth.current.slow =
        delta > 1 / 30
          ? smooth.current.slow + 1
          : Math.max(0, smooth.current.slow - 1);
      if (smooth.current.slow > 45 && gl.getPixelRatio() > 0.75) {
        setDpr(Math.max(0.75, gl.getPixelRatio() - 0.25));
        smooth.current.slow = 0;
      }
    }
    const original = poses.find((p) => p.id === follow);
    const control = controls as OrbitControls | null;
    if (original && control) {
      const p = interpolatedPose(
        original,
        nextPoses.find((n) => n.id === original.id),
        c.playing && c.interpolate ? c.alpha : 0,
      );
      const target = new Vector3(...enuToRender(p.position_m));
      target.y += 1.2;
      const yaw =
        p.kind === "vehicle"
          ? p.orientation_rad[0]
          : (frame?.vehicle_poses.find(
              (v) =>
                scenario.receivers.find((r) => r.id === p.id)
                  ?.parent_vehicle_id === v.id,
            )?.orientation_rad[0] ?? 0);
      const desired = target
        .clone()
        .add(
          new Vector3(
            -10 * Math.cos(yaw) + 4 * Math.sin(yaw),
            4.5,
            10 * Math.sin(yaw) + 4 * Math.cos(yaw),
          ),
        );
      const rate = 1 - Math.exp(-Math.min(delta, 0.05) * 7);
      camera.position.lerp(desired, rate);
      control.target.lerp(target, rate);
      control.update();
      smooth.current.active = true;
      if (
        camera.position.distanceTo(desired) > 0.01 ||
        control.target.distanceTo(target) > 0.01
      )
        invalidate();
    }
  });
  useEffect(() => {
    setDpr(
      Math.min(
        window.devicePixelRatio,
        quality === "Performance" ? 1 : quality === "Balanced" ? 1.5 : 2,
      ),
    );
  }, [quality, adaptive, setDpr]);
  return (
    <>
      {groups.map((vehicles) => (
        <VehicleGroup
          key={vehicles[0]!.id}
          {...{
            vehicles,
            poses,
            nextPoses,
            clock,
            selected,
            onSelect,
            scientific,
            labels,
          }}
        />
      ))}
      {props.radiosVisible && (
        <Radios
          {...{
            poses: poses.length ? poses : scenario.solver.entities,
            nextPoses,
            clock,
            selected,
            onSelect,
            labels,
          }}
        />
      )}
      {routes &&
        [
          ...scenario.vehicles.map((v) => ({
            id: v.id,
            trajectory: v.trajectory,
          })),
          ...scenario.receivers
            .filter((r) => r.trajectory)
            .map((r) => ({ id: r.id, trajectory: r.trajectory! })),
        ]
          .filter((r) => r.trajectory.waypoints.length > 1)
          .map((r) => (
            <Line
              key={r.id}
              points={r.trajectory.waypoints.map((w) =>
                enuToRender([w.position_m[0], w.position_m[1], 0.12]),
              )}
              color="#bda2f4"
              transparent
              opacity={0.85}
              dashed
              dashSize={4}
              gapSize={2}
              lineWidth={2}
            />
          ))}
      {scenario.purpose === "compatibility_fixture" && (
        <gridHelper
          args={[160, 32, "#3c596b", "#2b404f"]}
          position={[0, -0.025, 0]}
        />
      )}
    </>
  );
}
