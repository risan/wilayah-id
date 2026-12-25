"""Repair typing defects in the names of the decree. The spelling itself is never changed."""

import re

# A long word that the decree breaks over two lines without a hyphen.
BROKEN_WORDS = {
    '12.12.02.2004': 'Sibarani Nasampulu/Namungkup',
    '33.06.12.2035': 'Kedungpomahanwetan',
    '33.06.12.2037': 'Kedungpomahankulon',
    '35.15.12.2020': 'Bakungtemenggungan',
    '95.04.44.2005': 'Leragawi/Megagirakuk',
}


def repair(code, name):
    if code in BROKEN_WORDS:
        return BROKEN_WORDS[code]

    if re.fullmatch(r'(\w ){2,}\w', name):
        name = name.replace(' ', '')

    name = re.sub('["’]', "'", name)
    name = re.sub(r'^Kab ', 'Kabupaten ', name)
    name = re.sub(r'\s*/\s*', '/', name)
    name = re.sub(r'\s*-\s*', '-', name)
    name = re.sub(r" '(?= )", "'", name)
    name = re.sub(r'\s+', ' ', name).strip().rstrip('.*')

    return name[:1].upper() + name[1:]


def island_area(area):
    """In every area above 1,000 km2, the decree has a 0 where the thousands separator belongs: 40471.18 is 4,471.18."""
    if area is None or area < 10000:
        return area

    whole, fraction = f'{area:.4f}'.split('.')

    if whole[-4] != '0':
        raise ValueError(f'Unexpected island area {area}')

    return float(f'{whole[:-4]}{whole[-3:]}.{fraction}')
