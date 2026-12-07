"""Evaluation-only paired recording metrics. Never imported by incremental.py.

Carrier is already in b: H(delta_f)=sum b*exp(-j*2*pi*delta_f*tau).
Match canonical topology first, then geometry; ambiguous populations stay explicit.
"""

from collections import defaultdict
from typing import Literal

import numpy as np
from pydantic import Field, FiniteFloat, model_validator

from wave_twin.contracts import Contract

GEOMETRY_MATCH_M = 0.001
PHASE_FLOOR = 1e-15
DEFAULT_OFFSETS_HZ = [-5e6, 0.0, 5e6]


class Quantity(Contract):
    value: FiniteFloat | None
    unavailable_reason: str | None = None

    @model_validator(mode="after")
    def defined(self):
        if (self.value is None) != (self.unavailable_reason is not None):
            raise ValueError(
                "Undefined quantity requires a reason; defined quantity cannot have one"
            )
        return self


class MatchedPath(Contract):
    topology_id: str
    reference_path_id: str
    method_path_id: str
    length_error_m: FiniteFloat
    reflection_point_error_m: FiniteFloat
    delay_error_s: FiniteFloat
    complex_absolute_error: FiniteFloat
    amplitude_absolute_error: FiniteFloat
    phase_error_rad: Quantity


class LinkComparison(Contract):
    receiver_id: str
    reference_paths: int
    method_paths: int
    channel_nmse: Quantity
    reference_incoherent_power_w: FiniteFloat
    method_incoherent_power_w: FiniteFloat
    incoherent_power_error_db: Quantity
    reference_coherent_power_w: FiniteFloat
    method_coherent_power_w: FiniteFloat
    coherent_power_error_db: Quantity
    channel_error_energy: FiniteFloat
    reference_channel_energy: FiniteFloat


class FrameComparison(Contract):
    reference_run_id: str
    method_run_id: str
    reference_method: str = "FULL"
    method: str = "REFIT"
    discovered_paths: int = 0
    restored_paths: int = 0
    search_truncated: bool = False
    search_reconstruction_attempts: int = 0
    search_time_s: FiniteFloat = 0
    reference_apparent_births: list[str] = Field(default_factory=list)
    missed_reference_births: list[str] = Field(default_factory=list)
    discovery_precision: Quantity = Field(
        default_factory=lambda: Quantity(
            value=None, unavailable_reason="No independently discovered output paths"
        )
    )
    discovery_recall: Quantity = Field(
        default_factory=lambda: Quantity(
            value=None, unavailable_reason="Adjacent reference event not evaluated"
        )
    )
    frame_index: int
    simulation_time_s: FiniteFloat
    frequency_offsets_hz: list[FiniteFloat]
    reference_paths: int
    method_paths: int
    matched_paths: list[MatchedPath]
    missing_reference_path_ids: list[str]
    additional_method_path_ids: list[str]
    ambiguous_reference_path_ids: list[str]
    ambiguous_method_path_ids: list[str]
    geometric_mismatch_topologies: list[str]
    path_precision: Quantity
    path_recall: Quantity
    validated_reuse_ratio: Quantity
    matched_coefficient_nmse: Quantity
    matched_amplitude_nmse: Quantity
    aggregate_channel_nmse: Quantity
    unmatched_reference_energy_ratio: Quantity
    matched_complex_error_energy: FiniteFloat
    matched_reference_energy: FiniteFloat
    links: list[LinkComparison]
    reference_frame_time_s: Quantity
    method_frame_time_s: Quantity
    reference_full_solver_calls: int
    method_full_solver_calls: int
    reused_paths: int
    freshly_solved_paths: int
    refresh_reasons: list[str]
    geometry_match_tolerance_m: FiniteFloat = GEOMETRY_MATCH_M
    interpretation: str = (
        "Paired finite-budget numerical reference; no field-ground-truth or completeness claim"
    )


