/* eslint-disable react-hooks/immutability -- Three.js camera objects are imperative renderer resources, not React state. */
import { Component, useEffect, useMemo, useRef, type ReactNode } from "react";
import {
  Canvas,
  useFrame,
  useThree,
  type ThreeEvent,
} from "@react-three/fiber";
import {
  Html,
  Line,
  OrbitControls,
  OrthographicCamera,
  PerspectiveCamera,
} from "@react-three/drei";
import {
  BufferGeometry,
  Color,
  WireframeGeometry,
  Float32BufferAttribute,
  Vector3,
  type Mesh,
  type WebGLRenderer,
} from "three";
import type { OrbitControls as Controls } from "three-stdlib";
import type { StaticConfig } from "./generated/StaticConfig";
import { pixelRatioFor, usePreferences } from "./preferences";
import { enuToRender, renderToEnu } from "./coordinates";
import {
  batches,
  meshGeometry,
  nearestRoad,
  pathColor,
  roadMarkings,
  visiblePaths,
  facadeChunks,
  type Layers,
  type Path,
  type PathColor,
  type PathKind,
  type VisualMode,
  type ViewScene,
  type PathFrame,
} from "./city-geometry";

export type CameraView = "Perspective" | "Top-down" | "Street";
export type Quality = "Performance" | "Balanced" | "Ultra";
export type Graphics = {
  renderer: string;
  webgl: string;
  maxTextureSize: number;
};
export type CameraCommand = {
  mode: CameraView;
  revision: number;
  target: [number, number, number] | null;
  focus: boolean;
  entityFocus?: boolean;
  heading?: number;
};
export type Metrics = {
  adapter: Graphics;
  frames: number;
  frameTimesMs: number[];
  drawCalls: number;
  triangles: number;
  geometries: number;
  textures: number;
  pixelRatio: number;
  canvas: [number, number];
  elapsedMs: number;
};
declare global {
  interface Window {
    waveTwinCity?: {
      snapshot: () => Metrics;
      resetMetrics: () => void;
      orbit: (durationMs: number) => Promise<void>;
      stopOrbit: () => void;
      project: (enu: [number, number, number]) => [number, number];
      camera: () => {
        position: number[];
        target: number[];
        orthographic: boolean;
      };
    };
  }
}

type Props = {
  scene: ViewScene;
  entities: StaticConfig["entities"][number][];
  result: PathFrame | null;
  children?: ReactNode;
  hideRadioModels?: boolean;
  measuring?: boolean;
  mode: VisualMode;
  quality: Quality;
  shadows: boolean;
  layers: Layers;
  camera: CameraCommand;
  selected: string | null;
  receiver: string;
  pathKind: PathKind;
  pathColorMode: PathColor;
  pathColors?: Record<string, string>;
  onSelect: (id: string | null) => void;
  onReady: (graphics: Graphics) => void;
};

function adapter(gl: WebGLRenderer): Graphics {
  const context = gl.getContext(),
    extension = context.getExtension("WEBGL_debug_renderer_info");
  return {
    renderer: extension
      ? String(context.getParameter(extension.UNMASKED_RENDERER_WEBGL))
      : "Browser withheld adapter identity",
    webgl: String(context.getParameter(context.VERSION)),
    maxTextureSize: gl.capabilities.maxTextureSize,
  };
}

