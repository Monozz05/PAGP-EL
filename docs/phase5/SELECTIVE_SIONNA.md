# Selective Sionna feasibility and HOLD-K

Installed Sionna RT 2.2.1 supports receiver removal/addition through [Scene API](https://nvlabs.github.io/sionna/rt/api/scene.html). The actual installed implementation was tested in isolated leased workers, without upgrading dependencies. Global FULL remains the production fallback.

The probe removes all receivers, inserts selected identities in explicit order, synchronizes, traces with identical source samples/path limit/physics, synchronizes, and extracts using the matching receiver order. Controlled and real urban workloads each test seven batches (three singletons, two pairs, normal/reversed triples), two seeds (91,37), and two repetitions: **56 measured solves**, plus two separately timed warm-ups. Geometry and coefficients are compared by canonical topology and receiver identity, not positional array assumptions.

| Workload | RX batch size | Median total ms | p95 total ms | Median trace ms |
|---|---:|---:|---:|---:|
| p5-controlled-multi | 1 | 14.004 | 78.407 | 13.004 |
| p5-controlled-multi | 2 | 14.778 | 255.097 | 13.445 |
| p5-controlled-multi | 3 | 16.420 | 43.581 | 14.726 |
| p5-urban-multi | 1 | 111.620 | 211.965 | 100.823 |
| p5-urban-multi | 2 | 109.163 | 369.977 | 101.163 |
| p5-urban-multi | 3 | 112.664 | 155.372 | 103.959 |

All 56 tested batch comparisons have zero missing/additional topologies and exact matched coefficients/vertices relative to the same-seed all-receiver solve. The two tested seeds have equal topology sets for these static probe states. This is finite sampling evidence, not a guarantee across dynamic obstructions, larger batches, seeds or arbitrary scene geometries. Urban one/two/three receiver total medians are similar; halving the receiver count does not halve this source-driven solver cost. Dynamic per-receiver cache replacement, mixed freshness and safeguards were not independently established, so production integration is intentionally deferred. Candidate scheduling remains functional with global FULL.

Receiver management, synchronized trace, extraction, batch total, initialization/warm-up and raw outputs are in auxiliary-20261206T191626Z. nvidia-smi samples are device-wide instantaneous memory, not worker allocation or peak memory; no batch-proportional memory claim is supported. Their subprocess overhead is outside batch_total and included in worker total.

## HOLD-K

The existing methodology defines holding the previous channel, not refitting geometry. Each controlled/urban HOLD-4 worker uses its own session and five actual solves. It exports no active geometry at held timestamps. Offline comparison happens only after both workers finish.

| Workload | FULL calls | Held channel aggregate NMSE | Mean steady channel-only compute/write ms |
|---|---:|---:|---:|
| p5-controlled-multi | 5 | 0.457723 | 9.948 |
| p5-urban-multi | 5 | 0.582697 | 47.662 |

Holding the complex channel is inaccurate under these movements even where geometry changes modestly. Carrier phase is already included in b; both outputs evaluate H(delta-f)=sum b exp(-j2pi delta-f tau) at offsets -5,0,+5 MHz, without adding carrier phase twice. Path recall/current path validity are undefined for this channel-only output; latency is not a like-for-like path-export comparison. The browser therefore does not render HOLD paths. See raw hold-*.json, results.json and analysis.json.
