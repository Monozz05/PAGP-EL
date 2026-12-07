import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { compile } from 'json-schema-to-typescript';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const output = path.join(root, 'frontend/src/generated');
await mkdir(output, { recursive: true });
for (const name of ['DeviceTelemetry', 'BenchmarkLibrary', 'RiskPolicy', 'SchedulerHistory', 'Health', 'SceneManifest', 'SimulationFrame', 'CompatibilityReport', 'CompatibilityResponse', 'UrbanScene', 'StaticConfig', 'StaticResult', 'JobStatus', 'SceneList', 'RunList', 'Scenario', 'ScenarioList', 'DynamicScene', 'DynamicRun', 'DynamicRunList', 'DynamicFrame', 'DynamicPreview', 'FrameBatch', 'ResearchBatch', 'ResearchFrame', 'ResearchRequest', 'ResearchRun', 'ResearchRunList', 'ComparisonRequest', 'FrameComparison', 'SurfaceCatalogueData']) {
  const text = await readFile(path.join(root, 'contracts', name + '.schema.json'), 'utf8');
  const schema = JSON.parse(text);
  // json-schema-to-typescript uses legacy tuple syntax; JSON Schema stays authoritative.
  function legacyTuples(value) {
    if (Array.isArray(value)) return value.map(legacyTuples);
    if (value && typeof value === 'object') {
      const result = Object.fromEntries(Object.entries(value).map(([key, v]) => [key, legacyTuples(v)]));
      if (result.prefixItems) { result.items = result.prefixItems; delete result.prefixItems; }
      return result;
    }
    return value;
  }
  await writeFile(path.join(output, name + '.ts'), await compile(legacyTuples(schema), name));
  await writeFile(path.join(output, name + '.schema.json'), text);
}
console.log('Generated TypeScript and runtime JSON schemas from Python contracts.');