function CameraRig({
  command,
  scene,
  entities,
  measuring = false,
}: {
  command: CameraCommand;
  scene: ViewScene;
  entities: Props["entities"];
  measuring?: boolean;
}) {
  const controls = useRef<Controls>(null);
  const { camera, invalidate, gl, size } = useThree();
  const telemetry = useRef({
    frames: 0,
    intervals: [] as number[],
    last: 0,
    started: 0,
  });
  const moving = useRef(false);
  useFrame(() => {
    const now = performance.now(),
      t = telemetry.current;
    if ((moving.current || measuring) && t.last > 0) {
      t.intervals.push(now - t.last);
      if (t.intervals.length > 3600) t.intervals.shift();
    }
    t.last = now;
    t.frames++;
  });
  useEffect(() => {
    const control = controls.current;
    if (!control) return;
    const target = command.target ? enuToRender(command.target) : [0, 0, 0];
    const extent = Math.max(...scene.statistics.dimensions_m.slice(0, 2));
    if (command.mode === "Street") {
      const tx = entities.find((e) => e.kind === "transmitter")!;
      const p = enuToRender(command.target ?? tx.position_m);
      if (command.target && command.heading !== undefined) {
        const yaw = command.heading;
        camera.position.set(
          p[0] - 7 * Math.cos(yaw) + 2 * Math.sin(yaw),
          1.75,
          p[2] + 7 * Math.sin(yaw) + 2 * Math.cos(yaw),
        );
        control.target.set(
          p[0] + 6 * Math.cos(yaw),
          1.2,
          p[2] - 6 * Math.sin(yaw),
        );
      } else {
        camera.position.set(p[0] - 3.3, 1.75, p[2] + 6);
        control.target.set(p[0] - 3, 2.8, p[2] - 55);
      }
      control.maxPolarAngle = Math.PI * 0.96;
      control.minDistance = 0.5;
    } else {
      const distance = command.focus
        ? command.entityFocus
          ? 14
          : 45
        : extent * (extent > 600 ? 1.22 : 0.95);
      camera.position.set(
        target[0] +
          (command.mode === "Top-down"
            ? 0
            : distance * (command.entityFocus ? 0.35 : 0.82)),
        target[1] +
          (command.mode === "Top-down"
            ? 500
            : distance * (command.entityFocus ? 1.3 : 0.72)),
        target[2] +
          (command.mode === "Top-down"
            ? 0.01
            : distance * (command.entityFocus ? 0.45 : 0.95)),
      );
      control.target.set(...(target as [number, number, number]));
      control.maxPolarAngle = Math.PI / 2 - 0.015;
      control.minDistance = 4;
      if ("isOrthographicCamera" in camera) {
        camera.zoom = command.focus
          ? 6
          : Math.min(size.width, size.height) / (extent * 1.14);
      }
    }
    camera.updateProjectionMatrix();
    control.update();
    invalidate();
  }, [command, scene, camera, invalidate, size.width, size.height, entities]);

  useEffect(() => {
    let active = true,
      raf = 0,
      finish: (() => void) | undefined;
    const control = controls.current!;
    const onStart = () => {
      moving.current = true;
      telemetry.current.last = 0;
    };
    const onEnd = () => {
      moving.current = false;
    };
    control.addEventListener("start", onStart);
    control.addEventListener("end", onEnd);
    const api = {
      snapshot: (): Metrics => ({
        adapter: adapter(gl),
        frames: telemetry.current.frames,
        frameTimesMs: [...telemetry.current.intervals],
        drawCalls: gl.info.render.calls,
        triangles: gl.info.render.triangles,
        geometries: gl.info.memory.geometries,
        textures: gl.info.memory.textures,
        pixelRatio: gl.getPixelRatio(),
        canvas: [gl.domElement.width, gl.domElement.height],
        elapsedMs: performance.now() - telemetry.current.started,
      }),
      resetMetrics: () => {
        telemetry.current = {
          frames: 0,
          intervals: [],
          last: 0,
          started: performance.now(),
        };
      },
      orbit: (durationMs: number) =>
        new Promise<void>((resolve) => {
          cancelAnimationFrame(raf);
          finish?.();
          finish = resolve;
          const start = performance.now(),
            center = control.target.clone(),
            offset = camera.position.clone().sub(center);
          const radius = Math.hypot(offset.x, offset.z),
            angle = Math.atan2(offset.z, offset.x);
          moving.current = true;
          telemetry.current.last = 0;
          const step = () => {
            if (!active) {
              resolve();
              return;
            }
            const elapsed = performance.now() - start,
              t = elapsed / 1000;
            camera.position.set(
              center.x + radius * Math.cos(angle + t * 0.18),
              center.y + offset.y,
              center.z + radius * Math.sin(angle + t * 0.18),
            );
            camera.lookAt(center);
            control.update();
            invalidate();
            if (elapsed < durationMs) raf = requestAnimationFrame(step);
            else {
              moving.current = false;
              finish = undefined;
              resolve();
            }
          };
          step();
        }),
      stopOrbit: () => {
        cancelAnimationFrame(raf);
        moving.current = false;
        finish?.();
        finish = undefined;
      },
      project: (enu: [number, number, number]): [number, number] => {
        const p = new Vector3(...enuToRender(enu)).project(camera),
          box = gl.domElement.getBoundingClientRect();
        return [
          box.left + ((p.x + 1) * box.width) / 2,
          box.top + ((1 - p.y) * box.height) / 2,
        ];
      },
      camera: () => ({
        position: camera.position.toArray(),
        target: control.target.toArray(),
        orthographic: "isOrthographicCamera" in camera,
      }),
    };
    window.waveTwinCity = api;
    return () => {
      active = false;
      cancelAnimationFrame(raf);
      finish?.();
      control.removeEventListener("start", onStart);
      control.removeEventListener("end", onEnd);
      if (window.waveTwinCity === api) delete window.waveTwinCity;
    };
  }, [camera, gl, invalidate]);
  return (
    <OrbitControls
      ref={controls}
      makeDefault
      enableDamping
      dampingFactor={0.12}
      maxDistance={Math.max(1100, scene.statistics.dimensions_m[0] * 3)}
      minZoom={0.5}
      maxZoom={35}
      screenSpacePanning
      rotateSpeed={0.65}
      zoomSpeed={0.85}
    />
  );
}

