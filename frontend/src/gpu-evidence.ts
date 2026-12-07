import { useEffect, useState } from "react";
import Ajv2020 from "ajv/dist/2020";
import type { DeviceTelemetry } from "./generated/DeviceTelemetry";
import type { BenchmarkLibrary } from "./generated/BenchmarkLibrary";
import telemetrySchema from "./generated/DeviceTelemetry.schema.json";
import librarySchema from "./generated/BenchmarkLibrary.schema.json";
import { request } from "./research-api";

const ajv = new Ajv2020({ strict: false });
const telemetryValid = ajv.compile<DeviceTelemetry>(telemetrySchema);
const libraryValid = ajv.compile<BenchmarkLibrary>(librarySchema);

/** Device-wide telemetry (5 s, only while mounted) plus the recorded Phase 6/8 benchmark library. */
export function useGpuEvidence() {
  const [telemetry, setTelemetry] = useState<DeviceTelemetry | null>(null);
  const [library, setLibrary] = useState<BenchmarkLibrary | null>(null);
  const [selected, setSelected] = useState("");
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout>;
    const poll = async () => {
      try {
        const d = await request("/gpu/telemetry", undefined, controller.signal);
        if (!telemetryValid(d)) throw Error("Invalid telemetry contract");
        setTelemetry(d);
      } catch (e) {
        if (!controller.signal.aborted) setError(String(e));
      } finally {
        if (!controller.signal.aborted) timer = setTimeout(poll, 5000);
      }
    };
    void poll();
    void request("/gpu/benchmarks", undefined, controller.signal)
      .then((d) => {
        if (!libraryValid(d)) throw Error("Invalid benchmark contract");
        setLibrary(d);
        setSelected(d.reports[0]?.id ?? "");
      })
      .catch((e) => {
        if (!controller.signal.aborted) setError(String(e));
      });
    return () => {
      controller.abort();
      clearTimeout(timer);
    };
  }, []);
  return { telemetry, library, selected, setSelected, error };
}

