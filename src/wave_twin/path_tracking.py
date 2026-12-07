"""Conservative observed topology correspondence; never a path-reuse algorithm."""

from collections import defaultdict

from wave_twin.dynamic_contracts import Correspondence, PathEvents


def topology(path, detail):
    # Primitive IDs are deliberately strict. Crossing a triangle seam may create an
    # apparent birth/death; avoid falsely asserting physical path identity.
    return (
        path.transmitter_id,
        path.receiver_id,
        path.kind,
        tuple(zip(path.interaction_object_ids, detail.primitive_indices, strict=True)),
    )


def correspond(previous, frame, details):
    old, new = defaultdict(list), defaultdict(list)
    if previous:
        detail_map = {d.path_id: d for d in previous.path_details}
        events = {e.path_id: e for e in previous.events.current}
        for p in previous.frame.paths:
            old[topology(p, detail_map[p.id])].append((p, events[p.id]))
    detail_map = {d.path_id: d for d in details}
    for p in frame.paths:
        new[topology(p, detail_map[p.id])].append(p)
    current, disappeared, uncertain_old = [], [], []
    for key in old.keys() | new.keys():
        before, after = old[key], new[key]
        ambiguous = len(before) > 1 or len(after) > 1
        if not after:
            disappeared.extend(e.track_id for _, e in before)
        elif ambiguous:
            uncertain_old.extend(e.track_id for _, e in before)
        for p in after:
            continuing = len(before) == len(after) == 1
            current.append(
                Correspondence(
                    path_id=p.id,
                    track_id=before[0][1].track_id
                    if continuing
                    else f"f{frame.frame_index}-{p.id}",
                    state="continuing" if continuing else "uncertain" if ambiguous else "appeared",
                    previous_path_id=before[0][0].id if continuing else None,
                )
            )
    return PathEvents(
        current=sorted(current, key=lambda e: e.path_id),
        disappeared_track_ids=sorted(disappeared),
        uncertain_previous_track_ids=sorted(uncertain_old),
    )
