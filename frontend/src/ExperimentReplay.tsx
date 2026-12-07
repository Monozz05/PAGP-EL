import { useEffect, useRef, useState } from "react";
import Ajv2020 from "ajv/dist/2020";
import CityViewport, { type CameraCommand } from "./CityViewport";
import DynamicObjects from "./DynamicObjects";
import { defaultLayers } from "./city-geometry";
import { getScene } from "./dynamic-api";
import { validateResearchFrame } from "./research-api";
import type { ResearchRun } from "./generated/ResearchRun";
import type { ResearchFrame } from "./generated/ResearchFrame";
import type { DynamicScene } from "./generated/DynamicScene";
import type { DisplayClock } from "./playback";
import runSchema from "./generated/ResearchRun.schema.json";
import "./city.css";
const validRun = new Ajv2020({ strict: false }).compile<ResearchRun>(runSchema);

export default function ExperimentReplay({ identity, trial }: { identity: string; trial: string }) {
  const [record, setRecord] = useState<{run: ResearchRun; frame: ResearchFrame; scene: DynamicScene} | null>(null);
  const [index, setIndex] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<string | null>(null);
  const [camera, setCamera] = useState<CameraCommand>({ mode: "Perspective", revision: 0, target: null, focus: false });
  const clock = useRef<DisplayClock>({ alpha: 0, started: 0, durationMs: 0, playing: false, interpolate: false });
  const sceneCache = useRef<DynamicScene | null>(null);
  useEffect(() => {
    const controller = new AbortController();
    async function load() {
      try {
        const response = await fetch(`/api/experiments/${identity}/trials/${trial}/frame?index=${index}`, { signal: controller.signal });
        if (!response.ok) throw new Error(`Recording API returned HTTP ${response.status}`);
        const data = await response.json() as {run: unknown; frame: unknown};
        if (!validRun(data.run)) throw new Error("Invalid recorded run contract");
        const run = data.run;
        const frame = validateResearchFrame(data.frame, run);
        const scene = sceneCache.current?.scene_sha256 === run.scenario.scene_sha256
          ? sceneCache.current : await getScene(run.scenario.scene_id, controller.signal);
        if (scene.scene_sha256 !== run.scenario.scene_sha256) throw new Error("Recorded scene hash mismatch");
        if (controller.signal.aborted) return;
        sceneCache.current = scene;
        setRecord({ run, frame, scene }); setError(null);
      } catch (e) {
        if (!controller.signal.aborted) { setRecord(null); setError(e instanceof Error ? e.message : String(e)); }
      }
    }
    void load();
    return () => controller.abort();
  }, [identity, trial, index]);
  return <section className="experiment-replay"><h3>Recorded 3D state · {trial}</h3>
    {error && <p role="alert">{error}</p>}
    {record && <><p>Displayed frame {record.frame.frame.frame_index} · {record.frame.frame.simulation_time_s.toFixed(2)} s · {record.run.method.id}. Exact recorded poses and paths; no interpolation.</p>
      <div className="experiment-pagination"><button disabled={index === 0} onClick={() => setIndex(index - 1)}>Previous frame</button><button disabled={index + 1 >= record.run.frames.length} onClick={() => setIndex(index + 1)}>Next frame</button>{(["Perspective", "Top-down", "Street"] as const).map(mode => <button key={mode} onClick={() => setCamera({ ...camera, mode, revision: camera.revision + 1 })}>{mode}</button>)}</div>
      <div style={{height: 520, position: "relative"}}>
        <CityViewport scene={record.scene} entities={record.frame.frame.entities} result={record.frame} mode="Architectural" quality="Balanced" shadows={false} layers={defaultLayers} camera={camera} selected={selected} receiver="all" pathKind="All" pathColorMode="Kind" onSelect={setSelected} onReady={() => {}} hideRadioModels>
          <DynamicObjects scenario={record.run.scenario} frame={record.frame} next={null} preview={record.frame.frame.entities} clock={clock} selected={selected} follow={null} scientific={true} routes={true} labels={true} radiosVisible={true} onSelect={setSelected} adaptive={true} quality="Balanced" />
        </CityViewport>
      </div><p className="experiment-note">Selected object: {selected ?? "none"}. Rendering does not launch or change the simulation.</p></>}
  </section>;
}
