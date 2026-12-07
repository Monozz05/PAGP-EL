/* eslint-disable react-hooks/immutability -- Texture buffers are owned imperative WebGL resources updated in effects. */
import { useEffect, useMemo } from "react";
import {
  DataTexture,
  RGBAFormat,
  UnsignedByteType,
  NearestFilter,
  DoubleSide,
} from "three";
import { useThree } from "@react-three/fiber";
import { palette, type Loaded } from "./coverage";
import { vehicleParts } from "./vehicle-geometry";
declare global {
  interface Window {
    waveTwinCoverage?: {
      texturePreparationMs: number;
      textureUploadCompletionMs: number;
      textureBytes: number;
    };
  }
}
export function CoverageVehicles({ map }: { map: Loaded }) {
  return (
    <>
      {map.result.source?.vehicles.map((v) => {
        const p = map.result.source?.poses.find((p) => p.id === v.id);
        return p ? (
          <Vehicle
            key={v.id}
            dimensions={v.dimensions_m}
            model={v.model}
            position={p.position_m}
            heading={p.orientation_rad[0]}
          />
        ) : null;
      })}
    </>
  );
}
function Vehicle({
  dimensions,
  model,
  position,
  heading,
}: {
  dimensions: [number, number, number];
  model: string;
  position: [number, number, number];
  heading: number;
}) {
  const parts = useMemo(
    () => vehicleParts(dimensions, model),
    [dimensions, model],
  );
  useEffect(
    () => () => {
      for (const p of parts) {
        p.geometry.dispose();
        p.material.dispose();
      }
    },
    [parts],
  );
  return (
    <group
      position={[position[0], position[2], -position[1]]}
      rotation={[0, heading, 0]}
    >
      {parts.map((p, i) => (
        <mesh key={i} geometry={p.geometry} material={p.material} />
      ))}
    </group>
  );
}
export default function CoverageLayer({
  map,
  values,
  min,
  max,
  opacity,
  outdoor,
  project,
  classic,
  selected,
  onSelect,
}: {
  map: Loaded;
  values: Float64Array;
  min: number;
  max: number;
  opacity: number;
  outdoor: boolean;
  project: boolean;
  classic: boolean;
  selected: number | null;
  onSelect: (id: number) => void;
}) {
  const invalidate = useThree((s) => s.invalidate);
  const gl = useThree((s) => s.gl);
  const c = map.result.config,
    rows = map.result.shape[1],
    cols = map.result.shape[2],
    d = c.cell_size_m;
  const texture = useMemo(() => {
    const t = new DataTexture(
      new Uint8Array(cols * rows * 4),
      cols,
      rows,
      RGBAFormat,
      UnsignedByteType,
    );
    t.minFilter = t.magFilter = NearestFilter;
    t.flipY = false;
    return t;
  }, [rows, cols]);
  useEffect(() => {
    const started = performance.now();
    const rgba = texture.image.data!;
    for (let i = 0; i < values.length; i++) {
      const allowed =
        (map.mask[i] & 2) !== 0 && (!outdoor || (map.mask[i] & 1) !== 0);
      const finite = Number.isFinite(values[i]);
      const color = finite
        ? palette((values[i] - min) / (max - min), classic)
        : [104, 112, 126];
      rgba.set([...color, allowed ? (finite ? 255 : 95) : 0], i * 4);
    }
    texture.needsUpdate = true;
    const prepared = performance.now();
    gl.initTexture(texture);
    gl.getContext().finish();
    window.waveTwinCoverage = {
      texturePreparationMs: prepared - started,
      textureUploadCompletionMs: performance.now() - prepared,
      textureBytes: values.length * 4,
    };
    invalidate();
  }, [texture, values, map, outdoor, min, max, classic, gl, invalidate]);
  useEffect(
    () => () => {
      texture.dispose();
      delete window.waveTwinCoverage;
    },
    [texture],
  );
  const height = project ? 0.08 : c.height_m;
  return (
    <group>
      <mesh
        position={[c.center_m[0], height, -c.center_m[1]]}
        rotation={[-Math.PI / 2, 0, 0]}
        onClick={(e) => {
          e.stopPropagation();
          const col = Math.floor((e.point.x - c.center_m[0]) / d + cols / 2),
            row = Math.floor((-e.point.z - c.center_m[1]) / d + rows / 2);
          if (row >= 0 && row < rows && col >= 0 && col < cols)
            onSelect(row * cols + col);
        }}
      >
        <planeGeometry args={[cols * d, rows * d]} />
        <meshBasicMaterial
          map={texture}
          transparent
          opacity={opacity}
          depthWrite={false}
          side={DoubleSide}
          polygonOffset
          polygonOffsetFactor={-1}
        />
      </mesh>
      {selected !== null && (
        <mesh
          position={[
            c.center_m[0] + ((selected % cols) + 0.5 - cols / 2) * d,
            height + 0.035,
            -c.center_m[1] - (Math.floor(selected / cols) + 0.5 - rows / 2) * d,
          ]}
          rotation={[-Math.PI / 2, 0, 0]}
        >
          <planeGeometry args={[d, d]} />
          <meshBasicMaterial color="white" wireframe depthTest={false} />
        </mesh>
      )}
    </group>
  );
}
