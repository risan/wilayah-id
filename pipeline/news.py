"""Tell whether there is a newer decree than data/ follows. Ends with an error when there is, so that a job sends an email."""

import sys
import urllib.request

# The ministry has no page that a program can ask, but this list of a developer follows its decrees.
LIST = 'https://raw.githubusercontent.com/cahyadsn/wilayah/master/README.md'
# The line of the list about its current data names the decree of that data.
CURRENT = '**db/wilayah.sql**'
DECREE = '300.2.2-2430 Tahun 2025'


def find_news(text):
    """The line about the current data when it names another decree than data/ follows, or else None."""
    line = next((line for line in text.splitlines() if CURRENT in line), 'The list no longer names its current data')

    return None if DECREE in line else line


if __name__ == '__main__':
    with urllib.request.urlopen(LIST, timeout=60) as response:
        news = find_news(response.read().decode())

    if news:
        sys.exit(f'Not {DECREE}, which data/ follows: {news}')

    print('Nothing newer than data/')
