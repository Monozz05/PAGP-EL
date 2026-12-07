# Existing implementation and changes

The existing importer used a fixed 300 m selection and a 220 m boundary-building guard. B2 now selects 1200 m and retains complete intersecting polygons, with a bounded 800 m coordinate envelope. A 1250 m acquisition provides a limited buffer; features absent from that download remain absent. This is not a proof of boundary convergence. Analysis stays within the central 1000 m square.

B1 and B2 use the same geodetic origin (12.9738 N, 77.6405 E, altitude reference 0). A general ECEF-mediated local-origin transform is independently tested. Buildings are not clipped into artificial walls. Holes, source IDs, floor/height estimation and materials use the existing mesher. Two explicit heights, 507 level-based estimates and 2,648 class defaults are retained. Heights are not field measurements.

The first generated B2 artifact is retained under import-first. The canonical asset initially inherited the B1 boundary-description sentence; its explicit boundary.json sidecar corrects metadata without rewriting raw scene.json or scientific geometry. load_scene applies this declaration. Canonical scene generation reproduces the physical hash.

Static Sionna loading maps each unmerged mesh and primitive to authoritative identities. Its original 30 micrometre absolute float32-loading check rejected correctly rounded coordinates beyond 512 m. Exact equality to the expected float32 cast now detects even one-ULP corruption, with an additional 1 mm ceiling. The established 1 mm path-matching and grazing gates remain unchanged. The initial failed load is recorded; later verified output is separate.

Dynamic loading previously allowed only B1. B2 now uses the same road and pose pipeline. Appended intersection routes join actual noded road arms, screen swept disks, and retain explicit instantaneous-heading assumptions. Workload generation checks every route and authoritative pose; supported contract limits are 64 receivers and 16 vehicles. Those bounds are not claims of validated maximum throughput. Point links remain one-transmitter; native coverage supports up to four independently powered transmitters. No cellular model is introduced.

The renderer previously merged entire categories, with fixed clipping/fog distances. B2 uses 160 m building chunks, frustum culling, stable per-face selection IDs, full building shells at every quality, and distance-limited facade details. Camera range and fog scale with scene extent. These are initial choices pending measurements. Scene summaries avoid loading full geometry for library listings. Existing instanced vehicles, batched paths and demand rendering remain.

Coverage retains native noncoherent cell semantics, immutable snapshots, worker lease and two-million transmitter-cell cap. Side lengths may reach 1300 m; one-million-cell maps are permitted but never automatic. Footprint masking uses bounded 16,384-cell GEOS batches with exact whole-grid equivalence tests. No independently solved tile stitching or new EM model is introduced.

Custom CUDA and candidate/scheduler semantics remain unchanged. Static buffer caching, two-million pair capacity and 256 MiB default private pool limits remain active. Benchmark the existing vectorized CPU fairly; CPU/GPU crossover is a measured outcome, not a required positive result.

Prior Phase 5 ADAPT B6 negative results and Phase 6 mixed end-to-end gains remain preserved. Numerical comparisons do not establish physical RF calibration or novelty.

The moving-vehicle snapshot probe exposed decimal midpoint rounding in ASCII PLY: nine significant digits of an arbitrary float64 value do not necessarily preserve its intended float32 cast. The writer now casts before formatting, preserving triangle order. A midpoint regression test and all three fresh native snapshots pass. This is a serialization fix, not an electromagnetic tolerance change; raw historical results remain untouched.

Large-scene coverage submission now displays a pending preparation state, prevents duplicate clicks and immediately inserts the returned run into the saved-map selector instead of waiting for polling. The earlier overlay is hidden during submission. Root npm dev/browser scripts now forward arguments explicitly; dry-run help/list checks verified forwarding.
