"""One bounded, cached Overpass acquisition; no runtime network dependency."""
import hashlib
import json
import argparse
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from wave_twin.acquisition import bounds, normalize_osm_xml

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / 'data/raw/indiranagar-b2'


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--map-api', action='store_true')
    args = parser.parse_args()
    if DEST.exists():
        raise SystemExit('Raw destination already exists; preserve it and inspect cached data.')
    origin = [12.9738, 77.6405, 0]
    bbox = bounds(*origin[:2], extent_m=1250)
    box = ','.join(f'{x:.8f}' for x in bbox)
    query = (f'[out:json][timeout:60][maxsize:33554432];'
             f'(way["building"]({box});relation["building"]({box});'
             f'way["highway"]({box}););out body geom;')
    endpoint = 'https://overpass-api.de/api/interpreter'
    request = Request(endpoint, data=urlencode({'data': query}).encode(),
                      headers={'User-Agent': 'WAVE-TWIN/0.8 local-academic-import'})
    if args.map_api:
        endpoint = 'https://api.openstreetmap.org/api/0.6/map?bbox=' + ','.join(
            f'{bbox[i]:.8f}' for i in (1, 0, 3, 2))
        request = Request(endpoint, headers={'User-Agent': 'WAVE-TWIN/0.8 local-academic-import'})
    with urlopen(request, timeout=90) as response:
        payload = response.read(33554433)
    if len(payload) > 33554432:
        raise ValueError('Response exceeds bounded 32 MiB import')
    data = normalize_osm_xml(payload) if args.map_api else json.loads(payload)
    if 'remark' in data or not data.get('elements'):
        raise ValueError('Incomplete/empty response: ' + str(data.get('remark')))
    DEST.mkdir(parents=True)
    normalized = json.dumps(data, ensure_ascii=False).encode('utf-8') if args.map_api else payload
    (DEST/'osm.json').write_bytes(normalized)
    metadata = dict(region='indiranagar-b2', origin=origin,
                    bbox_south_west_north_east=bbox, requested_extent_m=1250,
                    analysis_extent_m=1000, simulation_extent_m=1200,
                    acquired_at=datetime.now(UTC).isoformat(), endpoint=endpoint,
                    query=None if args.map_api else query, sha256=hashlib.sha256(normalized).hexdigest(),
                    source='OpenStreetMap contributors', license='ODbL-1.0',
                    attribution_url='https://www.openstreetmap.org/copyright')
    if args.map_api:
        (DEST/'osm.xml').write_bytes(payload)
        metadata.update(raw_file='osm.xml', raw_sha256=hashlib.sha256(payload).hexdigest())
    (DEST/'acquisition.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    print(json.dumps(dict(bytes=len(payload), elements=len(data['elements']), metadata=metadata)))


if __name__ == '__main__':
    main()