function Facades({ scene, quality }: { scene: ViewScene; quality: Quality }) {
  const chunks = useMemo(() => facadeChunks(scene), [scene]);
  const refs = useRef<(Mesh | null)[]>([]);
  useEffect(() => () => chunks.forEach((c) => c.geometry.dispose()), [chunks]);
  useFrame(({ camera }) => {
    chunks.forEach((c, i) => {
      const mesh = refs.current[i];
      if (mesh)
        mesh.visible =
          quality !== "Performance" &&
          Math.hypot(
            camera.position.x - c.center[0],
            camera.position.z - c.center[2],
          ) < (quality === "Ultra" ? 700 : 400);
    });
  });
  return (
    <>
      {chunks.map((c, i) => (
        <mesh
          key={c.id}
          geometry={c.geometry}
          ref={(mesh) => {
            refs.current[i] = mesh;
          }}
        >
          <meshStandardMaterial
            color="#294657"
            roughness={0.35}
            metalness={0.25}
            side={2}
          />
        </mesh>
      ))}
    </>
  );
}

function CityMeshes({
  scene,
  mode,
  layers,
  selected,
  onSelect,
  quality,
}: Props) {
  const geometry = useMemo(() => batches(scene, mode), [scene, mode]);
  const markings = useMemo(() => roadMarkings(scene), [scene]);
  const edges = useMemo(
    () =>
      geometry
        .filter((b) => b.category === "building")
        .map((b) => ({
          id: b.id,
          geometry: new WireframeGeometry(b.geometry),
        })),
    [geometry],
  );
  const selectedMesh = scene.scene.meshes.find((m) => m.id === selected);
  const highlight = useMemo(
    () => (selectedMesh ? meshGeometry(selectedMesh) : null),
    [selectedMesh],
  );
  useEffect(
    () => () => {
      geometry.forEach((b) => b.geometry.dispose());
      edges.forEach((b) => b.geometry.dispose());
    },
    [geometry, edges],
  );
  useEffect(
    () => () => {
      markings.dispose();
    },
    [markings],
  );
  useEffect(
    () => () => {
      highlight?.dispose();
    },
    [highlight],
  );
  return (
    <>
      {geometry.map((batch) => (
        <mesh
          key={batch.id}
          geometry={batch.geometry}
          castShadow={batch.category === "building"}
          receiveShadow
          visible={
            batch.category === "building"
              ? layers.buildings
              : batch.category === "pavement"
                ? layers.decoration && layers.roads && mode !== "Scientific"
                : layers.roads &&
                  (mode !== "Scientific" || batch.category === "ground")
          }
          onClick={(event) => {
            event.stopPropagation();
            onSelect(
              batch.category === "road"
                ? nearestRoad(scene, renderToEnu(event.point.toArray()))
                : batch.ids[event.faceIndex ?? 0],
            );
          }}
        >
          <meshStandardMaterial
            vertexColors
            roughness={0.88}
            metalness={0.02}
            flatShading
            polygonOffset={batch.category === "building"}
            polygonOffsetFactor={1}
            polygonOffsetUnits={1}
          />
        </mesh>
      ))}
      {layers.buildings &&
        (layers.solver || mode === "Scientific") &&
        edges.map((edge) => (
          <lineSegments key={edge.id} geometry={edge.geometry}>
            <lineBasicMaterial
              color={mode === "Scientific" ? "#172f42" : "#72e4f1"}
              transparent
              opacity={0.7}
            />
          </lineSegments>
        ))}
      {layers.buildings &&
        layers.decoration &&
        mode === "Architectural" &&
        quality !== "Performance" && (
          <Facades scene={scene} quality={quality} />
        )}
      {layers.roads && layers.decoration && mode === "Architectural" && (
        <lineSegments geometry={markings}>
          <lineBasicMaterial color="#dbd9b2" transparent opacity={0.7} />
        </lineSegments>
      )}
      {highlight && layers.buildings && (
        <mesh geometry={highlight}>
          <meshBasicMaterial
            color="#5ef0e5"
            transparent
            opacity={0.23}
            depthWrite={false}
            polygonOffset
            polygonOffsetFactor={-2}
          />
        </mesh>
      )}
    </>
  );
}

