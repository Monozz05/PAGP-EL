# Independent electromagnetic reference

This is agreement with a declared geometrical-optics model, not physical-world validation or material calibration. Implementation: `src/wave_twin/electromagnetics.py`; no Sionna/GPU imports. Production reuse supports SISO isotropic global vertical polarization, LOS and one static planar specular reflection at the existing 3.5 GHz setting. Horizontal/cross-polarized configurations are isolated validation probes, not exposed production capabilities.

## Target conventions and sources

The installed target is Sionna RT 2.2.1 / Mitsuba 3.9.1 / Dr.Jit 1.5.0. Source hashes and package versions are recorded in `physics-20261206T162545Z/physics.json`. Inspected installed files include `path_solvers/paths.py`, `field_calculator.py`, `radio_materials/radio_material.py`, `itu.py`, `utils/electromagnetics.py`, `utils/jones.py` and `antenna_pattern.py`. The installation was not modified.

- [Sionna technical report](https://nvlabs.github.io/sionna/rt/tech-report/), [electromagnetic model](https://nvlabs.github.io/sionna/rt/tech-report/S3.html), [appendix](https://nvlabs.github.io/sionna/rt/tech-report/A1.html).
- [Radio material API](https://nvlabs.github.io/sionna/rt/api/radio_materials.html), [path API](https://nvlabs.github.io/sionna/rt/api/paths.html).
- [ITU-R P.2040-4](https://www.itu.int/rec/R-REC-P.2040-4-202509-I/en): nominal frequency-dependent material models, not measured properties of these buildings.

`Paths.a` is carrier-free. Our existing adapter exports `paths.cir(normalize_delays=False)`, which multiplies by the carrier propagation phase. Its serialized complex coefficient is denoted **b** here. Absolute delay is retained. Neither a nor b includes transmit power. Path gain is |b|²; per-path received power is transmit watts times |b|². Probe transmit powers -10 and +30 dBm gave identical coefficients.

Coordinates are right-handed ENU meters. Render conversion is (E,U,-N). Incidence angle is measured from the surface normal; incoming/outgoing vectors point in the direction of propagation. The receiver pattern direction points back toward the arriving source. Complex propagation phase uses the negative sign.

## Equations

For total path length L, c=299792458 m/s, wavelength λ=c/f and delay τ=L/c:

`a = λ/(4πL) * e_rx(-k_out)^T J e_tx(k_in)`

`b = a exp(-j 2π f τ)`

For LOS, J is the identity on the transverse field. The isotropic V field is the unit spherical theta vector and H is the unit phi vector in global axes. The implementation explicitly rejects antenna pole singularities; it does not invent a sign there.

For a passive nonmagnetic slab, relative complex permittivity is
`η = ε_r - j σ/(2π f ε_0)`, with ε_0=8.8541878188e-12 F/m.
Let u=cos θ and g=sqrt(η-sin²θ), choosing the passive principal root:

`r_TE=(u-g)/(u+g)`; `r_TM=(ηu-g)/(ηu+g)`.

The configured Sionna materials are **air/slab/air layers of thickness d=0.1 m**. They are not half spaces. Define q=(2πfd/c)g and apply, independently for TE/TM,

`R = r [1-exp(-2jq)]/[1-r² exp(-2jq)]`.

The code uses `expm1` for thin-layer cancellation. At zero thickness or η=1 the reflection is zero. Singular resonances/grazing limits are unsupported, not silently replaced by zero. ITU nominal parameters use ε_r=a f_GHz^b, σ=c f_GHz^d in the declared 1–10 GHz implementation band. The table subset includes concrete, glass, metal, brick, wood, three ground types and asphalt concrete. Primary validation concentrates on the actual scene materials and controlled lossless/lossy dielectrics.

Let s=normalize(k_in × n), p_in=k_in × s, p_out=k_out × s. The Cartesian reflection operator is

`J = R_TE s s^T + R_TM p_out p_in^T`.

At exact normal incidence it is the basis-independent operator `R_TE(I-k_in k_in^T)`. No arbitrary polarization sign or empirical fit is introduced. The supported-domain probes include vertical, tilted and horizontal planes and VV/HH/VH/HV configurations where the antenna basis is defined.

DISTANCE uses the same reconstructed and validated geometry but approximates
`b_new=b_refresh (L_refresh/L_new) exp[-j2πf(L_new-L_refresh)/c]`.
It freezes angle/material/polarization response at the last full solve and is explicitly approximate. REFIT recalculates that response from current geometry.

For channel evaluation at frequency offset Δf, use `H(Δf)=Σ b_p exp(-j2πΔf τ_p)`. Do not multiply by the carrier phase again. Coherent center-frequency power is Pt|Σb|²; incoherent power is PtΣ|b|². These are different observables.

## Evidence and numerical gates

`physics-20261206T162545Z/physics.json` passes the supported-domain gate: 160 strict single-reflection probes, 35 slab checks and 24 free-space frequency/distance/power checks. Another 40 grazing-angle probes are diagnostics and are **not passing supported cases**.

- Strict reflection point tolerance: 1 mm. Observed strict maximum: 0.238568 mm.
- Carrier-free complex error divided by free-space amplitude tolerance: 2e-5. Strict maximum: 1.417033e-5.
- Slab complex absolute error tolerance: 2e-5. Observed maximum: 1.262424e-5.
- Carrier-baseband differences also reflect float32 absolute delay and angle reduction in Sionna. Compare its carrier factor at its actual exported delay with budget `2e-5 + 4 eps_float32 2π f τ_S`. Comparing canonical b additionally budgets the independently measured `2π f |τ_S-τ_CPU|`. Delay still passes its own 1 mm geometry gate. Strict maximum canonical b error divided by free-space amplitude: 4.981736e-4.
- No phase compensation is applied to production REFIT coefficients. Their float64 canonical phase is compared directly in recorded-run metrics.

Earlier probes are preserved. `physics-20261206T162157Z` failed at 85 degrees with a 2.292 mm reflection-point discrepancy. `physics-20261206T162301Z` exposed an initially incomplete carrier-phase error budget that omitted quantized delay. The final probe separates these effects explicitly rather than changing the physics. The 85-degree geometry cases remain outside the 1 mm gate.

Production reuse requires incidence cosine >=0.2 (angle <=78.46 degrees). Short segments below 0.01 m, poles, ill-conditioned intersections and ambiguous boundaries force fallback. This conservative guard frequently prevents urban ground-reflection reuse; it is a documented limitation, not a hidden successful reuse.

CPU tests independently check analytic free space, transparent and quarter-wave layers, the thick lossy limit, Brewster zero, TE/TM projections, normal-incidence basis invariance, rotation covariance and nonfinite/degenerate inputs. GPU probes use the existing lease. Numerical agreement does not establish physical accuracy or novelty.
