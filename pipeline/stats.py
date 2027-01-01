"""Minimum wage, HDI and poverty for every province and regency."""

import csv
import html
import re
from collections import defaultdict
from decimal import Decimal, ROUND_HALF_UP

import pymupdf

from common import RAW, ROOT

PROVINCE_POVERTY = ROOT / 'pipeline' / 'province-poverty-2026.csv'
IPM_PDF = RAW / 'ipm-2025.pdf'
POVERTY_P0 = RAW / 'poverty_p0.csv'
WAGES = RAW / 'wages'

WAGE_SLUGS = {
    '11': 'aceh',
    '12': 'sumatera-utara',
    '13': 'sumatera-barat',
    '14': 'riau',
    '15': 'jambi',
    '16': 'sumatera-selatan',
    '17': 'bengkulu',
    '18': 'lampung',
    '19': 'bangka-belitung',
    '21': 'kepulauan-riau',
    '31': 'dki-jakarta',
    '32': 'jawa-barat',
    '33': 'jawa-tengah',
    '34': 'di-yogyakarta',
    '35': 'jawa-timur',
    '36': 'banten',
    '51': 'bali',
    '52': 'nusa-tenggara-barat',
    '53': 'nusa-tenggara-timur',
    '61': 'kalimantan-barat',
    '62': 'kalimantan-tengah',
    '63': 'kalimantan-selatan',
    '64': 'kalimantan-timur',
    '65': 'kalimantan-utara',
    '71': 'sulawesi-utara',
    '72': 'sulawesi-tengah',
    '73': 'sulawesi-selatan',
    '74': 'sulawesi-tenggara',
    '75': 'gorontalo',
    '76': 'sulawesi-barat',
    '81': 'maluku',
    '82': 'maluku-utara',
    '91': 'papua',
    '92': 'papua-barat',
    '93': 'papua-selatan',
    '94': 'papua-tengah',
    '95': 'papua-pegunungan',
    '96': 'papua-barat-daya',
}

NUMBER = re.compile(r'^\d+(?:[.,]\d+)?$')
PROVINCE_ALIASES = {
    'dkijakarta': '31',
    'diyogyakarta': '34',
    'daerahkhususibukotajakarta': '31',
    'daerahistimewayogyakarta': '34',
}
REGENCY_ALIASES = {
    '12': {'tobasamosir': '12.12'},
    '71': {'siautagulandangbiaro': '71.09'},
    '73': {'kotamakasar': '73.71'},
    '81': {'malukutenggarabarat': '81.03'},
}


def normalise(name):
    return re.sub(r'[^a-z0-9]', '', name.lower())


def short_name(name):
    return re.sub(r'^(Kabupaten|Kota)( Administrasi)?\s+', '', name)


def province_codes(provinces):
    codes = {normalise(row['name']): row['code'] for row in provinces}
    codes.update(PROVINCE_ALIASES)
    return codes


def regency_maps(regencies):
    full = defaultdict(dict)
    short = defaultdict(lambda: defaultdict(set))

    for row in regencies:
        province = row['province_code']
        full[province][normalise(row['name'])] = row['code']
        short[province][normalise(short_name(row['name']))].add(row['code'])

    return full, short


def match_regency(province, name, regencies, full, short):
    aliases = REGENCY_ALIASES.get(province, {})
    key = normalise(name)

    if key in aliases:
        return aliases[key]

    if key in full[province]:
        return full[province][key]

    candidates = short[province].get(key, set())

    if not candidates:
        stripped = re.sub(r'^(Kota|Kabupaten)\s+', '', name)
        candidates = short[province].get(normalise(stripped), set())

    if len(candidates) > 1:
        is_city = name.startswith('Kota ')
        matching = {
            code for code in candidates
            if next(row for row in regencies if row['code'] == code)['type'] == ('kota' if is_city else 'kabupaten')
        }

        if len(matching) == 1:
            return next(iter(matching))

    if len(candidates) == 1:
        return next(iter(candidates))

    return None


def parse_number(text):
    return float(text.replace(',', '.'))


def read_ipm_rows(path):
    document = pymupdf.open(path)
    rows = []

    for page in range(194, 211):
        lines = [line.strip() for line in document[page].get_text().splitlines() if line.strip()]
        index = 0

        while index < len(lines):
            if (
                index + 6 < len(lines)
                and not NUMBER.match(lines[index])
                and all(NUMBER.match(lines[index + offset]) for offset in range(1, 7))
            ):
                name = lines[index]
                values = lines[index + 1:index + 7]

                if name not in ('Provinsi/Kabupaten/Kota', 'Lampiran') and not name.startswith('Lampiran') and not name.isdigit():
                    rows.append((page, name, values))

                index += 7
            else:
                index += 1

    return rows


