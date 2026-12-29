"""Make data/borders/ from the complete shapes of Dukcapil: the villages of every regency, and all regencies.

The borders of neighbours stay equal, because they are simplified together. So the villages of a district can be joined
into the district without a gap. Needs `npm ci`, for mapshaper.
"""

import json
import shutil
import subprocess
import sys
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from shapely import make_valid
from shapely.geometry import Polygon, mapping
from shapely.ops import unary_union

import points
from common import DATA, RAW, ROOT, read_json, read_table

MAPSHAPER = ROOT / 'node_modules' / '.bin' / 'mapshaper'
BORDERS = DATA / 'borders'

# The largest shift of a border, in metres.
VILLAGE_DETAIL = 40
REGENCY_DETAIL = 500
# How many times finer the grid of a file becomes, when its points do not fit the grid.
FINER = 100


def signed_area(ring):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:])) / 2


def polygons(rings):
    """ArcGIS gives a flat list: a ring to the right is an area, and a ring to the left is a hole in one of them."""
    rings = [ring for ring in rings if len(ring) > 3]
    areas = [ring for ring in rings if signed_area(ring) < 0]
    holes = [Polygon(ring).representative_point() for ring in rings if signed_area(ring) > 0]
    hole_rings = [ring for ring in rings if signed_area(ring) > 0]

    if not holes:
        return [[ring] for ring in areas]

    result = []

    for ring in areas:
        area = make_valid(Polygon(ring))
        result.append([ring, *(hole for hole, point in zip(hole_rings, holes) if area.contains(point))])

    return result


def split_provinces(folder):
    """Write one GeoJSON file per province, with the shapes that belong to a village of the decree."""
    regions = {row['code']: row for name in ('districts', 'villages') for row in read_table(name)}
    names = points.by_name(regions)
    files, seen = {}, set()

    pages = sorted((RAW / 'borders').glob('*.json'))

    if not pages:
        raise RuntimeError('raw/borders/ is empty. Run pipeline/fetch.py first.')

    for path in pages:
        for feature in read_json(path):
            code = points.find_code(feature['attributes'], regions, names)

            # A village without a point is drawn in the wrong place (see points.drop_outliers).
            if not code or code.count('.') != 3 or not regions[code]['lat']:
                continue

            coordinates = polygons(feature.get('geometry', {}).get('rings', []))

            if not coordinates:
                continue

            province = code[:2]

            if province not in files:
                files[province] = (folder / f'{province}.ndjson').open('w')

            geometry = {'type': 'MultiPolygon', 'coordinates': coordinates}
            files[province].write(json.dumps({'type': 'Feature', 'properties': {'c': code}, 'geometry': geometry}) + '\n')
            seen.add(code)

    for file in files.values():
        file.close()

    return sorted(files), seen


def mapshaper(*arguments):
    result = subprocess.run([MAPSHAPER, *map(str, arguments)], capture_output=True, text=True)

    if result.returncode:
        raise RuntimeError(result.stderr)


def write_whole_numbers(path):
    """Give a file with points between the lines of its grid a grid that is 100 times finer.

    `fix-geometry` adds such points, but TopoJSON has only whole numbers when a file has a grid.
    """
    topology = json.loads(path.read_text())

    if all(isinstance(number, int) for arc in topology['arcs'] for point in arc for number in point):
        return

    for arc in topology['arcs']:
        # A point is the step from the one before it, so only the sums can be rounded.
        exact = [0, 0]
        before = [0, 0]

        for point in arc:
            for axis in (0, 1):
                exact[axis] += point[axis]
                now = round(exact[axis] * FINER)
                point[axis] = now - before[axis]
                before[axis] = now

    topology['transform']['scale'] = [step / FINER for step in topology['transform']['scale']]
    path.write_text(json.dumps(topology, ensure_ascii=False, separators=(',', ':')))


def build_province(folder, output, province):
    """Join the shapes of a village, and write its regencies twice: with all villages, and as one shape each."""
    mapshaper(
        folder / f'{province}.ndjson',
        '-clean',
        '-dissolve2', 'c',
        '-each', 'a = +(this.area / 1e6).toPrecision(4), r = c.slice(0, 5)',
        '-dissolve2', 'r', '+', 'name=regencies',
        '-o', folder / f'regencies-{province}.geojson', 'format=geojson', 'target=regencies',
        '-drop', 'target=regencies',
        '-simplify', f'interval={VILLAGE_DETAIL}', 'keep-shapes', 'target=1',
        '-split', 'r',
        '-each', 'delete this.properties.r', 'target=*',
        '-o', output, 'format=topojson', 'extension=json', 'singles', 'quantization=20000', 'fix-geometry', 'target=*',
    )


def main():
    with tempfile.TemporaryDirectory(dir=RAW) as name:
        folder = Path(name)
        output = folder / 'output'
        output.mkdir()
        provinces, seen = split_provinces(folder)
        print(f'{len(seen)} villages with a shape', flush=True)

        with ThreadPoolExecutor(2) as pool:
            list(pool.map(lambda province: build_province(folder, output, province), provinces))

        mapshaper(
            '-i', *(folder / f'regencies-{province}.geojson' for province in provinces), 'combine-files',
            '-merge-layers', 'name=regencies',
            '-clean',
            '-filter-islands', 'min-area=1km2', 'keep-shapes',
            # As shapes of their own, because `keep-shapes` keeps only the largest island of a shape.
            '-explode',
            '-simplify', f'interval={REGENCY_DETAIL}', 'keep-shapes',
            '-dissolve', 'r',
            '-rename-fields', 'c=r',
            '-o', output / 'regencies.json', 'format=topojson', 'quantization=50000', 'fix-geometry',
        )

        for path in output.iterdir():
            write_whole_numbers(path)

        # Only a complete result replaces the files that are there.
        shutil.rmtree(BORDERS, ignore_errors=True)
        shutil.move(output, BORDERS)


if __name__ == '__main__':
    main()
