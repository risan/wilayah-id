"""Compare the region codes of successive decrees, to translate an old code to the current one."""

import re
from collections import defaultdict

from common import RAW, key, level, parent

# The files are named after the year in which they were made, not the year of the decree.
VERSIONS = [
    ('2016', 'Permendagri 56/2015'),
    ('2018', 'Permendagri 137/2017'),
    ('2020', 'Permendagri 72/2019'),
    ('2022', 'Kepmendagri 050-145/2022'),
    ('2023', 'Kepmendagri 100.1.1-6117/2022'),
]
CURRENT = 'Kepmendagri 300.2.2-2138/2025'
ROW = re.compile(
    r"""\(\s*['"](\d\d(?:\.\d\d(?:\.\d\d(?:\.\d{4})?)?)?)['"]\s*,\s*(?:'((?:[^'\\]|\\.|'')*)'|"([^"]*)")\s*\)"""
)


def read_archive(year):
    text = (RAW / 'archive' / f'wilayah_{year}.sql').read_text(encoding='utf-8', errors='replace')

    return {code: re.sub(r"\\'|''", "'", single or double).strip() for code, single, double in ROW.findall(text)}


def compare_key(code, name):
    # Kabupaten Sorong and Kota Sorong are two regions, so keep the type.
    if level(code) == 1:
        name = re.sub(r'^(kab|kota)(\.|upaten)?\s+(adm(\.|inistrasi)\s+)?', r'\1 ', name, flags=re.I)

    return key(name)


def compare(old, new):
    """Yield (change, old code, new code). A moved region has the same name under the same, maybe moved, parent."""
    added = defaultdict(list)

    for code in new.keys() - old.keys():
        added[(level(code), compare_key(code, new[code]))].append(code)

    moved = {}

    for code in sorted(old.keys() - new.keys(), key=lambda code: (level(code), code)):
        candidates = added[(level(code), compare_key(code, old[code]))]
        home = parent(code)

        for above in (home, parent(home)):
            near = [new_code for new_code in candidates if new_code.startswith(moved.get(above, above) + '.')]

            if len(near) == 1:
                break
        else:
            # Only a regency has a name that is unique in the whole country.
            near = candidates if level(code) == 1 else []

        if len(near) == 1:
            moved[code] = near[0]
            candidates.remove(near[0])

    for code in sorted(old.keys() | new.keys()):
        if code in moved:
            yield 'recoded', code, moved[code]
        elif code not in new:
            yield 'removed', code, ''
        elif code not in old:
            if code not in moved.values():
                yield 'added', '', code
        elif compare_key(code, old[code]) != compare_key(code, new[code]):
            yield 'renamed', code, code


def changes(current):
    versions = [(decree, read_archive(year)) for year, decree in VERSIONS] + [(CURRENT, current)]

    for (_, old), (decree, new) in zip(versions, versions[1:]):
        for change, old_code, new_code in compare(old, new):
            yield [decree, change, old_code, old.get(old_code, ''), new_code, new.get(new_code, '')]