def ipm_values(path, provinces, regencies):
    rows = read_ipm_rows(path)
    province_map = province_codes(provinces)
    full, short = regency_maps(regencies)
    province_ipm = {}
    regency_ipm = {}
    current = None

    for page, name, values in rows:
        value = parse_number(values[4])

        if page == 194:
            if name == 'INDONESIA':
                continue

            code = province_map.get(normalise(name))

            if not code:
                raise RuntimeError(f'No province for IPM row {name!r}')

            province_ipm[code] = value
            continue

        if name.isupper():
            if name == 'INDONESIA':
                continue

            current = province_map.get(normalise(name))

            if not current:
                raise RuntimeError(f'No province for IPM header {name!r}')

            continue

        code = match_regency(current, name, regencies, full, short)

        if not code:
            raise RuntimeError(f'No regency for IPM row {current} {name!r}')

        regency_ipm[code] = value

    return province_ipm, regency_ipm


def district_poverty(path, regencies):
    with open(path, encoding='utf-8', newline='') as file:
        values = {row['districtID']: parse_number(row['p0_2026']) for row in csv.DictReader(file)}

    result = {}

    for row in regencies:
        code = row['bps_code'].split()[0]
        value = values.get(code)

        if value is None:
            raise RuntimeError(f'No poverty value for {row["code"]} (BPS {code})')

        result[row['code']] = value

    return result


def province_poverty(path):
    with open(path, encoding='utf-8', newline='') as file:
        return {row['code']: parse_number(row['poverty_2026']) for row in csv.DictReader(file)}


def rupiah(text):
    cleaned = re.sub(r'[^0-9,]', '', text).replace(',', '.')
    return int(Decimal(cleaned).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def parse_wages(path, provinces, regencies):
    text = path.read_text(encoding='utf-8')
    match = re.search(r'<span class="hero-lbl">UMP 2026</span>\s*<span class="hero-v"><data value="([0-9.]+)">', text)

    if not match:
        raise RuntimeError(f'No UMP 2026 in {path}')

    ump = int(Decimal(match.group(1)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))
    full, short = regency_maps(regencies)
    province = path.stem
    umk = {}

    for table in re.findall(r'<table.*?</table>', text, re.S):
        if 'UMK 2026' not in table or 'Kabupaten/kota' not in table:
            continue

        for row in re.findall(r'<tr[^>]*>.*?</tr>', table, re.S):
            cells = [
                html.unescape(re.sub(r'<[^>]+>', '', cell)).strip()
                for cell in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>', row, re.S)
            ]

            if len(cells) < 2 or cells[0] == 'Kabupaten/kota' or 'Rp' not in cells[1]:
                continue

            code = match_regency(province, cells[0], regencies, full, short)

            if not code:
                raise RuntimeError(f'No regency for UMK row {province} {cells[0]!r}')

            umk[code] = rupiah(cells[1])

        break

    return ump, umk


def wages(provinces, regencies):
    result = {}
    regencies_by_province = defaultdict(list)

    for row in regencies:
        regencies_by_province[row['province_code']].append(row)

    for province in provinces:
        code = province['code']
        path = WAGES / f'{code}.html'

        if not path.exists():
            raise RuntimeError(f'No wage page for {code}. Run pipeline/fetch.py first.')

        ump, umk = parse_wages(path, provinces, regencies_by_province[code])
        result[code] = (ump, 'ump')

        for regency in regencies_by_province[code]:
            if regency['code'] in umk:
                result[regency['code']] = (umk[regency['code']], 'umk')
            else:
                result[regency['code']] = (ump, 'ump')

    return result


def rows(provinces, regencies):
    hdi_province, hdi_regency = ipm_values(IPM_PDF, provinces, regencies)
    poverty = province_poverty(PROVINCE_POVERTY)
    poverty.update(district_poverty(POVERTY_P0, regencies))
    wage = wages(provinces, regencies)
    result = []

    for code in sorted([row['code'] for row in provinces] + [row['code'] for row in regencies]):
        if code not in wage or code not in hdi_province | hdi_regency or code not in poverty:
            raise RuntimeError(f'Missing statistics for {code}')

        hdi = hdi_province.get(code, hdi_regency.get(code))
        result.append([
            code,
            wage[code][0],
            wage[code][1],
            f'{hdi:.2f}',
            f'{poverty[code]:.2f}',
        ])

    return result
