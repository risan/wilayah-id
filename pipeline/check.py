"""Check data/ on its own, and against the totals that the decree states. Needs only the standard library."""

import csv
import re
import sys
from collections import Counter

from common import DATA, RAW, VILLAGE_TYPES, level, parent, read_json

# The totals in part A of Kepmendagri 300.2.2-2430/2025. Its 17,380 islands include 6 main islands without a code.
TOTALS = {'provinces': 38, 'regencies': 514, 'districts': 7285, 'villages': 83762, 'islands': 17374}
TYPES = {'kabupaten': 416, 'kota': 98, 'kelurahan': 8496, 'desa': 75252, 'desa_adat': 14}
POPULATION = 284973643
AREA = 1890179.784
MINIMUM = {'postal_code': 0.99, 'population': 0.98, 'bps_code': 0.999, 'lat': 0.99}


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
    found = list(problems(tables))

    if (RAW / 'summary.json').exists():
        found += summary_problems(tables, read_json(RAW / 'summary.json'))

    for problem in found[:50]:
        print(problem)

    print(f'{len(found)} problems')

    return bool(found)


if __name__ == '__main__':
    sys.exit(main())
