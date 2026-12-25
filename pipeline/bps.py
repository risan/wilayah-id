"""Read the table of BPS that links its own region codes to the codes of the decree, and repair its crossed rows."""

import difflib
from collections import defaultdict

import openpyxl

from common import RAW, level, parent
from postal import number_key


def read_rows():
    """Yield (BPS code, BPS name, decree code)."""
    for path in sorted((RAW / 'bps').glob('*.xlsx')):
        for sheet in openpyxl.load_workbook(path, read_only=True):
            for _, bps, name, code, *_ in sheet.iter_rows(min_row=2, values_only=True):
                # A region that BPS did not map yet has the code 0.
                if code and str(code) != '0':
                    yield str(bps), str(name), str(code)


def owner(name, candidates):
    """Return the candidate {code: name} that a BPS name belongs to."""
    equal = [code for code, other in candidates.items() if other == name]

    if equal:
        return equal[0] if len(equal) == 1 else None

    scores = sorted(((difflib.SequenceMatcher(None, name, other).ratio(), code) for code, other in candidates.items()), reverse=True)

    if not scores or scores[0][0] < 0.7 or (len(scores) > 1 and scores[0][0] - scores[1][0] < 0.1):
        return None

    return scores[0][1]


def uncross(links, names, districts):
    """Give the codes in a closed circle of crossed rows to the regions that BPS names. Drop what stays unclear.

    links is {decree code: {BPS code: BPS name}} for one level. districts is {decree code: BPS codes}.
    """
    near = defaultdict(dict)

    for code in links:
        near[parent(code)][code] = names[code]

    single = {code: next(iter(found.items())) for code, found in links.items() if len(found) == 1}
    crossed, contradicted = defaultdict(dict), {}

    for code, (bps, name) in single.items():
        siblings = [other for other, text in near[parent(code)].items() if text == name and other != code]

        if name != names[code] and siblings:
            contradicted[code] = siblings[0]

    for code, (bps, name) in single.items():
        own = districts.get(parent(code))

        if code in contradicted or (own and bps[:7] not in own):
            crossed[code[:5]][code] = names[code]

    owners = {}

    for regency, members in crossed.items():
        for code in members:
            bps, name = single[code]
            home = {other: text for other, text in members.items() if bps[:7] in districts.get(parent(other), [bps[:7]])}
            owners[code] = owner(name, home)

    result = {code: set(found) for code, found in links.items()}

    for code in owners:
        circle = [code]

        while (following := owners.get(circle[-1])) and following not in circle:
            circle.append(following)

        if len(circle) > 1 and following == code:
            result[following] = {single[circle[-1]][0]}
            contradicted.pop(code, None)

    for code, sibling in contradicted.items():
        # One BPS region can cover both.
        if single[code][0] not in links[sibling]:
            result[code] = result[sibling] = set()

    return result


def match(regions, rows):
    """Return {decree code: BPS code}. Several BPS codes for one region are joined with a space."""
    links = {2: defaultdict(dict), 3: defaultdict(dict)}

    for bps, name, code in rows:
        if code in regions:
            links[level(code)][code][bps] = number_key(name)

    names = {code: number_key(region['name']) for code, region in regions.items()}
    districts = uncross(links[2], names, {})
    villages = uncross(links[3], names, districts)

    return {code: ' '.join(sorted(codes)) for code, codes in (districts | villages).items() if codes}
