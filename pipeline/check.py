"""Check data/ on its own, and against the totals that the decree states."""

import csv
import re
import sys
from collections import Counter, defaultdict

from common import DATA, RAW, VILLAGE_TYPES, level, parent, read_json
from points import distance

# The totals in part A of Kepmendagri 300.2.2-2430/2025. Its 17,380 islands include 6 main islands without a code.
TOTALS = {'provinces': 38, 'regencies': 514, 'districts': 7285, 'villages': 83762, 'islands': 17374}
TYPES = {'kabupaten': 416, 'kota': 98, 'kelurahan': 8496, 'desa': 75252, 'desa_adat': 14}
POPULATION = 284973643
AREA = 1890179.784
# These files have no total in the decree. A rebuild with fewer rows has lost something.
LEAST = {'notes': 30000, 'corrections': 90, 'code-changes': 12000}
MINIMUM = {'postal_code': 0.99, 'population': 0.98, 'bps_code': 0.999, 'lat': 0.99}

# A small island can be far from the villages of its regency. Only this one is farther than FAR_ISLAND_KM.
FAR_ISLAND_KM = 300
REMOTE_ISLANDS = {'81.03.40086'}

# BPS puts at least half of the villages of these districts in another district than the decree.
OTHER_BPS_DISTRICT = {'81.01.09', '94.03.04', '94.03.06', '94.03.18', '94.03.21'}


def load(name):
    with open(DATA / f'{name}.csv', encoding='utf-8', newline='') as file:
        return list(csv.DictReader(file))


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


def main():
    tables = {name: load(name) for name in TOTALS}
    found = [*problems(tables), *bps_problems(tables), *island_problems(tables)]

    for name, least in LEAST.items():
        if (count := len(load(name))) < least:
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