class ComparisonRequest(Contract):
    reference_run_id: str
    method_run_id: str
    frame_index: int = Field(ge=0)
    reference_kind: Literal["FULL", "REFIT", "DISCOVER", "ROUND_ROBIN"] = "FULL"


def value(number, reason=None):
    return Quantity(value=float(number) if number is not None else None, unavailable_reason=reason)


def ratio(numerator, denominator, reason):
    return value(numerator / denominator) if denominator > 0 else value(None, reason)


def power_db_error(method, reference):
    if min(method, reference) <= 0:
        return value(None, "A power is zero; no finite logarithmic difference")
    return value(10 * np.log10(method / reference))


def channel(paths, offsets):
    coefficients = np.array([complex(p.coefficient_real, p.coefficient_imag) for p in paths])
    delays = np.array([p.delay_s for p in paths])
    return (
        coefficients[None, :] * np.exp(-2j * np.pi * np.asarray(offsets)[:, None] * delays[None, :])
    ).sum(axis=1)


def compatible(reference, method, reference_kind="FULL"):
    if (
        reference_kind not in ("FULL", "REFIT", "DISCOVER", "ROUND_ROBIN")
        or reference.method.id != reference_kind
    ):
        raise ValueError("Reference recording must use " + reference_kind)
    if reference_kind != "FULL" and not (
        method.method.id == "ADAPT" or reference_kind == "REFIT" and method.method.id == "DISCOVER"
    ):
        raise ValueError(
            "REFIT comparison reference is restricted to explicitly labeled DISCOVER comparisons"
        )
    if (
        reference.scenario_sha256 != method.scenario_sha256
        or reference.scenario != method.scenario
        or reference.expected_frames != method.expected_frames
    ):
        raise ValueError(
            "Incompatible physical scenarios, clocks, material/solver settings or seeds"
        )
    if reference.scenario.solver.antenna != "single_isotropic_vertical":
        raise ValueError("Unsupported comparison antenna convention")


