"""Empirical accuracy-cost nondominated sets per exact realization/repeat (Phase 9, offline).

Cost = complete process wall time; error = run all-path channel NMSE. Only trials with defined
NMSE are used. Ties in both coordinates remain members. Within-realization only; no universal
optimality claim.
"""

import csv
import hashlib
import json
from collections import Counter, defaultdict
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POINTER = ROOT / "data/experiments/p9-final-v2/analysis-pointer.json"


def main():
    pointer = json.loads(POINTER.read_text())
    results = ROOT / pointer["path"]
    if hashlib.sha256(results.read_bytes()).hexdigest() != pointer["sha256"]:
        raise SystemExit("Published analysis checksum mismatch")
    trials = results.parent / "trials.csv"
    groups = defaultdict(list)
    for row in csv.DictReader(trials.open(encoding="utf-8")):
        if row["channel_nmse"] in ("", "None"):
            continue
        key = (row["realization"], row["repeat"])
        groups[key].append((float(row["process_wall_s"]), float(row["channel_nmse"]),
                            f"{row['variant']}/{row['backend']}", row["trial_id"]))
    members, appearances, sets = Counter(), Counter(), []
    for key, points in sorted(groups.items()):
        if len(points) < 3:
            continue
        front = [p for p in points if not any(
            (q[0] <= p[0] and q[1] <= p[1]) and (q[0] < p[0] or q[1] < p[1]) for q in points)]
        for p in points:
            appearances[p[2]] += 1
        for p in front:
            members[p[2]] += 1
        sets.append(dict(realization=key[0], repeat=int(key[1]), candidates=len(points),
                         nondominated=[dict(method=p[2], trial=p[3], process_s=p[0],
                                            channel_nmse=p[1]) for p in sorted(front)]))
    summary = sorted(([m, members[m], appearances[m], members[m] / appearances[m]]
                      for m in appearances), key=lambda r: (-r[3], r[0]))
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    out = ROOT / "docs/phase9/processed" / ("pareto-" + stamp)
    out.mkdir(exist_ok=False)
    (out / "pareto.json").write_text(json.dumps(dict(
        source=pointer, trials_csv_sha256=hashlib.sha256(trials.read_bytes()).hexdigest(),
        definition=__doc__.strip(), realizations=len(sets),
        membership=[dict(method=m, nondominated=k, appearances=n, fraction=f)
                    for m, k, n, f in summary],
        sets=sets), indent=1), encoding="utf-8")
    print(out)
    for m, k, n, f in summary:
        print(f"{m:28s} {k:4d}/{n:<4d} {f:.2f}")


if __name__ == "__main__":
    main()
