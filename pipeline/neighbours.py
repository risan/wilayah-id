"""Land neighbours of every province and regency, from the shared borders in data/borders/regencies.json."""

import csv
from collections import defaultdict

from common import DATA, parent, read_json, read_table

BORDERS = DATA / 'borders' / 'regencies.json'


def geometry_arcs(arcs):
    if isinstance(arcs, int):
        yield abs(arcs)
        return

    for item in arcs:
        yield from geometry_arcs(item)


def edges(topology):
    [layer] = topology['objects'].values()
    usage = defaultdict(set)

    for geometry in layer['geometries']:
        code = geometry['properties']['c']

        for arc in geometry_arcs(geometry['arcs']):
            usage[arc].add(code)

    result = set()

    for codes in usage.values():
        ordered = sorted(codes)

        for index, first in enumerate(ordered):
            for second in ordered[index + 1:]:
                result.add((first, second))

    return result


def from_topology(topology, codes):
    codes = set(codes)
    regency_edges = edges(topology)
    province_edges = set()

    for first, second in regency_edges:
        if first not in codes or second not in codes:
            raise RuntimeError(f'Border edge {first}-{second} is not in the region tables')

        province_first, province_second = parent(first), parent(second)

        if province_first != province_second:
            province_edges.add(tuple(sorted((province_first, province_second))))

    neighbours = defaultdict(set)

    for first, second in regency_edges | province_edges:
        neighbours[first].add(second)
        neighbours[second].add(first)

    return [[code, ' '.join(sorted(neighbours[code]))] for code in sorted(codes)]


def rows():
    if not BORDERS.exists():
        raise RuntimeError('data/borders/regencies.json is missing. Run pipeline/borders.py first.')

    codes = [row['code'] for name in ('provinces', 'regencies') for row in read_table(name)]

    return from_topology(read_json(BORDERS), codes)


def main():
    DATA.mkdir(exist_ok=True)

    with open(DATA / 'neighbours.csv', 'w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(['code', 'neighbours'])
        writer.writerows(rows())


if __name__ == '__main__':
    main()
