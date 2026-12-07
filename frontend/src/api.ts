import Ajv2020 from 'ajv/dist/2020';
import type { Health } from './generated/Health';
import type { CompatibilityResponse } from './generated/CompatibilityResponse';
import healthSchema from './generated/Health.schema.json';
import compatibilitySchema from './generated/CompatibilityResponse.schema.json';

const ajv = new Ajv2020({ strict: false, strictNumbers: true, allErrors: true });
const healthValidator = ajv.compile<Health>(healthSchema);
const reportValidator = ajv.compile<CompatibilityResponse>(compatibilitySchema);

export function validateHealth(data: unknown): Health {
  if (!healthValidator(data)) throw new Error('Backend health response violates contract v1.0');
  return data;
}

export function validateCompatibility(data: unknown): CompatibilityResponse {
  if (!reportValidator(data)) throw new Error('Compatibility evidence violates contract v1.0');
  return data;
}

async function read(path: string, signal: AbortSignal): Promise<unknown> {
  const response = await fetch(path, { signal });
  if (!response.ok) throw new Error('Local API returned HTTP ' + response.status);
  return response.json();
}

export async function loadWorkspace(signal: AbortSignal) {
  const [health, compatibility] = await Promise.all([
    read('/api/health', signal), read('/api/compatibility', signal),
  ]);
  return { health: validateHealth(health), compatibility: validateCompatibility(compatibility) };
}

