export type Vec3 = readonly [number, number, number];

export function enuToRender([east, north, up]: Vec3): [number, number, number] {
  if (![east, north, up].every(Number.isFinite)) throw new Error('Coordinates must be finite');
  return [east, up, -north];
}

export function renderToEnu([x, y, z]: Vec3): [number, number, number] {
  if (![x, y, z].every(Number.isFinite)) throw new Error('Coordinates must be finite');
  return [x, -z, y];
}

