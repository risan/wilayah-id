"""Check data/ on its own, and against the totals that the decree states."""

import re
import sys
from collections import Counter, defaultdict

from common import RAW, ROOT, VILLAGE_TYPES, level, parent, read_json, read_table
from points import distance

# The totals in part A of Kepmendagri 300.2.2-2430/2025. Its 17,380 islands include 6 main islands without a code.
TOTALS = {'provinces': 38, 'regencies': 514, 'districts': 7285, 'villages': 83762, 'islands': 17374}
TYPES = {'kabupaten': 416, 'kota': 98, 'kelurahan': 8496, 'desa': 75252, 'desa_adat': 14}
POPULATION = 284973643
AREA = 1890179.784
# These files have no total in the decree. A rebuild with fewer rows has lost something.
LEAST = {'notes': 30000, 'corrections': 90, 'code-changes': 12000}
ISLAND_GROUPS = {'sumatera', 'jawa', 'nusa_tenggara', 'kalimantan', 'sulawesi', 'maluku', 'papua'}
GROUP_BY_DIGIT = {'1': 'sumatera', '2': 'sumatera', '3': 'jawa', '5': 'nusa_tenggara', '6': 'kalimantan', '7': 'sulawesi', '8': 'maluku', '9': 'papua'}
WAGE_KINDS = {'ump', 'umk'}
NEW_TABLES = ('links', 'stats', 'neighbours')
MINIMUM = {'postal_code': 0.99, 'population': 0.98, 'bps_code': 0.999, 'lat': 0.99}

# A small island can be far from the villages of its regency. Only this one is farther than FAR_ISLAND_KM.
FAR_ISLAND_KM = 300
REMOTE_ISLANDS = {'81.03.40086'}

# BPS puts at least half of the villages of these districts in another district than the decree.
OTHER_BPS_DISTRICT = {'81.01.09', '94.03.04', '94.03.06', '94.03.18', '94.03.21'}


def problems(tables):
    regions = {row['code']: row for name in ('provinces', 'regencies', 'districts', 'villages') for row in tables[name]}

    for name, total in TOTALS.items():
        rows = tables[name]
        codes = [row['code'] for row in rows]

        if len(rows) != total:
            yield f'{name}: {len(rows)} rows, expected {total}'

        if len(set(codes)) != len(codes):
            yield f'{name}: a code is used twice'

        if codes != sorted(codes):
            yield f'{name}: not sorted by code'

        for row in rows:
            code = row['code']
            shape = r'\d\d\.\d\d\.4\d{4}' if name == 'islands' else r'\d\d(\.\d\d){0,2}|\d\d\.\d\d\.\d\d\.[123]\d{3}'

            if not re.fullmatch(shape, code):
                yield f'{name}: bad code {code}'

            if not row['name'] or row['name'] != ' '.join(row['name'].split()) or re.search('["’*]', row['name']):
                yield f'{name}: bad name {code} {row["name"]!r}'

            if name != 'islands' and level(code) and parent(code) not in regions:
                yield f'{name}: {code} has no parent'

            if row['lat'] and not (-11.2 < float(row['lat']) < 6.3 and 94.9 < float(row['lng']) < 141.1):
                yield f'{name}: {code} is outside Indonesia'

    types = Counter(row['type'] for name in ('regencies', 'villages') for row in tables[name])

    if types != TYPES:
        yield f'types: {dict(types)}'

    for row in tables['villages']:
        if row['type'] != VILLAGE_TYPES[row['code'][9]]:
            yield f'villages: {row["code"]} has the type {row["type"]}'

        if row['postal_code'] and not re.fullmatch(r'[1-9]\d{4}', row['postal_code']):
            yield f'villages: {row["code"]} has the postal code {row["postal_code"]}'

        if bool(row['postal_code']) != bool(row['postal_match']):
            yield f'villages: {row["code"]} has a postal code without its match, or the reverse'

    for column, share in MINIMUM.items():
        filled = sum(bool(row[column]) for row in tables['villages']) / len(tables['villages'])

        if filled < share:
            yield f'villages: {column} is filled for {filled:.2%}, expected {share:.2%}'

    for name in ('provinces', 'regencies'):
        people = sum(int(row['population']) for row in tables[name])
        area = sum(float(row['area_km2']) for row in tables[name])

        if people != POPULATION or abs(area - AREA) > 0.01:
            yield f'{name}: {people} people on {area:.3f} km2'

    # Both come from the registry of December 2024, so the villages can never have more people than their regency.
    people = Counter()

    for row in tables['villages']:
        people[row['code'][:5]] += int(row['population'] or 0)

    for row in tables['regencies']:
        if people[row['code']] > int(row['population']):
            yield f'regencies: the villages of {row["code"]} have {people[row["code"]]} people, the decree says {row["population"]}'


