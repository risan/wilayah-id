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

    regions = {code: re.sub(r"\\'|''", "'", single or double).strip() for code, single, double in ROW.findall(text)}

    if len(regions) < 90000:
        raise ValueError(f'The archive of {year} has only {len(regions)} regions')

    return regions


def reused(old, new):
    """Find the codes in both versions whose old name is now on another code of the same parent.

    Return {old code: new code} for names that changed places in a closed circle, and the other codes, which are unclear.
    """
    names, children = defaultdict(list), defaultdict(list)

    for code, name in new.items():
        names[(parent(code), compare_key(code, name))].append(code)

    for code in old:
        children[parent(code)].append(code)

    swapped, unclear = {}, set()

    for depth in (2, 3):
        holder = {}

        for code in old.keys() & new.keys():
            if level(code) != depth or compare_key(code, old[code]) == compare_key(code, new[code]):
                continue

            below = children[code]

            # Only the name of the district changed: its villages are still there.
            if sum(compare_key(child, old[child]) == compare_key(child, new.get(child, '')) for child in below) * 2 > len(below):
                continue

            home = swapped.get(parent(code), parent(code))
            found = [other for other in names[(home, compare_key(code, old[code]))] if other != code]

            # The other code had this name before: the name was used twice.
            if len(found) == 1 and compare_key(code, old.get(found[0], '')) != compare_key(code, old[code]):
                holder[code] = found[0]

        for code in holder:
            circle = [code]

            while (following := holder.get(circle[-1])) and following not in circle:
                circle.append(following)

            if following == code:
                swapped[code] = holder[code]

        unclear.update(code for pair in holder.items() if pair[0] not in swapped for code in pair if code not in swapped)

    return swapped, unclear & old.keys() & new.keys()


def compare_key(code, name):
    # Kabupaten Sorong and Kota Sorong are two regions, so keep the type.
    if level(code) == 1:
        name = re.sub(r'^(kab|kota)(\.|upaten)?\s+(adm(\.|inistrasi)\s+)?', r'\1 ', name, flags=re.I)

    return key(name)


def compare(old, new):
    """Yield (change, old code, new code). A moved region has the same name under the same, maybe moved, parent."""
    swapped, unclear = reused(old, new)
    added = defaultdict(list)

    for code in new.keys() - old.keys():
        added[(level(code), compare_key(code, new[code]))].append(code)

    moved = dict(swapped)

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
        elif code in unclear:
            yield 'removed', code, ''
            yield 'added', '', code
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
