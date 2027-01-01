"""Download every source into raw/. Files that are already there are kept, so an interrupted run can continue."""

import html
import io
import json
import re
import threading
import time
import urllib.parse
from concurrent.futures import ThreadPoolExecutor

import openpyxl
from curl_cffi import requests as browser_requests

from common import RAW, save, write_json

# The sites that refuse GitHub and plain scripts check the TLS and HTTP/2 fingerprint, so each worker
# keeps one browser-like session with its cookies. Row-independent downloads can share it safely.
_SESSIONS = threading.local()
DECREE = (
    'https://upload.wikimedia.org/wikipedia/commons/5/51/'
    'Keputusan_Menteri_Dalam_Negeri_Nomor_300.2.2-2138_Tahun_2025.pdf'
)
POS = 'https://kodepos.posindonesia.co.id/CariKodepos'
BPS = 'https://sig.bps.go.id/api/v1/kode-relasi/download/xlsx?'
DUKCAPIL = 'https://gis.dukcapil.kemendagri.go.id/arcgis/rest/services/AGR_VISUAL_KEL_FIX/MapServer/0/query'
ARCHIVE = 'https://raw.githubusercontent.com/cahyadsn/wilayah/6d4cd58/db/archive/'

DUKCAPIL_LAST = 1419313
DUKCAPIL_PAGE = 5000
DUKCAPIL_IDS = range(1335825, DUKCAPIL_LAST + 1, DUKCAPIL_PAGE)
DUKCAPIL_FIELDS = 'objectid,no_prop,no_kab,no_kec,no_kel,nama_kec,nama_kel,jumlah_penduduk'


def _session():
    if not hasattr(_SESSIONS, 'client'):
        client = browser_requests.Session(impersonate='chrome')
        client.headers['Accept-Language'] = 'id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7'
        _SESSIONS.client = client

    return _SESSIONS.client


def request(url, data=None, timeout=60, tries=4):
    for attempt in range(tries):
        try:
            if data is None:
                response = _session().get(url, timeout=timeout)
            else:
                response = _session().post(url, data=data, timeout=timeout)

            response.raise_for_status()
            return response.content
        # A download that stops halfway is an OSError too.
        except OSError:
            if attempt == tries - 1:
                raise

            time.sleep(3 * (attempt + 1))


def cell_rows(page):
    for row in re.findall(r'<tr[^>]*>(.*?)</tr>', page, re.S):
        cells = [html.unescape(re.sub('<[^>]+>', '', cell)).strip() for cell in re.findall(r'<td[^>]*>(.*?)</td>', row, re.S)]

        if len(cells) == 6:
            yield cells[1:]


def fetch_postal(prefix):
    path = RAW / 'pos' / f'{prefix}.json'

    if path.exists():
        return

    page = request(POS, {'kodepos': prefix}).decode('utf-8', 'replace')
    # The search also finds the two digits inside a code. build.py removes the repeated rows.
    rows = list(cell_rows(page))

    # The end of the page is missing when the connection stopped.
    if not rows or '</html>' not in page:
        raise RuntimeError(f'Pos Indonesia returned no complete table for {prefix}')

    write_json(path, rows)


def fetch_bps(code):
    path = RAW / 'bps' / f'{code}.xlsx'

    if not path.exists():
        query = {'periode_bps': '2025_1', 'periode_pum': '2025', 'view_mode': 'regency_full', 'code': code}
        content = request(BPS + urllib.parse.urlencode(query))

        for sheet in openpyxl.load_workbook(io.BytesIO(content), read_only=True):
            codes = [str(row[1]) for row in sheet.iter_rows(min_row=2, values_only=True)]

            if not codes or not all(found.startswith(code) for found in codes):
                raise RuntimeError(f'BPS gave a wrong or empty table for {code}')

        save(path, content)


def fetch_dukcapil(folder, first, geometry):
    path = RAW / folder / f'{first}.json'

    if path.exists():
        return

    # The server scans the whole table for every query (about 40 seconds), so ask for few and large pages.
    result = json.loads(
        request(
            DUKCAPIL,
            {
                'where': f'objectid between {first} and {first + DUKCAPIL_PAGE - 1}',
                'outFields': DUKCAPIL_FIELDS,
                'returnGeometry': 'true',
                'outSR': 4326,
                'f': 'json',
                **geometry,
            },
            timeout=600,
        )
    )

    # The ids have no gaps.
    expected = min(DUKCAPIL_PAGE, DUKCAPIL_LAST - first + 1)

    if len(result.get('features', [])) != expected:
        raise RuntimeError(f'Dukcapil page {first} is not complete')

    write_json(path, result['features'])


def check_dukcapil():
    """The ids are written above, so other rows at the source would be missed without a message."""
    result = json.loads(request(DUKCAPIL, {'where': '1=1', 'returnIdsOnly': 'true', 'f': 'json'}, timeout=600))
    ids = sorted(result.get('objectIds') or [])

    if ids != list(range(DUKCAPIL_IDS.start, DUKCAPIL_LAST + 1)):
        raise RuntimeError(
            f'Dukcapil has {len(ids)} villages with other ids: change DUKCAPIL_IDS, '
            'and remove raw/dukcapil and raw/borders'
        )


def fetch_villages(first):
    """The people of the villages, with a rough shape that is enough to find a point inside."""
    fetch_dukcapil('dukcapil', first, {'maxAllowableOffset': '0.002', 'geometryPrecision': 5})


def fetch_borders(first):
    """The complete shapes. A simplified one no longer has the same border as its neighbour."""
    fetch_dukcapil('borders', first, {'geometryPrecision': 7})


def run(task, items, workers):
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(task, items))


def main():
    kept = [path.stat().st_mtime for path in RAW.glob('*/*')]

    if kept:
        oldest = time.strftime('%d %B %Y', time.localtime(min(kept)))
        print(f'Keeping {len(kept)} files in raw/, the oldest from {oldest}. Remove raw/ to get new data.')

    decree = RAW / 'decree-2138.pdf'

    if not decree.exists():
        content = request(DECREE, timeout=300)

        if not content.startswith(b'%PDF') or b'%%EOF' not in content[-1024:]:
            raise RuntimeError('The decree is not a complete PDF')

        save(decree, content)

    for year in (2016, 2018, 2020, 2022, 2023):
        path = RAW / 'archive' / f'wilayah_{year}.sql'

        if not path.exists():
            save(path, request(f'{ARCHIVE}wilayah_{year}.sql'))

    run(fetch_postal, range(10, 100), 2)
    run(fetch_bps, (RAW.parent / 'pipeline' / 'bps-regencies.txt').read_text().split(), 3)
    check_dukcapil()
    run(fetch_villages, DUKCAPIL_IDS, 3)
    run(fetch_borders, DUKCAPIL_IDS, 3)


if __name__ == '__main__':
    main()
