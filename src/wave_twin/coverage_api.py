"""Bounded HTTP coverage control and binary replay. No GPU initialization."""

import csv
import io

import numpy as np
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, Response

from wave_twin import coverage_storage as store
from wave_twin.coverage_contracts import CoverageConfig
from wave_twin.coverage_math import aggregate, logarithm, power, statistics
from wave_twin.jobs import QueueFullError


def router(manager):
    api = APIRouter(prefix="/api/coverage")

    def call(fn, *args):
        try:
            return fn(*args)
        except FileNotFoundError as e:
            raise HTTPException(404, str(e)) from e
        except (ValueError, KeyError) as e:
            raise HTTPException(422, str(e)) from e
        except QueueFullError as e:
            raise HTTPException(429, str(e)) from e

    @api.get("")
    def recent():
        runs, errors = manager.recent(100)
        return dict(runs=runs, errors=errors)

    @api.post("", status_code=202)
    def submit(config: CoverageConfig):
        key = call(lambda: store.json_hash(store.snapshot(config)))
        for run in manager.recent(100)[0]:
            if run.state == "completed" and run.cache_key == key:
                call(store.result, run.id, manager.root)
                return run
        return call(manager.submit, config)

    @api.get("/{identity}")
    def get(identity: str):
        return call(manager.get, identity)

    @api.post("/{identity}/cancel")
    def cancel(identity: str):
        return call(manager.request, identity, "cancel")

    @api.get("/{identity}/result")
    def result(identity: str):
        return call(store.result, identity, manager.root)

    @api.get("/{identity}/scene")
    def scene(identity: str):
        data = call(store.read_snapshot, identity, manager.root)
        return dict(view=data["view"], source=data["source"])

    @api.get("/{identity}/file/{name}")
    def file(identity: str, name: str):
        data = call(store.result, identity, manager.root)
        if name not in data["files"]:
            raise HTTPException(404, "Unknown artifact")
        return FileResponse(
            manager.root / identity / name, media_type="application/octet-stream", filename=name
        )

    @api.get("/{identity}/statistics")
    def summary(
        identity: str,
        tx: int = Query(default=0, ge=0, le=3),
        mode: str = "individual",
        outdoor: bool = False,
        threshold: float = Query(default=-90, ge=-200, le=60),
    ):
        r = call(store.result, identity, manager.root)
        a = call(store.arrays, identity, manager.root)
        powers = [t["power_dbm"] for t in r["config"]["transmitters"]]
        if tx >= len(powers) or mode not in ("individual", "strongest", "total"):
            raise HTTPException(422, "Invalid metric selection")
        w = (
            power(a["gain"][tx], powers[tx])
            if mode == "individual"
            else aggregate(a["gain"], powers, mode)
        )
        eligible = a["inside"] & (a["outdoor"] if outdoor else True)
        summary = statistics(w, eligible, r["config"]["cell_size_m"] ** 2, threshold)
        assignment = aggregate(a["gain"], powers, "assignment")
        summary["strongest_transmitter_cells"] = {
            t["id"]: int(((assignment == i) & eligible).sum())
            for i, t in enumerate(r["config"]["transmitters"])
        }
        summary["strongest_unavailable_cells"] = int(((assignment < 0) & eligible).sum())
        return summary

    @api.get("/{identity}/export.csv")
    def export(identity: str):
        r = call(store.result, identity, manager.root)
        a = call(store.arrays, identity, manager.root)
        if a["gain"].size > 250000:
            raise HTTPException(422, "CSV limit 250000 transmitter-cells; use NPZ binary export")
        text = io.StringIO()
        writer = csv.writer(text)
        writer.writerow(
            [
                "map_id",
                "scene_sha256",
                "source_frame",
                "tx",
                "row",
                "column",
                "east_m",
                "north_m",
                "height_m",
                "gain_linear",
                "gain_db",
                "power_w",
                "power_dbm",
                "status",
                "outdoor",
                "inside_requested",
            ]
        )
        for t, tx in enumerate(r["config"]["transmitters"]):
            watts = power(a["gain"][t], tx["power_dbm"])
            db = logarithm(a["gain"][t])
            dbm = logarithm(watts, 1000)
            for row, col in np.ndindex(watts.shape):
                writer.writerow(
                    [
                        identity,
                        r["scene_sha256"],
                        r["config"]["source_frame"] if r["source"] else "",
                        tx["id"],
                        row,
                        col,
                        *a["centers"][row, col],
                        float(a["gain"][t, row, col]),
                        float(db[row, col]) if np.isfinite(db[row, col]) else "",
                        float(watts[row, col]),
                        float(dbm[row, col]) if np.isfinite(dbm[row, col]) else "",
                        int(a["status"][t, row, col]),
                        bool(a["outdoor"][row, col]),
                        bool(a["inside"][row, col]),
                    ]
                )
        return Response(
            text.getvalue(),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=coverage.csv"},
        )

    @api.get("/{identity}/compare/{other}")
    def compare(identity: str, other: str):
        first = call(store.result, identity, manager.root)
        second = call(store.result, other, manager.root)
        keys = (
            "scene_id",
            "center_m",
            "size_m",
            "cell_size_m",
            "height_m",
            "frequency_hz",
            "transmitters",
            "receiver",
        )
        if any(first["config"][k] != second["config"][k] for k in keys):
            raise HTTPException(
                422, "Comparison requires identical grid, transmitter and receiver conventions"
            )
        a = call(store.arrays, identity, manager.root)
        b = call(store.arrays, other, manager.root)
        ok = (a["gain"] > 0) & (b["gain"] > 0) & np.isfinite(a["gain"]) & np.isfinite(b["gain"])
        delta = logarithm(b["gain"])[ok] - logarithm(a["gain"])[ok]
        return dict(
            first=identity,
            second=other,
            paired_positive_cells=int(ok.sum()),
            mean_delta_db=float(delta.mean()) if len(delta) else None,
            rmse_delta_db=float(np.sqrt(np.mean(delta**2))) if len(delta) else None,
            zero_cells_first=int((a["gain"] == 0).sum()),
            zero_cells_second=int((b["gain"] == 0).sum()),
            meaning=(
                "Second minus first estimate; stochastic and physical differences not separated"
            ),
        )

    return api