def bps_problems(tables):
    for name in ('provinces', 'regencies', 'districts'):
        for row in tables[name]:
            if not row['bps_code']:
                yield f'{name}: {row["code"]} has no BPS code'

    districts = {row['code']: row['bps_code'].split() for row in tables['districts']}
    total, empty, elsewhere = Counter(), Counter(), Counter()

    for row in tables['villages']:
        code = row['district_code']
        total.update((code, code[:5]))

        if not row['bps_code']:
            empty[code[:5]] += 1
        elif not any(bps[:7] in districts[code] for bps in row['bps_code'].split()):
            elsewhere[code] += 1

    for code, count in empty.items():
        if count > 0.1 * total[code]:
            yield f'villages: {count} of {total[code]} in {code} have no BPS code'

    for code, count in elsewhere.items():
        if count >= 0.5 * total[code] and code not in OTHER_BPS_DISTRICT:
            yield f'villages: {count} of {total[code]} in {code} have a BPS code of another district'


def island_problems(tables):
    villages = defaultdict(list)

    for row in tables['villages']:
        if row['lat']:
            point = (float(row['lat']), float(row['lng']))
            villages[row['code'][:5]].append(point)
            # Islands with a code like 35.00.40001 belong to a province only.
            villages[f'{row["code"][:2]}.00'].append(point)

    for row in tables['islands']:
        if row['lat'] and row['code'] not in REMOTE_ISLANDS:
            island = (float(row['lat']), float(row['lng']))

            if all(distance(island, point) > FAR_ISLAND_KM for point in villages[row['code'][:5]]):
                yield f'islands: {row["code"]} is more than {FAR_ISLAND_KM} km from its regency'


def summary_problems(tables, summary):
    """Compare the number of villages in every district, regency and province with the number in the decree."""
    counted = Counter()

    for row in tables['villages']:
        kind = 'kelurahan' if row['type'] == 'kelurahan' else 'desa'
        parts = row['code'].split('.')

        for depth in (1, 2, 3):
            counted[('.'.join(parts[:depth]), kind)] += 1

    for code, stated in summary.items():
        for kind in ('kelurahan', 'desa'):
            if counted[(code, kind)] != stated[kind]:
                yield f'{code}: {counted[(code, kind)]} {kind}, the decree says {stated[kind]}'


def region_codes(tables):
    return sorted(row['code'] for name in ('provinces', 'regencies') for row in tables[name])


def province_meta_problems(tables):
    abbreviations, isos = set(), set()

    for row in tables['provinces']:
        code = row['code']
        abbreviation = row.get('abbreviation', '')
        iso = row.get('iso_3166_2', '')
        group = row.get('island_group', '')

        if not abbreviation or abbreviation != ' '.join(abbreviation.split()):
            yield f'provinces: {code} has a bad abbreviation {abbreviation!r}'

        if abbreviation in abbreviations:
            yield f'provinces: abbreviation {abbreviation!r} is used twice'

        abbreviations.add(abbreviation)

        if not re.fullmatch(r'ID-[A-Z]{2}', iso):
            yield f'provinces: {code} has a bad ISO code {iso!r}'

        if iso in isos:
            yield f'provinces: ISO code {iso!r} is used twice'

        isos.add(iso)

        if group not in ISLAND_GROUPS:
            yield f'provinces: {code} has a bad island group {group!r}'
        elif group != GROUP_BY_DIGIT.get(code[0]):
            yield f'provinces: {code} is in {group}, not {GROUP_BY_DIGIT.get(code[0])}'