function Entities({ entities, selected, onSelect, layers }: Props) {
  if (!layers.entities) return null;
  return (
    <>
      {entities.map((entity) => {
        const tx = entity.kind === "transmitter",
          h = entity.position_m[2],
          active = selected === entity.id;
        const color = tx ? "#64eee0" : "#ffbf7c";
        return (
          <group
            key={entity.id}
            position={enuToRender(entity.position_m)}
            onClick={(event) => {
              event.stopPropagation();
              onSelect(entity.id);
            }}
          >
            <mesh position={[0, -h / 2, 0]} castShadow>
              <cylinderGeometry
                args={[tx ? 0.11 : 0.045, tx ? 0.18 : 0.06, h, 8]}
              />
              <meshStandardMaterial
                color="#a7babf"
                metalness={0.7}
                roughness={0.4}
              />
            </mesh>
            {tx ? (
              <>
                {[0, 2.094, 4.188].map((angle) => (
                  <group key={angle} rotation={[0, angle, 0]}>
                    <mesh position={[0.35, -0.4, 0]} castShadow>
                      <boxGeometry args={[0.22, 1.5, 0.5]} />
                      <meshStandardMaterial color="#e4eff0" roughness={0.6} />
                    </mesh>
                  </group>
                ))}
                <mesh position={[0, -h + 0.1, 0]}>
                  <boxGeometry args={[1, 0.2, 1]} />
                  <meshStandardMaterial color="#65747e" />
                </mesh>
              </>
            ) : (
              <>
                <mesh castShadow>
                  <boxGeometry args={[0.6, 0.38, 0.42]} />
                  <meshStandardMaterial color="#e7ddd0" />
                </mesh>
                <mesh position={[0, 0.03, 0.215]}>
                  <planeGeometry args={[0.4, 0.2]} />
                  <meshBasicMaterial color="#19465b" />
                </mesh>
                {[0, 2.094, 4.188].map((angle) => (
                  <group key={angle} rotation={[0, angle, 0.25]}>
                    <mesh position={[0, -h / 2, 0]}>
                      <cylinderGeometry args={[0.025, 0.025, h, 6]} />
                      <meshStandardMaterial color="#536873" />
                    </mesh>
                  </group>
                ))}
              </>
            )}
            <mesh position={tx ? [0, 0.45, 0] : [0.23, 0.32, 0]}>
              {tx ? (
                <sphereGeometry args={[0.08, 12, 8]} />
              ) : (
                <cylinderGeometry args={[0.02, 0.025, 0.5, 8]} />
              )}
              <meshBasicMaterial color={color} />
            </mesh>
            <mesh position={[0, -h + 0.1, 0]} rotation={[-Math.PI / 2, 0, 0]}>
              <ringGeometry
                args={[active ? 1.9 : 1.1, active ? 2.15 : 1.3, 32]}
              />
              <meshBasicMaterial color={color} side={2} />
            </mesh>
            {active && layers.labels && (
              <Html position={[0, 1.6, 0]} center zIndexRange={[5, 0]}>
                <span className="entity-label">
                  {entity.id.toUpperCase()} · {h.toFixed(1)} m
                </span>
              </Html>
            )}
          </group>
        );
      })}
    </>
  );
}

