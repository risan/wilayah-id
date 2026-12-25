"""Build data/ from the files in raw/."""

import csv
from collections import defaultdict

import openpyxl

import decree
import history
import points
import postal
from common import DATA, RAW, VILLAGE_TYPES, level, parent, write_json
from names import island_area, repair

TIMEZONES = {
    'Asia/Jakarta': '11 12 13 14 15 16 17 18 19 21 31 32 33 34 35 36 61 62',
    'Asia/Makassar': '51 52 53 63 64 65 71 72 73 74 75 76',
    'Asia/Jayapura': '81 82 91 92 93 94 95 96',
}
TIMEZONE = {code: zone for zone, codes in TIMEZONES.items() for code in codes.split()}
STATUS = {'BP': 'yes', 'TBP': 'no', '': ''}


def write_csv(name, header, rows):
    DATA.mkdir(exist_ok=True)

    with open(DATA / name, 'w', encoding='utf-8', newline='') as file:
        writer = csv.writer(file, lineterminator='\n')
        writer.writerow(header)
        writer.writerows(rows)


def read_bps():
    """Return {decree code: BPS code}. Several BPS codes for one region are joined with a space."""
    found = defaultdict(set)

    for path in sorted((RAW / 'bps').glob('*.xlsx')):
        for sheet in openpyxl.load_workbook(path, read_only=True):
            for _, bps, _, code, *_ in sheet.iter_rows(min_row=2, values_only=True):
                if code:
                    # A region that BPS did not map yet has the code 0.
                    found[str(code)].add(str(bps))

    found.pop('0', None)

    return {code: ' '.join(sorted(codes)) for code, codes in found.items()}


def regency_type(name):
    return 'kota' if name.startswith('Kota ') else 'kabupaten'


def main():
    regions, summary, islands = decree.read()
    corrections = []

    for code, region in regions.items():
        name = repair(code, region['name'])

        if name != region['name']:
            corrections.append([code, 'name', region['name'], name])
            region['name'] = name

    for code, island in islands.items():
        name, area = repair(code, island['name']), island_area(island['area'])

        if name != island['name']:
            corrections.append([code, 'name', island['name'], name])

        if area != island['area']:
            corrections.append([code, 'area_km2', island['area'], area])

        island['name'], island['area'] = name, area

    postal_codes = postal.match(regions, postal.read_rows())
    bps = read_bps()
    all_points, people = points.read(regions)
    good_points, wrong_points = points.drop_outliers(all_points)
    centre = {depth: points.centres(good_points, depth) for depth in (0, 1, 2)}
    empty = ('', '')

    # BPS uses the first four digits of a district code for its regency.
    bps_regency = {parent(code): value[:4] for code, value in bps.items() if level(code) == 2}
    bps_province = {parent(code): value[:2] for code, value in bps_regency.items()}
    children = defaultdict(int)

    for code in regions:
        if level(code):
            children[parent(code)] += 1

    ordered = sorted(regions)
    codes = {depth: [code for code in ordered if level(code) == depth] for depth in range(4)}

    write_csv(
        'provinces.csv',
        ['code', 'name', 'capital', 'timezone', 'area_km2', 'population', 'bps_code', 'lat', 'lng'],
        [
            [
                code, regions[code]['name'], summary[code]['capital'], TIMEZONE[code],
                round(sum(regions[child]['area'] for child in codes[1] if parent(child) == code), 3),
                summary[code]['population'], bps_province[code], *centre[0].get(code, empty),
            ]
            for code in codes[0]
        ],
    )
    write_csv(
        'regencies.csv',
        ['code', 'province_code', 'name', 'type', 'capital', 'area_km2', 'population', 'bps_code', 'lat', 'lng'],
        [
            [
                code, parent(code), regions[code]['name'], regency_type(regions[code]['name']),
                summary[code]['capital'], regions[code]['area'], summary[code]['population'],
                bps_regency.get(code, ''), *centre[1].get(code, empty),
            ]
            for code in codes[1]
        ],
    )
    write_csv(
        'districts.csv',
        ['code', 'regency_code', 'name', 'villages', 'bps_code', 'lat', 'lng'],
        [
            [code, parent(code), regions[code]['name'], children[code], bps.get(code, ''), *centre[2].get(code, empty)]
            for code in codes[2]
        ],
    )
    write_csv(
        'villages.csv',
        ['code', 'district_code', 'name', 'type', 'postal_code', 'postal_match', 'population', 'bps_code', 'lat', 'lng'],
        [
            [
                code, parent(code), regions[code]['name'], VILLAGE_TYPES[code[9]], *postal_codes.get(code, empty),
                people.get(code, ''), bps.get(code, ''), *good_points.get(code, empty),
            ]
            for code in codes[3]
        ],
    )
    write_csv(
        'islands.csv',
        ['code', 'name', 'lat', 'lng', 'area_km2', 'inhabited', 'outermost', 'note'],
        [
            [
                code, island['name'], island['lat'], island['lng'],
                '' if island['area'] is None else island['area'], STATUS[island['status']],
                'yes' if 'PPKT' in island['note'] else '', island['note'],
            ]
            for code, island in sorted(islands.items())
        ],
    )
    write_csv('notes.csv', ['code', 'note'], [[code, regions[code]['note']] for code in ordered if regions[code]['note']])
    write_csv('corrections.csv', ['code', 'field', 'decree', 'corrected'], sorted(corrections))
    write_csv(
        'code-changes.csv',
        ['decree', 'change', 'old_code', 'old_name', 'new_code', 'new_name'],
        history.changes({code: region['name'] for code, region in regions.items()}),
    )
    # Not published. The counts of the decree are the checksum for check.py.
    write_json(RAW / 'summary.json', summary)
    print(f'{len(codes[3])} villages, {len(people)} with people, {len(postal_codes)} postal codes, {len(good_points)} points, wrong place: {len(wrong_points)}')


if __name__ == '__main__':
    main()
