"""Tell whether there is a newer decree than data/ follows. Ends with an error when there is, so that a job sends an email."""

import re
import sys
import urllib.request

# The ministry has no page that a program can ask, but this list of a developer follows its decrees.
DECREES = 'https://raw.githubusercontent.com/cahyadsn/wilayah/master/README.md'
# The decrees that data/ follows. The list has older ones too.
KNOWN = {'300.2.2-2138 Tahun 2025', '300.2.2-2430 Tahun 2025'}


def new_decrees(text):
    found = {' '.join(name.split()) for name in re.findall(r'\d[\d.]*-\d+\s+Tahun\s+20\d\d', text)}

    if not KNOWN & found:
        raise RuntimeError('The list of decrees changed its form')

    return sorted(name for name in found - KNOWN if int(name[-4:]) >= 2025)


if __name__ == '__main__':
    with urllib.request.urlopen(DECREES, timeout=60) as response:
        decrees = new_decrees(response.read().decode())

    if decrees:
        sys.exit('Newer than data/: ' + ', '.join(decrees))

    print('Nothing newer than data/')
