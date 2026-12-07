import { Component, useEffect, useMemo, type ReactNode } from 'react';
import { Canvas, useThree } from '@react-three/fiber';
import { OrbitControls } from '@react-three/drei';
import { BufferGeometry, Float32BufferAttribute } from 'three';
import type { SimulationFrame } from './generated/SimulationFrame';
import { enuToRender } from './coordinates';

export type CameraMode = 'Perspective' | 'Top';
export type Preset = 'Performance' | 'Balanced' | 'Ultra';
export type GraphicsInfo = { renderer: string; webgl: string; maxTextureSize: number };
declare global {
  interface Window {
    waveTwinGraphics?: { info: GraphicsInfo; renderedFrames: () => number };
  }
}

const settings = {
  Performance: { dpr: 1, shadows: false },
  Balanced: { dpr: 1.5, shadows: false },
  Ultra: { dpr: 2, shadows: true },
};

function Camera({ mode, reset }: { mode: CameraMode; reset: number }) {
  const { camera, invalidate } = useThree();
  useEffect(() => {
    camera.position.set(...(mode === 'Top' ? [10, 55, 0.01] : [36, 27, 36]) as [number, number, number]);
    camera.lookAt(10, 0, 0);
    camera.updateProjectionMatrix();
    invalidate();
  }, [mode, reset, camera, invalidate]);
  return <OrbitControls makeDefault target={[10, 0, 0]} minDistance={3} maxDistance={150}
    maxPolarAngle={Math.PI / 2 - 0.01} enableDamping={false} />;
}

function ComputedPaths({ frame, onSelect }: { frame: SimulationFrame; onSelect: (id: string) => void }) {
  const geometry = useMemo(() => {
    const positions: number[] = [];
    for (const path of frame.paths) {
      for (let i = 1; i < path.vertices_m.length; i++) {
        positions.push(...enuToRender(path.vertices_m[i - 1]), ...enuToRender(path.vertices_m[i]));
      }
    }
    const buffer = new BufferGeometry();
    buffer.setAttribute('position', new Float32BufferAttribute(positions, 3));
    return buffer;
  }, [frame]);
  useEffect(() => () => geometry.dispose(), [geometry]);
  return <lineSegments geometry={geometry} onClick={(event) => {
    event.stopPropagation();
    // Segment indices map back to the authoritative path, including multisegment paths.
    let segment = Math.floor((event.index ?? 0) / 2);
    for (const path of frame.paths) {
      if (segment < path.vertices_m.length - 1) { onSelect(path.id); return; }
      segment -= path.vertices_m.length - 1;
    }
  }}><lineBasicMaterial color="#86efac" /></lineSegments>;
}

function Content({ frame, selected, onSelect }: {
  frame: SimulationFrame | null; selected: string | null; onSelect: (id: string) => void;
}) {
  return <>
    <color attach="background" args={['#111b20']} />
    <ambientLight intensity={1.1} />
    <directionalLight position={[10, 30, 20]} intensity={2} />
    <gridHelper args={[120, 24, '#3e5a60', '#26383e']} position={[10, 0, 0]} />
    <axesHelper args={[6]} />
    {frame && <>
      {frame.entities.map(entity => <mesh key={entity.id} position={enuToRender(entity.position_m)}
        onClick={event => { event.stopPropagation(); onSelect(entity.id); }}>
        <sphereGeometry args={[selected === entity.id ? 0.6 : 0.4, 20, 12]} />
        <meshStandardMaterial color={entity.kind === 'transmitter' ? '#ffbc70' : '#70c9ff'} />
      </mesh>)}
      <ComputedPaths frame={frame} onSelect={onSelect} />
    </>}
  </>;
}

class GraphicsBoundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  render() {
    if (this.state.failed) return <div className="graphics-failure" role="alert">
      <h2>3D rendering is unavailable</h2>
      <p>Enable hardware acceleration and WebGL2 in your browser, then reload.</p>
    </div>;
    return this.props.children;
  }
}

export default function Viewport({ frame, mode, reset, preset, selected, onSelect, onReady }: {
  frame: SimulationFrame | null; mode: CameraMode; reset: number; preset: Preset;
  selected: string | null; onSelect: (id: string) => void; onReady: (info: GraphicsInfo) => void;
}) {
  return <GraphicsBoundary><Canvas frameloop="demand" dpr={[0.8, settings[preset].dpr]}
    shadows={settings[preset].shadows} camera={{ fov: 45, near: 0.1, far: 1000 }}
    gl={{ antialias: true, powerPreference: 'high-performance' }}
    fallback={<div role="alert">WebGL2 is required for the local 3D workspace.</div>}
    onCreated={({ gl }) => {
      const context = gl.getContext();
      const extension = context.getExtension('WEBGL_debug_renderer_info');
      const info = {
        renderer: extension ? String(context.getParameter(extension.UNMASKED_RENDERER_WEBGL)) : 'Unavailable',
        webgl: String(context.getParameter(context.VERSION)),
        maxTextureSize: Number(context.getParameter(context.MAX_TEXTURE_SIZE)),
      };
      window.waveTwinGraphics = { info, renderedFrames: () => gl.info.render.frame };
      onReady(info);
    }}>
    <Camera mode={mode} reset={reset} />
    <Content frame={frame} selected={selected} onSelect={onSelect} />
  </Canvas></GraphicsBoundary>;
}

