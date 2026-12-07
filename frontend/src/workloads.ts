export function workloadName(s: { id: string; name: string }) {
  const labels: Record<string, string> = {
    "p8-b1-r4-v2": "Quick / B1 / 4 receivers, 2 vehicles",
    "p8-b1-r8-v4": "Standard / B1 / 8 receivers, 4 vehicles",
    "p8-b2-r16-v8": "Large urban / B2 / 16 receivers, 8 vehicles",
    "p8-b2-r32-v8": "Large urban / B2 / 32 receivers, 8 vehicles",
    "p8-b2-r64-v8": "High workload / B2 / 64 receivers, 8 vehicles",
  };
  return labels[s.id] ?? s.name;
}
