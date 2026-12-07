"""Evaluation-only apparent birth events; never imported by discovery or workers."""

from wave_twin.comparison import add_birth_metrics, compare_frames, ratio


def recording_events(
    reference_frames, method_frames, reference_run, method_run, reference_kind="FULL"
):
    if len(reference_frames) != len(method_frames) or not reference_frames:
        raise ValueError("Equal nonempty paired recorded prefixes required")
    if any(
        f.frame.frame_index != i
        for frames in (reference_frames, method_frames)
        for i, f in enumerate(frames)
    ):
        raise ValueError("Contiguous paired prefixes starting at frame zero required")
    rows = []
    seen = set()
    events = []
    previous = None
    for rf, mf in zip(reference_frames, method_frames, strict=True):
        row = add_birth_metrics(
            compare_frames(rf, mf, reference_run, method_run, reference_kind=reference_kind),
            rf,
            mf,
            previous,
        )
        for topology in row.reference_apparent_births:
            events.append(
                {
                    "topology_id": topology,
                    "reference_frame": rf.frame.frame_index,
                    "reference_event": "restoration"
                    if topology in seen
                    else "first_observed_birth",
                }
            )
        seen.update(a.topology_id for a in rf.path_audits)
        rows.append(row)
        previous = rf
    for event in events:
        start = event["reference_frame"]
        topology = event["topology_id"]
        # Stop at the next disappearance: a later episode is not delayed recovery
        # of an already-ended path event. Earlier independent availability is
        # reported separately; observed reference birth is not physical birth proof.
        end = start
        while end < len(reference_frames) and topology in {
            a.topology_id for a in reference_frames[end].path_audits
        }:
            end += 1
        matched = next(
            (
                i
                for i in range(start, end)
                if topology in {m.topology_id for m in rows[i].matched_paths}
            ),
            None,
        )
        event["delay_frames"] = None if matched is None else matched - start
        event["unavailable_reason"] = (
            "No matched method path during the observed reference episode"
            if matched is None
            else None
        )
        event["matched_at_birth"] = matched == start
        event["method_present_before_reference_birth"] = start > 0 and topology in {
            a.topology_id for a in method_frames[start - 1].path_audits
        }
        event["episode_end_exclusive"] = end
    discovered = sum(r.discovered_paths for r in rows)
    matched_discovered = 0
    for row, frame in zip(rows, method_frames, strict=True):
        matches = {p.method_path_id for p in row.matched_paths}
        matched_discovered += sum(
            p.state == "discovered" and p.id in matches for p in frame.frame.paths
        )
    return {
        "interpretation": (
            "Apparent events relative to the selected finite-budget recording, "
            "not independently measured physical births"
        ),
        "reference_kind": reference_kind,
        "events": events,
        "missed_at_birth": sum(not e["matched_at_birth"] for e in events),
        "unrecovered_episodes": sum(e["delay_frames"] is None for e in events),
        "discovery_precision": ratio(
            matched_discovered, discovered, "No independently discovered output paths"
        ).model_dump(),
        "birth_recall_at_event": ratio(
            sum(e["matched_at_birth"] for e in events), len(events), "No apparent reference births"
        ).model_dump(),
        "frames": [r.model_dump(mode="json") for r in rows],
    }
