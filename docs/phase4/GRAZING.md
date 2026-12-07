# Grazing investigation: guard unchanged

The original analytical suite was rerun under the GPU lease: [physics.json](physics-20261206T180334Z/physics.json), 160 strict and 40 grazing diagnostic cases, with 35 slab and 24 free-space checks. The accepted model/tolerances from Phase 3 were not relaxed. The new [132-case sweep](grazing-20261206T180310Z/grazing.json) is **characterization**, not 132 passing expanded-support validations.

The sweep varies 0, 20, 60, 70, 78, acos(0.2), 79, 85 and 89 degrees; scale 0.1/1/10; rotations 0/37/90 degrees; translation 0/2000 m; concrete/glass/metal. See each row for exact combinations (normal incidence omitted at rotation 90 degrees). It compares analytical float64 geometry, direct float32 image geometry, Sionna point/length/delay, carrier-free and baseband coefficients, finite-face membership, visibility and the production support decision.

The installed Sionna image-method backward trace offsets its target image using `offset_p(ray_target_offset,k,normal_image)`. Installed `EPSILON_FLOAT` is 5.9604644775390625e-6; the displacement includes `1+max(abs(p))` and the normal/direction sign. Calling that installed offset function in the diagnostic and analytically intersecting the displaced ray reproduces most of the point shift. Installed constants/ray-tracing/image-method source hashes are preserved in the sweep JSON. No installed package or production equation was modified.

| Concrete case | Sionna point error vs analytical | Residual after offset prediction |
|---|---:|---:|
| 85°, scale 1, rotation 0 | 2.29224 mm | 0.02688 mm |
| 85°, scale 1, rotation 37° | 2.29812 mm | 0.01031 mm |
| 85°, scale 0.1, rotation 0 | 0.26608 mm | See raw row |
| 85°, scale 10, rotation 0 | 22.88818 mm | See raw row |
| 85°, translation 2000 m, rotation 90° | 77.39258 mm | 0.05668 mm |

This supports coordinate-scaled ray-offset geometry as the dominant cause in these cases. Direct float32 analytical point error is negligible by comparison in the axis-aligned examples. Smaller float32 traversal/representation residuals remain; this is not an exhaustive attribution of every arithmetic operation. Rotation and multiple materials help distinguish geometry from slab/polarization effects. Analytical points lie inside the finite faces and have clear segments in the sweep, so primitive seams, boundary clipping and obstructions do not explain these particular shifts. Large translated cases can also fail the existing carrier-free coefficient gate. Neither solver disagreement nor analytical precision alone establishes physical truth.

Production remains **cos(theta)>=0.2**, approximately theta<=78.463°. The Phase 3 strict probe suite remains the validation domain; it is not a universal accuracy guarantee at every scale/translation. For example, scale-10 70° geometry already differs by about 1.892 mm despite satisfying the angle guard. The 10x rotated fixture was rejected by the existing GPU-coordinate gate (4.1421e-5 m >1e-5 m); its aborted run is retained. No precision threshold was loosened to include it.

No expanded grazing-angle support is claimed. Visible uncertain grazing candidates require FULL; known blocked candidates can be rejected without accepting their coefficients. The original actual urban reflection scenario still uses 17 FULL solves/17 frames and zero reuse. A different short urban link is explicitly a new development workload, not a replacement for this adverse case.

Failed preliminary evidence is preserved: `grazing-20261206T180215Z/failure.json` records a NumPy boolean JSON-serialization failure; `grazing-20261206T180229Z/grazing.json` records the coordinate-gate abort. These are not successful runs. The successful characterization file supersedes neither scientific gate nor those failure records.

Sionna's documented pipeline uses heuristic SBR path candidates followed by image-method refinement: [candidate generation](https://nvlabs.github.io/sionna/rt/tech-report/S2.html), [image refinement](https://nvlabs.github.io/sionna/rt/tech-report/S3.html). This motivates independent geometry checks and forbids treating a finite-budget FULL recording as proof of path completeness.