function PathBatch({
  paths,
  kind,
  colorMode,
  pathColors,
  selected,
  onSelect,
}: {
  paths: Path[];
  kind: Path["kind"];
  colorMode: PathColor;
  pathColors?: Record<string, string>;
  selected: string | null;
  onSelect: Props["onSelect"];
}) {
  const data = useMemo(() => {
    const points: [number, number, number][] = [],
      colors: Color[] = [],
      ids: string[] = [];
    paths
      .filter((p) => p.kind === kind && p.id !== selected)
      .forEach((path) => {
        const color = new Color(
          pathColors?.[path.id] ?? pathColor(path, colorMode, paths),
        );
        for (let i = 1; i < path.vertices_m.length; i++) {
          points.push(
            enuToRender(path.vertices_m[i - 1]),
            enuToRender(path.vertices_m[i]),
          );
          colors.push(color, color);
          ids.push(path.id);
        }
      });
    return { points, colors, ids };
  }, [paths, kind, colorMode, selected, pathColors]);
  if (!data.points.length) return null;
  return (
    <Line
      points={data.points}
      vertexColors={data.colors}
      segments
      lineWidth={kind === "los" ? 2.4 : 1.8}
      dashed={kind === "specular"}
      dashSize={2}
      gapSize={0.8}
      onClick={(event: ThreeEvent<MouseEvent>) => {
        event.stopPropagation();
        onSelect(data.ids[event.faceIndex ?? 0]);
      }}
    />
  );
}

function Propagation({
  result,
  receiver,
  pathKind,
  pathColorMode,
  pathColors,
  selected,
  layers,
  onSelect,
}: Props) {
  const paths = useMemo(
    () => visiblePaths(result, receiver, pathKind),
    [result, receiver, pathKind],
  );
  const path = paths.find((p) => p.id === selected);
  const points = useMemo(() => {
    const geometry = new BufferGeometry();
    geometry.setAttribute(
      "position",
      new Float32BufferAttribute(
        paths.flatMap((p) => p.vertices_m.slice(1, -1).flatMap(enuToRender)),
        3,
      ),
    );
    return geometry;
  }, [paths]);
  useEffect(() => () => points.dispose(), [points]);
  if (!layers.paths) return null;
  return (
    <>
      <PathBatch
        paths={paths}
        kind="los"
        colorMode={pathColorMode}
        pathColors={pathColors}
        selected={selected}
        onSelect={onSelect}
      />
      <PathBatch
        paths={paths}
        kind="specular"
        colorMode={pathColorMode}
        pathColors={pathColors}
        selected={selected}
        onSelect={onSelect}
      />
      {path && (
        <Line
          points={path.vertices_m.map(enuToRender)}
          color="#ffffff"
          lineWidth={3.5}
        />
      )}
      {layers.reflections && (
        <points geometry={points}>
          <pointsMaterial
            color="#ffd9a3"
            size={6}
            sizeAttenuation={false}
            depthTest
          />
        </points>
      )}
      {path && layers.labels && (
        <Html
          position={enuToRender(
            path.vertices_m[Math.floor(path.vertices_m.length / 2)],
          )}
          center
          zIndexRange={[4, 0]}
        >
          <span className="entity-label path-label">
            {path.kind === "los"
              ? "LOS"
              : `${path.interaction_object_ids.length} reflection${path.interaction_object_ids.length > 1 ? "s" : ""}`}{" "}
            · {(path.delay_s * 1e9).toFixed(1)} ns
          </span>
        </Html>
      )}
    </>
  );
}