def compare_frames(
    reference, method, reference_run, method_run, offsets=None, reference_kind="FULL"
):
    compatible(reference_run, method_run, reference_kind)
    offsets = DEFAULT_OFFSETS_HZ if offsets is None else list(offsets)
    if (
        not 1 <= len(offsets) <= 129
        or not np.isfinite(offsets).all()
        or max(abs(np.asarray(offsets))) > 1e8
    ):
        raise ValueError("Require 1--129 finite baseband offsets within 100 MHz")
    if (
        reference.frame.frame_index != method.frame.frame_index
        or reference.state_sha256 != method.state_sha256
        or reference.scenario_sha256 != method.scenario_sha256
        or reference.frame.simulation_time_s != method.frame.simulation_time_s
        or reference.frame.frequency_hz != method.frame.frequency_hz
    ):
        raise ValueError("Comparison frames must represent the same authoritative physical state")
    ref_paths = {p.id: p for p in reference.frame.paths}
    met_paths = {p.id: p for p in method.frame.paths}
    ref_details = {p.path_id: p for p in reference.path_details}
    met_details = {p.path_id: p for p in method.path_details}
    groups = []
    for frame in [reference, method]:
        mapping = defaultdict(list)
        for audit in frame.path_audits:
            mapping[audit.topology_id].append(audit)
        groups.append(mapping)
    matched = []
    missing, additional, amb_ref, amb_met, mismatches = [], [], [], [], []
    error_energy = reference_energy = amplitude_error = 0.0
    for identity in sorted(set(groups[0]) | set(groups[1])):
        refs, mets = groups[0].get(identity, []), groups[1].get(identity, [])
        if (
            len(refs) > 1
            or len(mets) > 1
            or any(a.topology_support == "ambiguous" for a in refs + mets)
        ):
            amb_ref.extend(a.path_id for a in refs)
            amb_met.extend(a.path_id for a in mets)
            continue
        if not refs:
            additional.extend(a.path_id for a in mets)
            continue
        if not mets:
            missing.extend(a.path_id for a in refs)
            continue
        r, m = ref_paths[refs[0].path_id], met_paths[mets[0].path_id]
        rv, mv = np.asarray(r.vertices_m), np.asarray(m.vertices_m)
        length_error = abs(ref_details[r.id].length_m - met_details[m.id].length_m)
        point_error = (
            float(np.max(np.linalg.norm(rv - mv, axis=1))) if rv.shape == mv.shape else None
        )
        if point_error is None or max(point_error, length_error) > GEOMETRY_MATCH_M:
            mismatches.append(identity)
            missing.append(r.id)
            additional.append(m.id)
            continue
        a, b = (
            complex(r.coefficient_real, r.coefficient_imag),
            complex(m.coefficient_real, m.coefficient_imag),
        )
        error_energy += abs(b - a) ** 2
        reference_energy += abs(a) ** 2
        amplitude_error += (abs(b) - abs(a)) ** 2
        phase = (
            value(float(np.angle(b * np.conj(a))))
            if min(abs(a), abs(b)) > PHASE_FLOOR
            else value(None, "Coefficient magnitude at or below 1e-15 phase floor")
        )
        matched.append(
            MatchedPath(
                topology_id=identity,
                reference_path_id=r.id,
                method_path_id=m.id,
                length_error_m=length_error,
                reflection_point_error_m=point_error,
                delay_error_s=abs(r.delay_s - m.delay_s),
                complex_absolute_error=abs(b - a),
                amplitude_absolute_error=abs(abs(b) - abs(a)),
                phase_error_rad=phase,
            )
        )
    links = []
    channel_error = channel_reference = 0.0
    transmit_w = 10 ** ((reference_run.scenario.solver.transmit_power_dbm - 30) / 10)
    for receiver in (e for e in reference.frame.entities if e.kind == "receiver"):
        rp = [p for p in ref_paths.values() if p.receiver_id == receiver.id]
        mp = [p for p in met_paths.values() if p.receiver_id == receiver.id]
        hr, hm = channel(rp, offsets), channel(mp, offsets)
        error = float(np.sum(abs(hm - hr) ** 2))
        energy = float(np.sum(abs(hr) ** 2))
        channel_error += error
        channel_reference += energy
        ir = sum(p.coefficient_real**2 + p.coefficient_imag**2 for p in rp) * transmit_w
        im = sum(p.coefficient_real**2 + p.coefficient_imag**2 for p in mp) * transmit_w
        cr = float(abs(channel(rp, [0])[0]) ** 2) * transmit_w
        cm = float(abs(channel(mp, [0])[0]) ** 2) * transmit_w
        links.append(
            LinkComparison(
                receiver_id=receiver.id,
                reference_paths=len(rp),
                method_paths=len(mp),
                channel_nmse=ratio(
                    error, energy, "Zero reference channel energy across evaluated offsets"
                ),
                reference_incoherent_power_w=ir,
                method_incoherent_power_w=im,
                incoherent_power_error_db=power_db_error(im, ir),
                reference_coherent_power_w=cr,
                method_coherent_power_w=cm,
                coherent_power_error_db=power_db_error(cm, cr),
                channel_error_energy=error,
                reference_channel_energy=energy,
            )
        )
    energies = {p.id: p.coefficient_real**2 + p.coefficient_imag**2 for p in ref_paths.values()}
    missed = sum(energies[i] for i in missing + amb_ref)
    i = reference.frame.frame_index
    ref_time = reference_run.frames[i].timings_s.get("frame_end_to_end")
    met_time = method_run.frames[i].timings_s.get("frame_end_to_end")
    return FrameComparison(
        reference_run_id=reference_run.id,
        reference_method=reference_run.method.id,
        method=method_run.method.id,
        discovered_paths=method.accounting.independently_discovered_paths,
        restored_paths=method.discovery.restored_paths if method.discovery else 0,
        search_truncated=method.discovery.budget_truncated if method.discovery else False,
        search_reconstruction_attempts=method.discovery.reconstruction_attempts
        if method.discovery
        else 0,
        search_time_s=method.timings_s.get("discovery_total_including_cache_insertion", 0),
        interpretation=(
            "Paired finite-budget numerical reference; no field-ground-truth or completeness claim"
            if reference_kind == "FULL"
            else (
                f"Explicit {reference_kind}-versus-{method_run.method.id} difference; "
                f"{reference_kind} may miss births and is not ground truth"
            )
        ),
        method_run_id=method_run.id,
        frame_index=i,
        simulation_time_s=reference.frame.simulation_time_s,
        frequency_offsets_hz=offsets,
        reference_paths=len(ref_paths),
        method_paths=len(met_paths),
        matched_paths=matched,
        missing_reference_path_ids=missing,
        additional_method_path_ids=additional,
        ambiguous_reference_path_ids=amb_ref,
        ambiguous_method_path_ids=amb_met,
        geometric_mismatch_topologies=mismatches,
        path_precision=ratio(len(matched), len(met_paths), "No method paths"),
        path_recall=ratio(len(matched), len(ref_paths), "No reference paths"),
        validated_reuse_ratio=ratio(
            method.accounting.validated_reused_paths,
            method.accounting.eligible_cached_paths,
            "No eligible cached paths",
        ),
        matched_coefficient_nmse=ratio(
            error_energy, reference_energy, "No nonzero matched reference coefficients"
        ),
        matched_amplitude_nmse=ratio(
            amplitude_error, reference_energy, "No nonzero matched reference coefficients"
        ),
        aggregate_channel_nmse=ratio(
            channel_error, channel_reference, "Zero reference channel energy across links/offsets"
        ),
        unmatched_reference_energy_ratio=ratio(
            missed, sum(energies.values()), "Zero total reference path energy"
        ),
        matched_complex_error_energy=error_energy,
        matched_reference_energy=reference_energy,
        links=links,
        reference_frame_time_s=value(
            ref_time, None if ref_time is not None else "Timing not yet committed"
        ),
        method_frame_time_s=value(
            met_time, None if met_time is not None else "Timing not yet committed"
        ),
        reference_full_solver_calls=reference.accounting.full_solver_calls,
        method_full_solver_calls=method.accounting.full_solver_calls,
        reused_paths=method.accounting.validated_reused_paths,
        freshly_solved_paths=method.accounting.freshly_solved_paths,
        refresh_reasons=method.accounting.refresh_reasons,
    )


def add_birth_metrics(comparison, reference, method, previous_reference):
    """Adjacent-frame apparent births; zero-denominator metrics stay undefined."""
    if reference.frame.frame_index > 0:
        if (
            previous_reference is None
            or previous_reference.frame.frame_index != reference.frame.frame_index - 1
        ):
            raise ValueError("Adjacent reference frame required for birth metrics")
        previous = {a.topology_id for a in previous_reference.path_audits}
        current = {
            a.topology_id for a in reference.path_audits if a.topology_support != "ambiguous"
        }
        births = current - previous
    else:
        births = set()  # Initial presence is not a within-recording birth.
    matched = {p.topology_id for p in comparison.matched_paths}
    discovered = {
        a.topology_id
        for a in method.path_audits
        if a.discovery is not None
        and a.discovery.discovery_type in ("new_los", "new_reflection", "restored")
    }
    comparison.reference_apparent_births = sorted(births)
    comparison.missed_reference_births = sorted(births - matched)
    comparison.discovery_recall = ratio(
        len(births & matched), len(births), "No apparent reference births at this frame"
    )
    comparison.discovery_precision = ratio(
        len(discovered & matched), len(discovered), "No independently discovered output paths"
    )
    return comparison
