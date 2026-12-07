import { describe, expect, it } from 'vitest';
import { enuToRender, renderToEnu } from './coordinates';
import { validateCompatibility, validateHealth } from './api';

describe('authoritative coordinate convention', () => {
  it('maps east, north and up with correct handedness', () => {
    expect(enuToRender([1, 0, 0])).toEqual([1, 0, -0]);
    expect(enuToRender([0, 1, 0])).toEqual([0, 0, -1]);
    expect(enuToRender([0, 0, 1])).toEqual([0, 1, -0]);
  });
  it('preserves distances and round trips', () => {
    const source = [25.123, -13.42, 7.8] as const;
    expect(renderToEnu(enuToRender(source))).toEqual(source);
    expect(Math.hypot(...enuToRender(source))).toBeCloseTo(Math.hypot(...source), 12);
  });
  it('rejects non-finite values', () => {
    expect(() => enuToRender([0, Infinity, 0])).toThrow();
    expect(() => renderToEnu([NaN, 0, 0])).toThrow();
  });
});

describe('generated wire contracts', () => {
  const health = {
    schema_version: '1.0', application: 'WAVE TWIN', version: '0.1.0',
    phase: 'initialization', gpu_initialized_in_api: false, packages: { numpy: '2.3.5' },
  };
  it('accepts a metadata-only health record', () => {
    expect(validateHealth(health)).toEqual(health);
  });
  it('rejects unsupported contract versions', () => {
    expect(() => validateHealth({ ...health, schema_version: '9.0' })).toThrow();
  });
  it('rejects API GPU initialization', () => {
    expect(() => validateHealth({ ...health, gpu_initialized_in_api: true })).toThrow();
  });
  it('rejects invented fields', () => {
    expect(() => validateHealth({ ...health, fake_fps: 60 })).toThrow();
  });
  it('accepts missing evidence without turning it into zero metrics', () => {
    const result = validateCompatibility({ report: null, unavailable_reason: 'Not run' });
    expect(result.report).toBeNull();
    expect(result.unavailable_reason).toBe('Not run');
  });
  it('rejects incomplete scientific evidence', () => {
    expect(() => validateCompatibility({ report: { status: 'passed' }, unavailable_reason: null })).toThrow();
  });
});

