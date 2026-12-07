"""Evaluation-only bounded chart summaries; never imported by a simulation worker."""

from pydantic import Field, FiniteFloat

from wave_twin.comparison import Quantity, compare_frames, compatible, value
from wave_twin.contracts import Contract
from wave_twin.research_storage import read_frame


class ReceiverHistory(Contract):
    receiver_id: str
    risk: FiniteFloat | None
    allocation: int
    deferred: int
    age: int


class HistoryPoint(Contract):
    frame_index: int
    frame_time_s: Quantity
    reference_time_s: Quantity
    channel_nmse: Quantity
    path_recall: Quantity
    full_calls: int
    receivers: list[ReceiverHistory]


class SchedulerHistory(Contract):
    run_id: str
    reference_run_id: str | None
    points: list[HistoryPoint] = Field(max_length=240)
    interpretation: str


def history(run, reference, root):
    if run.state not in ("completed", "cancelled", "failed"):
        raise ValueError("Charts require a terminal recording; no automatic historical polling")
    if reference:
        compatible(reference, run, reference.method.id)
        if len(reference.frames) < len(run.frames):
            raise ValueError("Comparison recording lacks matching frames")
    points = []
    for entry in run.frames:
        f = read_frame(run.id, entry.index, root)
        c = (
            compare_frames(
                read_frame(reference.id, entry.index, root),
                f,
                reference,
                run,
                reference_kind=reference.method.id,
            )
            if reference
            else None
        )
        unavailable = value(None, "Select a compatible comparison recording")
        points.append(
            HistoryPoint(
                frame_index=entry.index,
                frame_time_s=value(
                    entry.timings_s.get("frame_end_to_end"),
                    None if "frame_end_to_end" in entry.timings_s else "Timing not committed",
                ),
                reference_time_s=c.reference_frame_time_s if c else unavailable,
                channel_nmse=c.aggregate_channel_nmse if c else unavailable,
                path_recall=c.path_recall if c else unavailable,
                full_calls=f.accounting.full_solver_calls,
                receivers=[
                    ReceiverHistory(
                        receiver_id=r.receiver_id,
                        risk=r.score,
                        allocation=r.executed,
                        deferred=r.deferred,
                        age=r.service_age_before,
                    )
                    for r in f.scheduler.receivers
                ]
                if f.scheduler
                else [],
            )
        )
    return SchedulerHistory(
        run_id=run.id,
        reference_run_id=reference.id if reference else None,
        points=points,
        interpretation=(
            c.interpretation
            if reference and points
            else "Recorded measured costs and heuristic risk; no paired error available"
        ),
    )
