"""Read the map of Dukcapil (the civil registry): the people of every village and one point inside its area."""

import math
from collections import defaultdict
from statistics import median

from shapely.geometry import Polygon
from shapely.ops import unary_union

from common import RAW, level, parent, read_json
from postal import closest, number_key

# Dukcapil still numbers the villages of Papua Barat Daya in another way than the decree. Match them by name.
RENUMBERED = '96'

# A village this far from the middle of its district, and much farther than its neighbours, is drawn in the wrong place.
FAR_KM = 40
FAR_RATIO = 6


def distance(a, b):
    """Kilometres between two (lat, lng) points. Exact enough this close to the equator."""
    east = (a[1] - b[1]) * math.cos(math.radians((a[0] + b[0]) / 2))

    return 111.2 * math.hypot(a[0] - b[0], east)


def middle(points):
    return median(point[0] for point in points), median(point[1] for point in points)


def village_code(attributes):
    parts = [attributes[name] for name in ('no_prop', 'no_kab', 'no_kec', 'no_kel')]

    return None if None in parts else '{:02d}.{:02d}.{:02d}.{:04d}'.format(*parts)


def inner_point(rings):
    shapes = [Polygon(ring).buffer(0) for ring in rings if len(ring) > 3]
    shape = unary_union([shape for shape in shapes if not shape.is_empty])

    if shape.is_empty:
        return None

    point = shape.representative_point()

    return round(point.y, 5), round(point.x, 5)


def by_name(regions):
    """Return {(regency code, district name): {village name: code}} for the province with other numbers."""
    names = defaultdict(dict)

    for code, region in regions.items():
        if code.startswith(RENUMBERED) and level(code) == 3:
            district = parent(code)
            names[(parent(district), number_key(regions[district]['name']))][number_key(region['name'])] = code

    return names


def find_code(attributes, regions, names):
    code = village_code(attributes)

    if not code or not code.startswith(RENUMBERED):
        return code if code in regions else None

    villages = names.get((code[:5], number_key(attributes['nama_kec'])), {})
    name = number_key(attributes['nama_kel'])

    return villages.get(name) or villages.get(closest(name, villages))


def read(regions):
    """Return {code: point} and {code: people}."""
    names = by_name(regions)
    rings, people = defaultdict(list), {}

    for path in sorted((RAW / 'dukcapil').glob('*.json')):
        for feature in read_json(path):
            attributes = feature['attributes']
            code = find_code(attributes, regions, names)

            if code:
                rings[code] += feature.get('geometry', {}).get('rings', [])

                # A village with several shapes repeats its total in each of them. In the renumbered province,
                # the totals do not belong to the village that is named next to them.
                if attributes['jumlah_penduduk'] is not None and not code.startswith(RENUMBERED):
                    people[code] = attributes['jumlah_penduduk']

    points = {code: point for code, parts in rings.items() if (point := inner_point(parts))}

    return points, people


def drop_outliers(points):
    """Split the points into the plausible ones and the codes that are drawn in the wrong place."""
    districts = defaultdict(list)

    for code in points:
        districts[parent(code)].append(code)

    wrong = set()

    for codes in districts.values():
        if len(codes) < 3:
            continue

        centre = middle([points[code] for code in codes])
        distances = {code: distance(points[code], centre) for code in codes}
        usual = median(distances.values())
        wrong.update(code for code, far in distances.items() if far > FAR_KM and far > FAR_RATIO * usual)

    return {code: point for code, point in points.items() if code not in wrong}, sorted(wrong)


def centres(points, depth):
    """Return one point per district (depth 2), regency (1) or province (0): the village point nearest to the middle."""
    groups = defaultdict(list)

    for code, point in points.items():
        groups['.'.join(code.split('.')[: depth + 1])].append(point)

    result = {}

    for code, members in groups.items():
        centre = middle(members)
        result[code] = min(members, key=lambda point: distance(point, centre))

    return result
