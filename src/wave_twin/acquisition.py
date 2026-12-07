"""Explicit, cached OpenStreetMap acquisition. Never called by the web application."""

import argparse
import hashlib
import json
import math
import xml.etree.ElementTree as ET
from datetime import UTC, datetime
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from wave_twin.paths import PROJECT_ROOT
from wave_twin.storage import atomic_json

CANDIDATES = {
    "indiranagar": (12.9738, 77.6405),
    "hsr-layout": (12.9136, 77.6440),
    "richmond-town": (12.9635, 77.6035),
}
ENDPOINT = "https://overpass-api.de/api/interpreter"


def normalize_osm_xml(payload):
    """Normalize a bounded official map response; retain original XML separately."""
    root = ET.fromstring(payload)
    if root.tag != "osm":
        raise ValueError("Expected an OSM XML document")
    nodes = {
        n.attrib["id"]: {"lat": float(n.attrib["lat"]), "lon": float(n.attrib["lon"])}
        for n in root.findall("node")
    }
    ways = {}
    elements = []
    for item in root:
        if item.tag not in ("way", "relation", "node"):
            continue
        e = {
            "type": item.tag,
            "id": int(item.attrib["id"]),
            "tags": {t.attrib["k"]: t.attrib["v"] for t in item.findall("tag")},
        }
        if item.tag == "way":
            refs = [n.attrib["ref"] for n in item.findall("nd")]
            e["nodes"] = [int(n) for n in refs]
            e["geometry"] = [nodes.get(n) for n in refs]
            ways[e["id"]] = e
        elif item.tag == "node":
            e.update(nodes[item.attrib["id"]])
        else:
            e["members"] = [
                {
                    "type": m.attrib["type"],
                    "ref": int(m.attrib["ref"]),
                    "role": m.attrib.get("role", ""),
                }
                for m in item.findall("member")
            ]
        elements.append(e)
    for e in elements:
        for member in e.get("members", []):
            if member["type"] == "way" and member["ref"] in ways:
                member["geometry"] = ways[member["ref"]]["geometry"]
    return {
        "version": 0.6,
        "generator": "WAVE TWIN normalization of official OSM map XML",
        "elements": elements,
    }


def acquire_map(name, *, fetch=False, cached_xml=None):
    latitude, longitude = CANDIDATES[name]
    bbox = bounds(latitude, longitude)
    directory = PROJECT_ROOT / "data" / "raw" / name
    if (directory / "osm.json").exists():
        return acquire(name)
    if cached_xml is None:
        if not fetch:
            raise FileNotFoundError("No cache; use --fetch explicitly")
        south, west, north, east = bbox
        url = "https://api.openstreetmap.org/api/0.6/map?bbox=" + ",".join(
            f"{v:.8f}" for v in [west, south, east, north]
        )
        with urlopen(
            Request(url, headers={"User-Agent": "WaveTwinAcademic/0.2"}), timeout=60
        ) as response:
            payload = response.read(16_777_217)
    else:
        payload = cached_xml.read_bytes()
    if len(payload) > 16_777_216:
        raise ValueError("OSM response exceeds 16 MiB limit")
    data = normalize_osm_xml(payload)
    xml_bounds = ET.fromstring(payload).find("bounds")
    if xml_bounds is not None:
        bbox = [float(xml_bounds.attrib[k]) for k in ("minlat", "minlon", "maxlat", "maxlon")]
    url = "https://api.openstreetmap.org/api/0.6/map?bbox=" + ",".join(
        str(bbox[i]) for i in (1, 0, 3, 2)
    )
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "osm.xml").write_bytes(payload)
    atomic_json(directory / "osm.json", data)
    atomic_json(
        directory / "acquisition.json",
        {
            "region": name,
            "origin": [latitude, longitude, 0],
            "bbox_south_west_north_east": bbox,
            "requested_extent_m": 300,
            "acquired_at": datetime.now(UTC).isoformat(),
            "endpoint": url,
            "raw_file": "osm.xml",
            "raw_sha256": hashlib.sha256(payload).hexdigest(),
            "sha256": hashlib.sha256((directory / "osm.json").read_bytes()).hexdigest(),
            "source": "OpenStreetMap contributors",
            "license": "ODbL-1.0",
            "attribution_url": "https://www.openstreetmap.org/copyright",
        },
    )
    return acquire(name)


def bounds(latitude, longitude, extent_m=300):
    dy = extent_m / 2 / 110_600
    dx = extent_m / 2 / (111_320 * math.cos(math.radians(latitude)))
    return [latitude - dy, longitude - dx, latitude + dy, longitude + dx]


def acquire(name, *, fetch=False, endpoint=ENDPOINT):
    latitude, longitude = CANDIDATES[name]
    bbox = bounds(latitude, longitude)
    directory = PROJECT_ROOT / "data" / "raw" / name
    source = directory / "osm.json"
    if source.exists():
        data = json.loads(source.read_text("utf-8"))
    else:
        if not fetch:
            raise FileNotFoundError(f"No cached extract for {name}; explicitly pass --fetch")
        box = ",".join(f"{value:.8f}" for value in bbox)
        query = (
            f'[out:json][timeout:45][maxsize:16777216];(nwr["building"]({box});'
            f'way["highway"]({box}););out body geom;'
        )
        request = Request(
            endpoint,
            data=urlencode({"data": query}).encode(),
            headers={
                "User-Agent": "WAVE-TWIN/0.2 local-academic-scene-import",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
        with urlopen(request, timeout=60) as response:
            payload = response.read(16_777_217)
        if len(payload) > 16_777_216:
            raise ValueError("Overpass response exceeds 16 MiB limit")
        data = json.loads(payload)
        if "remark" in data:
            raise ValueError("Overpass returned an incomplete/error response: " + data["remark"])
        if "elements" not in data:
            raise ValueError("Not an Overpass element response")
        directory.mkdir(parents=True, exist_ok=True)
        source.write_bytes(payload)
        atomic_json(
            directory / "acquisition.json",
            {
                "region": name,
                "origin": [latitude, longitude, 0],
                "bbox_south_west_north_east": bbox,
                "requested_extent_m": 300,
                "acquired_at": datetime.now(UTC).isoformat(),
                "endpoint": endpoint,
                "query": query,
                "sha256": hashlib.sha256(payload).hexdigest(),
                "source": "OpenStreetMap contributors",
                "license": "ODbL-1.0",
                "attribution_url": "https://www.openstreetmap.org/copyright",
            },
        )
    elements = data["elements"]
    buildings = [e for e in elements if "building" in e.get("tags", {})]
    roads = [e for e in elements if "highway" in e.get("tags", {})]
    return {
        "region": name,
        "bbox": bbox,
        "buildings": len(buildings),
        "roads": len(roads),
        "height_tags": sum("height" in e.get("tags", {}) for e in buildings),
        "level_tags": sum("building:levels" in e.get("tags", {}) for e in buildings),
        "relations": sum(e["type"] == "relation" for e in buildings),
        "road_names": sorted({e["tags"]["name"] for e in roads if "name" in e["tags"]}),
        "bytes": source.stat().st_size,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate", choices=list(CANDIDATES), required=True)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    print(json.dumps(acquire_map(args.candidate, fetch=args.fetch), indent=2))


if __name__ == "__main__":
    main()
