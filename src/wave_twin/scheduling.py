"""Deterministic observable scheduling. No reference recordings or GPU imports."""

import math
import time

import numpy as np

from wave_twin.adaptive_contracts import ReceiverSchedule, SchedulerStats
from wave_twin.discovery import SurfaceCatalogue
from wave_twin.storage import content_hash


def normalized(value, scale=1):
    if value is None:
        return 1.0  # Missing required feature is conservative, never silently low risk.
    if not math.isfinite(value) or not math.isfinite(scale) or scale <= 0:
        raise ValueError("Nonfinite risk feature or invalid normalization scale")
    return float(np.clip(value / scale, 0, 1))


def risk_score(features, weights, uniform=False):
    if set(features) != set(weights):
        raise ValueError("Risk feature/weight identities must match")
    if any(not math.isfinite(w) or w < 0 for w in weights.values()):
        raise ValueError("Risk weights must be finite and nonnegative")
    values = {k: normalized(v) for k, v in features.items()}
    total = sum(weights.values())
    contributions = {k: values[k] * w / total if total else 0.0 for k, w in weights.items()}
    return (1.0 if uniform else min(1.0, sum(contributions.values()))), contributions


def allocate(available, scores, ages, budget, minimum, maximum, mode, frame):
    """Reserve rotating minimum service, then weighted or cyclic extra allocation."""
    ids = sorted(k for k, v in available.items() if v > 0)
    allocation = {k: 0 for k in available}
    if not ids:
        return allocation, False, []
    rotated = ids[frame % len(ids) :] + ids[: frame % len(ids)]
    tie = {k: i for i, k in enumerate(rotated)}
    reserve = {k: min(minimum, maximum, available[k]) for k in ids}
    insufficient = budget < sum(reserve.values())
    order = sorted(ids, key=lambda k: (-ages[k], tie[k]))
    left = budget
    for _step in range(minimum):
        for k in order:
            if left and allocation[k] < reserve[k]:
                allocation[k] += 1
                left -= 1
    while left:
        eligible = [k for k in ids if allocation[k] < min(maximum, available[k])]
        if not eligible:
            break
        if mode == "ADAPT":
            chosen = min(eligible, key=lambda k: (-scores[k] / (allocation[k] + 1), tie[k]))
        else:
            chosen = min(eligible, key=lambda k: (allocation[k], tie[k]))
        allocation[chosen] += 1
        left -= 1
    return allocation, insufficient, order


