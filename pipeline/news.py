"""Tell whether a source has something newer than data/. Ends with an error when it does, so that a job sends an email."""

import io
import re
import sys
import time
import urllib.parse

import openpyxl

from fetch import BPS, check_dukcapil, request

# The ministry has no page that a program can ask, but this list of a developer follows its decrees.
DECREES = 'https://raw.githubusercontent.com/cahyadsn/wilayah/master/README.md'
# The decrees that data/ follows. The list has older ones too.
KNOWN_DECREES = {'300.2.2-2138 Tahun 2025', '300.2.2-2430 Tahun 2025'}
BPS_PERIOD = '2025_1'


def new_decrees(text):
    found = {' '.join(name.split()) for name in re.findall(r'\d[\d.]*-\d+\s+Tahun\s+20\d\d', text)}

    if not KNOWN_DECREES & found:
        raise RuntimeError('The list of decrees changed its form')

    return sorted(name for name in found - KNOWN_DECREES if int(name[-4:]) >= 2025)


def later_periods(period, year):
    """The periods of BPS after this one, until the end of the year."""
    periods = [f'{other}_{half}' for other in range(int(period[:4]), year + 1) for half in (1, 2)]

    return periods[periods.index(period) + 1 :]


def bps_rows(period, year):
    query = {'periode_bps': period, 'periode_pum': year, 'view_mode': 'regency_full', 'code': '3277'}
    book = openpyxl.load_workbook(io.BytesIO(request(BPS + urllib.parse.urlencode(query))), read_only=True)

    return sum(1 for sheet in book for _ in sheet.iter_rows(min_row=2))


def main():
    news = [f'Decree {name}' for name in new_decrees(request(DECREES).decode())]

    # A period without data gives an empty table. The one that data/ has must not, or the question is wrong.
    if not bps_rows(BPS_PERIOD, BPS_PERIOD[:4]):
        raise RuntimeError('BPS no longer has the period of data/')

    for period in later_periods(BPS_PERIOD, time.localtime().tm_year):
        if any(bps_rows(period, year) for year in {BPS_PERIOD[:4], period[:4]}):
            news.append(f'BPS codes of {period}')

    check_dukcapil()

    if news:
        sys.exit('Newer than data/: ' + ', '.join(news))

    print('Nothing newer than data/')


if __name__ == '__main__':
    main()