class GraphicsBoundary extends Component<
  { children: ReactNode },
  { error: string | null }
> {
  state = { error: null as string | null };
  static getDerivedStateFromError(error: Error) {
    return { error: error.message };
  }
  render() {
    return this.state.error ? (
      <div role="alert" className="city-error">
        3D renderer unavailable: {this.state.error}
      </div>
    ) : (
      this.props.children
    );
  }
}

export default function CityViewport(props: Props) {
  const { quality, camera, shadows, onReady, mode } = props;
  const preferences = usePreferences();
  // Rendering only: the user cap never alters solver settings or RF geometry.
  const dpr = pixelRatioFor(quality, preferences);
  const shadowSize = quality === "Ultra" ? 4096 : 2048;
  // Shadow frustum covers the whole scene (B1 ~0.33 km, B2 ~1.28 km) instead of a fixed ±235 m.
  const half = Math.max(235, Math.max(...props.scene.statistics.dimensions_m.slice(0, 2)) * 0.56);
  // Keep the light outside the scene so the whole shadow frustum lies in front of it.
  const lightScale = half > 235 ? (half / 235) * 1.4 : 1;
  return (
    <GraphicsBoundary>
      <Canvas
        frameloop="demand"
        dpr={[1, dpr]}
        shadows={shadows && quality !== "Performance"}
        gl={{ antialias: true, powerPreference: "high-performance" }}
        onPointerMissed={() => props.onSelect(null)}
        onCreated={({ gl }) => onReady(adapter(gl))}
      >
        <color
          attach="background"
          args={[mode === "Scientific" ? "#14232f" : "#22323b"]}
        />
        <fog
          attach="fog"
          args={[
            "#22323b",
            Math.max(700, props.scene.statistics.dimensions_m[0] * 2),
            Math.max(1500, props.scene.statistics.dimensions_m[0] * 4),
          ]}
        />
        {camera.mode === "Top-down" ? (
          <OrthographicCamera
            makeDefault
            near={0.1}
            far={Math.max(2000, props.scene.statistics.dimensions_m[0] * 5)}
            position={[0, 500, 0]}
          />
        ) : (
          <PerspectiveCamera
            makeDefault
            fov={44}
            near={0.1}
            far={Math.max(2000, props.scene.statistics.dimensions_m[0] * 5)}
            position={[260, 230, 300]}
          />
        )}
        <hemisphereLight args={["#c9e5f3", "#566057", 2.1]} />
        <directionalLight
          position={[-160 * lightScale, 240 * lightScale, 100 * lightScale]}
          intensity={3}
          color="#fff0d7"
          castShadow={shadows && quality !== "Performance"}
          shadow-mapSize={[shadowSize, shadowSize]}
          shadow-camera-left={-half}
          shadow-camera-right={half}
          shadow-camera-top={half}
          shadow-camera-bottom={-half}
          shadow-camera-near={1}
          shadow-camera-far={Math.max(650, 305 * lightScale + half * 2)}
          shadow-bias={-0.00015}
          shadow-normalBias={0.08}
        />
        <CityMeshes {...props} />
        {!props.hideRadioModels && <Entities {...props} />}
        <Propagation {...props} />
        {props.children}
        <CameraRig
          command={camera}
          scene={props.scene}
          entities={props.entities}
          measuring={props.measuring}
        />
      </Canvas>
    </GraphicsBoundary>
  );
}
