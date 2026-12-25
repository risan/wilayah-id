"""Read the tables of Kepmendagri 300.2.2-2138/2025 and apply its amendment 300.2.2-2430/2025."""

import bisect
import re
from multiprocessing import Pool

import pymupdf

from common import RAW, level

PDF = RAW / 'decree-2138.pdf'
FIRST_TABLE_PAGE = 18
FIRST_ISLAND_PAGE = 3891

REGION_CODE = re.compile(r'\d\d(\.\d\d){0,2}(\.\d{4})?')
ISLAND_CODE = re.compile(r'\d\d\.\d\d\.4\d{4}')
COORDINATES = re.compile(
    r"(\d+)°\s*(\d+)'\s*([\d.,]+)\"+\s*([US]|LU|LS)\s+(\d+)°\s*(\d+)'\s*([\d.,]+)\"+\s*[TB](.*)$"
)

# The left and right edge of every column, in points.
DETAIL_COLUMNS = [
    ('code', 0, 72), ('name', 72, 216), ('regencies', 216, 246), ('cities', 246, 276), ('district', 276, 378),
    ('kelurahan', 378, 480), ('desa', 480, 582), ('area', 582, 636), ('note', 636, 999),
]
SUMMARY_COLUMNS = [
    ('code', 0, 80), ('name', 80, 234), ('capital', 234, 314), ('regencies', 314, 357), ('cities', 357, 396),
    ('district', 396, 437), ('kelurahan', 437, 481), ('desa', 481, 524), ('area', 524, 591),
    ('population', 591, 654), ('note', 654, 999),
]
ISLAND_COLUMNS = [('code', 0, 102), ('body', 102, 624), ('note', 624, 999)]

# The amendment is a scan. It moves these four islands from Tapanuli Tengah (12.01) to Aceh Singkil (11.10)
# and changes nothing else.
MOVED_ISLANDS = {
    '12.01.40013': '11.10.40081',
    '12.01.40015': '11.10.40082',
    '12.01.40016': '11.10.40083',
    '12.01.40019': '11.10.40084',
}


def page_rows(page, columns):
    rules = set()

    for drawing in page.get_drawings():
        for item in drawing['items']:
            if item[0] == 'l' and abs(item[1].y - item[2].y) < 0.5 and item[2].x - item[1].x > 500:
                rules.add(round(item[1].y, 1))
            elif item[0] == 're' and item[1].width > 500:
                rules.update((round(item[1].y0, 1), round(item[1].y1, 1)))

    rules = sorted(rules)
    rows = {}

    for x0, y0, _, y1, text, *_ in page.get_text('words'):
        middle = (y0 + y1) / 2
        column = next((name for name, left, right in columns if left <= x0 + 1 < right), None)

        if column:
            rows.setdefault(bisect.bisect(rules, middle), {}).setdefault(column, []).append((middle, x0, text))

    return [{column: join_words(words) for column, words in rows[band].items()} for band in sorted(rows)]


def join_words(words):
    lines = []

    for middle, x0, text in sorted(words):
        if lines and abs(lines[-1][0] - middle) < 4:
            lines[-1][1].append((x0, text))
        else:
            lines.append((middle, [(x0, text)]))

    return ' '.join(text for _, line in lines for _, text in sorted(line))


def read_pages(numbers):
    document = pymupdf.open(PDF)
    found = []

    for number in numbers:
        page = document[number - 1]

        if number >= FIRST_ISLAND_PAGE:
            kind, columns, pattern = 'island', ISLAND_COLUMNS, ISLAND_CODE
        elif 'IBUKOTA' in page.get_text():
            kind, columns, pattern = 'summary', SUMMARY_COLUMNS, REGION_CODE
        else:
            kind, columns, pattern = 'detail', DETAIL_COLUMNS, REGION_CODE

        first = True

        for row in page_rows(page, columns):
            if pattern.fullmatch(row.get('code', '')):
                found.append((kind, row))
            elif kind == 'summary' and re.fullmatch(r'[IVXL]+ \d\d', row.get('code', '')):
                found.append((kind, {**row, 'code': row['code'].split()[1]}))
            elif first and kind == 'detail' and set(row) == {'note'}:
                found.append(('continued', row))
                continue
            elif first and ('code' in row or re.fullmatch(r'[\d.]+', ' '.join(row.values()))):
                # The title, the header of the table and the page number.
                continue
            else:
                # A region that moved away. It has no code any more.
                found.append(('other', row))

            first = False

    return found


def numbered(text):
    """Remove the row number in front of a name: '12 Labuhanhaji Barat'."""
    return re.sub(r'^\d+\s+', '', text)


def whole(text):
    digits = re.sub(r'\D', '', text or '')

    return int(digits) if digits else 0


def decimal(text):
    return float(text.replace('.', '').replace(',', '.')) if text else None


def parse_region(code, row):
    if level(code) == 3:
        name = numbered(row.get('kelurahan') or row['desa'])
    elif level(code) == 2:
        name = numbered(row['district'])
    else:
        name = row['name']

    return {'name': name, 'note': row.get('note', ''), 'area': decimal(row.get('area')) if level(code) == 1 else None}


def parse_island(row):
    body = row['body'].replace('º', '°').replace('’', "'").replace('”', '"')
    match = COORDINATES.search(body)

    if not match:
        raise ValueError(f'No coordinates for island {row["code"]}: {body}')

    degrees = [float(part.replace(',', '.')) for part in match.group(1, 2, 3, 5, 6, 7)]
    south = -1 if match[4] in ('S', 'LS') else 1
    rest = match[8].split()
    area = next((float(part) for part in rest if re.fullmatch(r'[\d.]+', part)), None)
    status = next((part for part in rest if part in ('BP', 'TBP')), '')
    note = row.get('note', '')

    for part in rest:
        if part == '(PPKT)':
            note = f'{part} {note}'.strip()
        elif part != status and not re.fullmatch(r'[\d.]+', part):
            raise ValueError(f'Unknown text for island {row["code"]}: {part}')

    return {
        'name': body[: match.start()].strip(),
        'lat': round(south * (degrees[0] + degrees[1] / 60 + degrees[2] / 3600), 6),
        'lng': round(degrees[3] + degrees[4] / 60 + degrees[5] / 3600, 6),
        'area': area,
        'status': status,
        'note': note,
    }


def read():
    """Return the regions, the summary per province and the islands, each keyed by code."""
    count = len(pymupdf.open(PDF))
    chunks = [range(first, min(first + 110, count + 1)) for first in range(FIRST_TABLE_PAGE, count + 1, 110)]

    with Pool(2) as pool:
        rows = [row for part in pool.map(read_pages, chunks, chunksize=1) for row in part]

    return collect(rows)


def collect(rows):
    regions, summary, islands = {}, {}, {}
    last = None

    for kind, row in rows:
        code = row.get('code')

        if kind == 'continued':
            # A note that started at the bottom of the page before.
            if last:
                regions[last]['note'] = f'{regions[last]["note"]} {row["note"]}'.strip()

            continue

        last = code if kind == 'detail' else None

        if kind == 'other':
            continue

        if kind == 'detail':
            regions[code] = parse_region(code, row)
        elif kind == 'island':
            islands[MOVED_ISLANDS.get(code, code)] = parse_island(row)
        else:
            summary[code] = {
                'name': numbered(row['name']) if level(code) else row['name'],
                'capital': row.get('capital', ''),
                'population': whole(row.get('population')),
                'districts': whole(row.get('district')) if level(code) < 2 else 0,
                'kelurahan': whole(row.get('kelurahan')),
                'desa': whole(row.get('desa')),
            }

    return regions, summary, islands