class ScheduledCatalogue(SurfaceCatalogue):
    def __init__(self, index, materials, frequency, config):
        super().__init__(index, materials, frequency)
        self.config = config
        self.policy = config.policy
        self.previous_positions = {}
        self.full_positions = {}
        self.previous_velocity = {}
        self.previous_obstacles = {}
        self.previous_paths = []
        self.pending = {}
        self.cycle_start = {}
        self.cycles = {}
        self.last_service = {}
        self.maximum_gap = 0
        self.streak = 0
        self.last_quality = -1000
        self.current_stats = None

    def precheck(self, index, last_full):
        return (
            ["quality_max_refresh_age"]
            if last_full >= 0 and index - last_full >= self.policy.max_refresh_age
            else []
        )

    def observe(self, index, entities, poses, paths, diagnostics, last_full):
        self.context = (index, entities, poses, paths, diagnostics, last_full)
        receivers = sorted((e for e in entities if e.kind == "receiver"), key=lambda e: e.id)
        rows = []
        for rx in receivers:
            self.last_service.setdefault(rx.id, 0)
            age = max(0, index - self.last_service[rx.id])
            self.maximum_gap = max(self.maximum_gap, age)
            rows.append(
                ReceiverSchedule(
                    receiver_id=rx.id,
                    score=None,
                    features={},
                    contributions={},
                    missing_reasons={"score": "Search skipped before observable-risk calculation"},
                    available_candidates=0,
                    requested=0,
                    allocated=0,
                    executed=0,
                    deferred=0,
                    cycle_remaining=len(self.pending.get(rx.id, set())),
                    cycle_started_frame=self.cycle_start.get(rx.id, index),
                    oldest_deferred_age_frames=(index - self.cycle_start.get(rx.id, index))
                    if self.pending.get(rx.id)
                    else 0,
                    completed_cycles=self.cycles.get(rx.id, 0),
                    service_age_before=age,
                    last_service_frame=self.last_service[rx.id],
                    minimum_satisfied=False,
                    scheduling_reason="awaiting decision",
                )
            )
        self.current_stats = SchedulerStats(
            policy_sha256=content_hash(self.policy),
            policy_name=self.policy.name,
            mode=self.config.id,
            candidate_budget=self.config.candidate_budget,
            unused_budget=self.config.candidate_budget,
            receivers=rows,
            maximum_observed_service_gap=self.maximum_gap,
        )

    def features(self, rx, current_paths, los_receivers, available, total):
        index, entities, poses, _, diagnostics, last_full = self.context
        p = self.policy
        position = np.asarray(rx.position_m)
        previous = self.previous_positions.get(rx.id, position)
        velocity = position - previous
        old_v = self.previous_velocity.get(rx.id, np.zeros(3))
        turn = 0.0
        if min(np.linalg.norm(velocity), np.linalg.norm(old_v)) > 1e-8:
            turn = float(
                (1 - np.dot(velocity, old_v) / np.linalg.norm(velocity) / np.linalg.norm(old_v)) / 2
            )
        # Transmitter movement contributes to every receiver's motion feature.
        tx_motion = max(
            (
                float(
                    np.linalg.norm(
                        np.asarray(t.position_m) - self.previous_positions.get(t.id, t.position_m)
                    )
                )
                for t in entities
                if t.kind == "transmitter"
            ),
            default=0,
        )
        prior = [q for q in self.previous_paths if q.receiver_id == rx.id]
        current = [q for q in current_paths if q.receiver_id == rx.id]
        los_flip = bool(any(q.kind == "los" for q in prior)) != (rx.id in los_receivers)
        # Invalidations are observed from the validated population, not reference truth.
        # FULL path identifiers and cached topology identifiers have different
        # namespaces. Population change avoids treating that rename as churn.
        churn = normalized(abs(len(prior) - len(current)) / max(1, len(prior)))
        churn = max(churn, float(los_flip))
        obstacle = 0.0
        for pose in poses:
            moved = np.linalg.norm(
                np.asarray(pose.position_m) - self.previous_obstacles.get(pose.id, pose.position_m)
            )
            proximity = 1 + np.linalg.norm(position - pose.position_m) / p.obstacle_radius_m
            obstacle = max(obstacle, normalized(float(moved / proximity), p.obstacle_scale_m))
        boundary = incidence = 0.0
        for path in current:
            if path.kind != "specular":
                continue
            topology = self.topology_for_path(path)
            if topology is None:
                continue
            surface = topology
            point = np.asarray(path.vertices_m[1])
            a = np.asarray(path.vertices_m[0])
            cosine = abs(float(np.dot((point - a) / np.linalg.norm(point - a), surface.normal)))
            incidence = max(incidence, normalized((0.5 - cosine) / 0.3))
            if len(surface.boundary_edges):
                first = surface.boundary_edges[:, 0]
                delta = surface.boundary_edges[:, 1] - first
                t = np.clip(
                    np.einsum("ij,ij->i", point - first, delta) / np.sum(delta * delta, axis=1),
                    0,
                    1,
                )
                distance = float(np.linalg.norm(point - (first + t[:, None] * delta), axis=1).min())
                boundary = max(boundary, normalized(1 - distance / p.boundary_scale_m))
        return {
            "motion": normalized(max(float(np.linalg.norm(velocity)), tx_motion), p.motion_scale_m),
            "full_motion": normalized(
                float(np.linalg.norm(position - self.full_positions.get(rx.id, position))),
                p.full_motion_scale_m,
            ),
            "turn": normalized(turn),
            "obstacle": obstacle,
            "churn": churn,
            "boundary": boundary,
            "incidence": incidence,
            "age": normalized(index - self.last_service[rx.id], p.service_age_scale_frames),
            "backlog": normalized(available / max(1, total)),
            "refresh_age": normalized(max(0, index - last_full), p.max_refresh_age),
        }

    def topology_for_path(self, path):
        # Canonical path ID -> surface comes from the owned engine's cache context.
        return self.path_surfaces.get(path.id)

    def search(self, entities, visibility, config, solver, run_id, frame, active_ids=()):
        start = time.perf_counter()
        record = self.current_stats
        # LOS stays mandatory and independent of allocation.
        los, stats, timings, failures = super().search(
            entities,
            visibility,
            config,
            solver.model_copy(update={"specular_reflection": False}),
            run_id,
            frame,
            active_ids,
        )
        los_receivers = {p.receiver_id for p in self.context[3] if p.kind == "los"} | {
            p.topology.receiver_id for p in los
        }
        filtered_start = time.perf_counter()
        queues = {}
        counts = {}
        considered = safely_filtered = 0
        txs = sorted((e for e in entities if e.kind == "transmitter"), key=lambda e: e.id)
        rxs = sorted((e for e in entities if e.kind == "receiver"), key=lambda e: e.id)
        for rx in rxs:
            all_jobs = {}
            eligible = {}
            if solver.specular_reflection and solver.max_depth >= 1:
                for tx in txs:
                    for surface in self.surfaces:
                        all_jobs[(tx.id, surface.id)] = (tx, rx, surface)
                    keep = self.filtered(tx, rx)
                    considered += len(self.surfaces)
                    safely_filtered += len(self.surfaces) - len(keep)
                    for i in keep:
                        eligible[(tx.id, self.surfaces[i].id)] = (tx, rx, self.surfaces[i])
            # Identity-only continuation. Safe rejects receive attention for this state.
            if not self.pending.get(rx.id):
                self.pending[rx.id] = set(all_jobs)
                self.cycle_start[rx.id] = frame
            self.pending[rx.id].intersection_update(eligible)
            queues[rx.id] = [eligible[key] for key in sorted(self.pending[rx.id])]
            counts[rx.id] = (len(eligible), len(all_jobs))
        timings["scheduler_candidate_filtering"] = time.perf_counter() - filtered_start
        feature_start = time.perf_counter()
        feature_rows = {}
        for rx in rxs:
            feature_rows[rx.id] = self.features(
                rx, self.context[3], los_receivers, len(queues[rx.id]), counts[rx.id][1]
            )
        timings["risk_feature_extraction"] = time.perf_counter() - feature_start
        score_start = time.perf_counter()
        scores = {}
        contributions = {}
        for rx in rxs:
            scores[rx.id], contributions[rx.id] = risk_score(
                feature_rows[rx.id], self.policy.weights.model_dump(), self.policy.uniform_risk
            )
        timings["risk_score_computation"] = time.perf_counter() - score_start
        high = max(scores.values(), default=0) >= self.policy.high_risk_threshold
        self.streak = self.streak + 1 if high else 0
        record.high_risk_streak = self.streak
        record.cooldown_remaining = max(
            0, self.policy.refresh_cooldown - (frame - self.last_quality)
        )
        if (
            self.policy.discretionary_refresh
            and self.streak >= self.policy.high_risk_frames
            and not record.cooldown_remaining
        ):
            failures.append("quality_sustained_high_risk")
            self.last_quality = frame
        ranking_start = time.perf_counter()
        for rx in rxs:
            if self.policy.candidate_order == "length":

                def key(job):
                    tx, r, s = job
                    a = np.asarray(tx.position_m)
                    image = a - 2 * np.dot(a - s.origin, s.normal) * s.normal
                    return (float(np.linalg.norm(np.asarray(r.position_m) - image)), tx.id, s.id)

                queues[rx.id].sort(key=key)
        timings["scheduler_candidate_ranking"] = time.perf_counter() - ranking_start
        allocation_start = time.perf_counter()
        ages = {r.receiver_id: r.service_age_before for r in record.receivers}
        amounts, insufficient, order = allocate(
            {k: len(v) for k, v in queues.items()},
            scores,
            ages,
            0 if failures else config.candidate_budget,
            self.policy.minimum_service,
            self.policy.maximum_allocation,
            config.id,
            frame,
        )
        timings["receiver_prioritization_and_allocation"] = time.perf_counter() - allocation_start
        record.insufficient_minimum_budget = insufficient and not failures
        jobs = []
        for row in record.receivers:
            rid = row.receiver_id
            row.score = scores[rid]
            row.features = feature_rows[rid]
            row.contributions = contributions[rid]
            row.missing_reasons = {}
            row.available_candidates = counts[rid][0]
            row.requested = min(len(queues[rid]), self.policy.maximum_allocation)
            row.allocated = amounts[rid]
            row.executed = amounts[rid]
            chosen = queues[rid][: amounts[rid]]
            jobs.extend(chosen)
            for tx, _, surface in chosen:
                self.pending[rid].discard((tx.id, surface.id))
            if chosen:
                self.maximum_gap = max(self.maximum_gap, ages[rid])
                self.last_service[rid] = frame
            row.last_service_frame = self.last_service[rid]
            row.minimum_satisfied = amounts[rid] >= min(self.policy.minimum_service, row.requested)
            row.scheduling_reason = (
                "FULL safeguard overrides discretionary search"
                if failures
                else "no eligible pending candidates"
                if not row.requested
                else "rotating minimum: total budget insufficient"
                if insufficient
                else "minimum service plus risk-weighted extras"
                if config.id == "ADAPT"
                else "minimum service plus round-robin extras"
            )
            row.deferred = max(0, row.available_candidates - row.executed)
            row.selected_surface_ids = [j[2].id for j in chosen[:64]]
            row.selected_ids_omitted = max(0, len(chosen) - 64)
        # Selected identities are reconstructed and checked now, never replayed geometry.
        reflected, other, extra, late = super().search(
            entities,
            visibility,
            config,
            solver.model_copy(update={"los": False}),
            run_id,
            frame,
            [*active_ids, *[p.topology.id for p in los]],
            reflection_selection=jobs,
        )
        failures.extend(late)
        for k, v in extra.items():
            timings[k] = timings.get(k, 0) + v
        for key in (
            "reconstruction_attempts",
            "visibility_checks",
            "coefficient_evaluations",
            "accepted_candidates",
            "duplicate_candidates",
            "rejected_candidates",
            "unsupported_candidates",
            "uncertain_candidates",
        ):
            setattr(stats, key, getattr(stats, key) + getattr(other, key))
        for key, value in other.rejection_reasons.items():
            stats.rejection_reasons[key] = stats.rejection_reasons.get(key, 0) + value
        diagnostics = stats.diagnostics + other.diagnostics
        stats.diagnostics = diagnostics[:64]
        stats.diagnostics_omitted += other.diagnostics_omitted + max(0, len(diagnostics) - 64)
        stats.surfaces_considered = considered
        stats.safely_filtered = safely_filtered
        stats.truncated_candidates = sum(r.deferred for r in record.receivers)
        stats.budget_truncated = stats.truncated_candidates > 0
        maintenance = time.perf_counter()
        for row in record.receivers:
            rid = row.receiver_id
            if counts[rid][1] and not self.pending[rid] and not failures:
                self.cycles[rid] = self.cycles.get(rid, 0) + 1
            row.cycle_remaining = len(self.pending[rid])
            row.cycle_started_frame = self.cycle_start[rid]
            row.oldest_deferred_age_frames = (
                frame - self.cycle_start[rid] if self.pending[rid] else 0
            )
            row.completed_cycles = self.cycles.get(rid, 0)
        record.used_budget = sum(r.executed for r in record.receivers)
        record.unused_budget = config.candidate_budget - record.used_budget
        record.discretionary_search_performed = not failures or bool(jobs)
        record.maximum_observed_service_gap = self.maximum_gap
        timings["search_state_maintenance"] = time.perf_counter() - maintenance
        timings["scheduled_search_total"] = time.perf_counter() - start
        return [*los, *reflected], stats, timings, failures

    def finish(self, frame, paths, reasons, entities, poses):
        record = self.current_stats
        quality = [r for r in reasons if r.startswith("quality_")]
        mandatory = [r for r in reasons if not r.startswith("quality_")]
        record.refresh_kind = (
            "mandatory_and_quality"
            if quality and mandatory
            else "quality"
            if quality
            else "mandatory"
            if mandatory
            else "none"
        )
        record.refresh_reasons = list(reasons)
        record.full_calls_outside_candidate_budget = int(bool(reasons))
        record.budget_overrun_reasons = [
            "mandatory_current_path_validation_and_LOS_outside_reflection_budget"
        ]
        if reasons:
            record.budget_overrun_reasons.append(
                "global_FULL_outside_discretionary_candidate_budget"
            )
        if not record.discretionary_search_performed:
            record.skipped_reason = ";".join(reasons) if reasons else "no discretionary search"
            for row in record.receivers:
                if row.score is None:
                    row.scheduling_reason = record.skipped_reason
        for e in entities:
            position = np.asarray(e.position_m)
            self.previous_velocity[e.id] = position - self.previous_positions.get(e.id, position)
            self.previous_positions[e.id] = position
            if reasons:
                self.full_positions[e.id] = position.copy()
        self.previous_obstacles = {p.id: np.asarray(p.position_m) for p in poses}
        self.previous_paths = list(paths)
        if reasons:
            self.streak = 0
            self.last_quality = frame  # Any FULL satisfies the discretionary quality cooldown.
        return record