def link_problems(tables, logos=None):
    expected = region_codes(tables)
    rows = tables['links']
    codes = [row['code'] for row in rows]

    if codes != expected:
        yield f'links: {len(codes)} rows, expected {len(expected)} in code order'

    for row in rows:
        code = row['code']

        if not row['wikipedia'].startswith('https://id.wikipedia.org/wiki/'):
            yield f'links: {code} has a bad Wikipedia link {row["wikipedia"]!r}'

        if not row['wikidata'].startswith('https://www.wikidata.org/wiki/Q'):
            yield f'links: {code} has a bad Wikidata link {row["wikidata"]!r}'

        if row['logo'] != f'/logos/{code}.png':
            yield f'links: {code} has a bad logo path {row["logo"]!r}'

        if logos is not None and not all((logos / f'{code}.{ext}').is_file() for ext in ('png', 'webp')):
            yield f'links: {code} has no logo file'


def stats_problems(tables):
    expected = region_codes(tables)
    rows = tables['stats']
    codes = [row['code'] for row in rows]

    if codes != expected:
        yield f'stats: {len(codes)} rows, expected {len(expected)} in code order'

    for row in rows:
        code = row['code']

        if not re.fullmatch(r'[1-9]\d*', row['wage_2026']):
            yield f'stats: {code} has a bad wage {row["wage_2026"]!r}'

        if row['wage_kind'] not in WAGE_KINDS:
            yield f'stats: {code} has a bad wage kind {row["wage_kind"]!r}'

        if level(code) == 0 and row['wage_kind'] != 'ump':
            yield f'stats: province {code} has wage kind {row["wage_kind"]!r}'

        for column in ('hdi_2025', 'poverty_2026'):
            value = row[column]

            if not re.fullmatch(r'\d+\.\d{2}', value) or not 0 <= float(value) <= 100:
                yield f'stats: {code} has a bad {column} {value!r}'


def neighbour_problems(tables):
    expected = region_codes(tables)
    rows = tables['neighbours']
    codes = [row['code'] for row in rows]

    if codes != expected:
        yield f'neighbours: {len(codes)} rows, expected {len(expected)} in code order'

    known = set(expected)
    adjacency = {}

    for row in rows:
        code = row['code']
        values = row['neighbours'].split()

        if values != sorted(set(values)):
            yield f'neighbours: {code} is not sorted or has duplicates'

        if code in values:
            yield f'neighbours: {code} lists itself'

        for value in values:
            if value not in known:
                yield f'neighbours: {code} lists unknown code {value}'

        adjacency[code] = set(values)

    for code, values in adjacency.items():
        for other in values:
            if code not in adjacency.get(other, set()):
                yield f'neighbours: {code} lists {other} but not the reverse'


def main():
    tables = {name: read_table(name) for name in (*TOTALS, *NEW_TABLES)}
    found = [
        *problems(tables),
        *bps_problems(tables),
        *island_problems(tables),
        *province_meta_problems(tables),
        *link_problems(tables, ROOT / 'public' / 'logos'),
        *stats_problems(tables),
        *neighbour_problems(tables),
    ]

    for name, least in LEAST.items():
        if (count := len(read_table(name))) < least:
            found.append(f'{name}: {count} rows, expected at least {least}')

    if (RAW / 'summary.json').exists():
        found += summary_problems(tables, read_json(RAW / 'summary.json'))
    else:
        print('The counts per district are not compared with the decree: run build.py first')

    for problem in found[:50]:
        print(problem)

    print(f'{len(found)} problems')

    return bool(found)


if __name__ == '__main__':
    sys.exit(main())
