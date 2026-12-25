"""Match the list of Pos Indonesia, which has names but no region codes, to the codes of the decree."""

import difflib
import re
from collections import Counter, defaultdict

from common import RAW, key, level, parent, read_json

PROVINCES = {'dkijakarta': '31', 'daerahistimewayogyakarta': '34'}
REGENCIES = {'kabpahuwato': '75.04', 'kabpangkajenekepulauan': '73.10', 'kabkepseribu': '31.01'}
NUMERALS = {
    word: str(number)
    for words in ('i ii iii iv v vi vii viii ix x', 'satu dua tiga empat lima enam tujuh delapan sembilan sepuluh')
    for number, word in enumerate(words.split(), 1)
}


def regency_key(name):
    name = re.sub(r'\bkota adm(\.|inistrasi)?\b', 'kota', name.lower())
    name = re.sub(r'\bkab(\.|upaten)?( adm(\.|inistrasi)?)?(?=\s|$)', 'kab ', name)

    return key(name)


def number_key(name):
    """Like key, but 'Mokwan II', 'Mokwan 2' and 'Mokwan Dua' are equal."""
    return key(re.sub(r'[a-z]+', lambda match: NUMERALS.get(match[0], match[0]), name.lower()))


def closest(name, candidates):
    """Return the one candidate that is clearly the most similar, or None. Other numbers are never similar."""
    numbers = re.findall(r'\d+', name)
    candidates = [other for other in candidates if re.findall(r'\d+', other) == numbers]
    scores = sorted(((difflib.SequenceMatcher(None, name, other).ratio(), other) for other in candidates), reverse=True)

    if not scores or scores[0][0] < 0.8 or (len(scores) > 1 and scores[0][0] - scores[1][0] <= 0.04):
        return None

    return scores[0][1]


class Matcher:
    def __init__(self, regions):
        self.regions = regions
        self.provinces = {key(region['name']): code for code, region in regions.items() if level(code) == 0} | PROVINCES
        self.regencies = {}
        self.regencies_by_name = defaultdict(list)
        self.districts = defaultdict(dict)
        self.villages = defaultdict(lambda: defaultdict(list))

        for code, region in regions.items():
            if level(code) == 1:
                self.regencies[(parent(code), regency_key(region['name']))] = code
                self.regencies_by_name[regency_key(region['name'])].append(code)
            elif level(code) == 2:
                self.districts[parent(code)][number_key(region['name'])] = code
            elif level(code) == 3:
                self.villages[parent(code)][key(region['name'])].append(code)

    def regency(self, name, province):
        name = regency_key(name)
        code = self.regencies.get((self.provinces.get(key(province)), name)) or REGENCIES.get(name)

        # Pos Indonesia swaps Papua Barat and Papua Barat Daya. The names of their regencies are unique.
        if not code and len(self.regencies_by_name[name]) == 1:
            code = self.regencies_by_name[name][0]

        return code

    def district(self, regency, name, rows, listed):
        """Find a district. listed has the names of all districts that Pos Indonesia gives for the regency."""
        name = number_key(name)

        if name in self.districts[regency]:
            return self.districts[regency][name]

        # A district that is in the list under its own name cannot also be another one.
        districts = {other: code for other, code in self.districts[regency].items() if other not in listed}
        found = closest(name, districts)

        if found and sum(closest(other, districts) == found for other in listed) == 1:
            return districts[found]

        # Another name for the same district: most of its villages are the same.
        shared = Counter(
            code for _, village in rows for code in districts.values() if key(village) in self.villages[code]
        ).most_common(1)

        if shared and shared[0][1] >= max(3, 0.6 * len(rows)):
            return shared[0][0]

        return None


def match(regions, rows):
    """Return {village code: (postal code, how it was matched)}."""
    matcher = Matcher(regions)
    groups = defaultdict(list)

    for postal, village, district, regency, province in rows:
        code = matcher.regency(regency, province)

        if code:
            groups[(code, district)].append((postal, village))

    found = defaultdict(lambda: defaultdict(set))
    in_district = defaultdict(set)
    unmatched = defaultdict(list)

    listed = defaultdict(set)

    for regency, name in groups:
        listed[regency].add(number_key(name))

    for (regency, name), members in groups.items():
        district = matcher.district(regency, name, members, listed[regency])

        if not district:
            continue

        for postal, village in members:
            in_district[district].add(postal)
            codes = matcher.villages[district].get(key(village))

            if codes:
                for code in codes:
                    found[code]['exact'].add(postal)
            else:
                unmatched[district].append((postal, village))

    for district, members in unmatched.items():
        free = {name: codes for name, codes in matcher.villages[district].items() if codes[0] not in found}
        numbers = {number_key(regions[codes[0]]['name']): name for name, codes in free.items()}

        for postal, village in members:
            name = numbers.get(number_key(village)) or numbers.get(closest(number_key(village), numbers))

            for code in free.pop(name, []):
                found[code]['similar'].add(postal)

    result = {}

    for code in regions:
        if level(code) != 3:
            continue

        # A village that is listed with two postal codes gets none.
        how, options = next(iter(found[code].items())) if code in found else ('district', in_district[parent(code)])

        if len(options) == 1:
            result[code] = (next(iter(options)), how)

    return result


def read_rows():
    files = sorted((RAW / 'pos').glob('*.json'))

    return sorted({tuple(row) for path in files for row in read_json(path)})
