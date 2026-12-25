import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pipeline'))

import check
import decree
import history
import points
import postal
from names import island_area, repair


class Names(unittest.TestCase):
    def test_repairs_typing_defects(self):
        for name, expected in {
            'A m m a t': 'Ammat',
            'Soka"an': "Soka'an",
            'Du’en': "Du'en",
            'Kassi - Kassi': 'Kassi-Kassi',
            'Wamesa I / Idoor': 'Wamesa I/Idoor',
            "Bua ' Tarrung": "Bua' Tarrung",
            'Kab Pegunungan Bintang': 'Kabupaten Pegunungan Bintang',
            'candirejo': 'Candirejo',
            'Teuw*': 'Teuw',
        }.items():
            self.assertEqual(repair('00', name), expected)

    def test_keeps_a_correct_name(self):
        for name in ("Tanose'o", 'Bl. Limbangan', 'Papuyu I Sei. Pasanan', 'Lawe Sigala-Gala'):
            self.assertEqual(repair('00', name), name)

    def test_removes_the_zero_from_a_large_island_area(self):
        self.assertEqual(island_area(40471.1777), 4471.1777)
        self.assertEqual(island_area(170369.6004), 17369.6004)
        self.assertEqual(island_area(58.1419), 58.1419)
        self.assertIsNone(island_area(None))

        with self.assertRaises(ValueError):
            island_area(12345.0)


class Decree(unittest.TestCase):
    def test_reads_an_island(self):
        island = decree.parse_island(
            {'code': '18.01.40001', 'body': 'Pulau Contoh 05°30\'00.00"" S 105°15\'36.00" T 3.1566 TBP', 'note': '(PPKT)'}
        )
        self.assertEqual((island['name'], island['lat'], island['lng']), ('Pulau Contoh', -5.5, 105.26))
        self.assertEqual((island['area'], island['status']), (3.1566, 'TBP'))

    def test_rejects_an_island_without_coordinates(self):
        with self.assertRaises(ValueError):
            decree.parse_island({'code': '18.01.40001', 'body': 'Pulau Contoh TBP'})


REGIONS = {
    code: {'name': name}
    for code, name in {
        '92': 'Papua Barat',
        '92.02': 'Kabupaten Manokwari',
        '92.02.03': 'Warmare',
        '92.02.03.2001': 'Meyes',
        '92.02.03.2002': 'Madrat',
        '92.02.03.2003': 'Mokwan II',
        '92.02.04': 'Prafi',
        '92.02.04.2001': 'Udapi Hilir',
        '92.02.05': 'Masni',
        '92.02.05.2001': 'Muara Prafi',
    }.items()
}


class Postal(unittest.TestCase):
    def match(self, *rows):
        # Pos Indonesia lists this regency under the wrong province.
        return postal.match(REGIONS, [(*row, 'KAB. MANOKWARI', 'PAPUA BARAT DAYA') for row in rows])

    def test_matches_by_name_then_by_similar_name(self):
        found = self.match(('98352', 'Meyes', 'Warmare'), ('98353', 'Madrad', 'Warmare'), ('98354', 'Mokwan 2', 'Warmare'))
        self.assertEqual(found['92.02.03.2001'], ('98352', 'exact'))
        self.assertEqual(found['92.02.03.2002'], ('98353', 'similar'))
        self.assertEqual(found['92.02.03.2003'], ('98354', 'similar'))

    def test_uses_the_district_only_when_it_has_one_code(self):
        found = self.match(
            ('98356', 'Somewhere Else', 'Prafi'), ('98357', 'Unknown One', 'Masni'), ('98358', 'Unknown Two', 'Masni')
        )
        self.assertEqual(found['92.02.04.2001'], ('98356', 'district'))
        self.assertNotIn('92.02.05.2001', found)

    def test_gives_no_code_when_the_list_disagrees_with_itself(self):
        found = self.match(('98352', 'Meyes', 'Warmare'), ('98359', 'Meyes', 'Warmare'))
        self.assertNotIn('92.02.03.2001', found)


class History(unittest.TestCase):
    def test_follows_a_village_into_a_new_province(self):
        old = {'91': 'PAPUA', '91.01': 'KAB. MERAUKE', '91.01.01': 'Merauke', '91.01.01.1001': 'Maro', '91.01.01.1002': 'Gone'}
        new = {'91': 'Papua', '93': 'Papua Selatan', '93.01': 'Kabupaten Merauke', '93.01.01': 'Merauke',
               '93.01.01.1001': 'Maro', '93.01.01.1009': 'New'}
        self.assertEqual(
            list(history.compare(old, new)),
            [
                ('recoded', '91.01', '93.01'),
                ('recoded', '91.01.01', '93.01.01'),
                ('recoded', '91.01.01.1001', '93.01.01.1001'),
                ('removed', '91.01.01.1002', ''),
                ('added', '', '93'),
                ('added', '', '93.01.01.1009'),
            ],
        )

    def test_tells_a_regency_from_a_city_with_the_same_name(self):
        old = {'92': 'PAPUA BARAT', '92.01': 'KAB. SORONG', '92.71': 'KOTA SORONG'}
        new = {'92': 'Papua Barat', '96': 'Papua Barat Daya', '96.01': 'Kabupaten Sorong', '96.71': 'Kota Sorong'}
        self.assertEqual(
            list(history.compare(old, new)),
            [('recoded', '92.01', '96.01'), ('recoded', '92.71', '96.71'), ('added', '', '96')],
        )

    def test_does_not_guess_between_two_equal_names(self):
        old = {'11': 'A', '11.01': 'B', '11.01.01': 'C', '11.01.01.2001': 'Same'}
        new = {'11': 'A', '11.01': 'B', '11.01.01': 'C', '11.01.01.2002': 'Same', '11.01.01.2003': 'Same'}
        changes = [change for change, *_ in history.compare(old, new)]
        self.assertEqual(changes, ['removed', 'added', 'added'])


class Points(unittest.TestCase):
    def test_drops_a_village_that_is_drawn_far_away(self):
        near = {f'11.01.01.200{n}': (3.0 + n / 100, 97.0) for n in range(1, 6)}
        good, wrong = points.drop_outliers(near | {'11.01.01.2006': (-6.2, 106.8)})
        self.assertEqual(wrong, ['11.01.01.2006'])
        self.assertEqual(good, near)

    def test_ignores_the_number_in_the_renumbered_province(self):
        regions = {code: {'name': name} for code, name in {
            '96.01.09': 'Mayamuk', '96.01.09.2008': 'Wen', '96.01.13': 'Maudus', '96.01.13.2008': 'Safdesa',
            '11.01.01.2001': 'Keude Bakongan',
        }.items()}
        names = points.by_name(regions)

        def find(code, district, village):
            numbers = dict(zip(('no_prop', 'no_kab', 'no_kec', 'no_kel'), map(int, code.split('.'))))
            return points.find_code(numbers | {'nama_kec': district, 'nama_kel': village}, regions, names)

        self.assertEqual(find('96.01.13.2008', 'MAYAMUK', 'WEN'), '96.01.09.2008')
        self.assertIsNone(find('96.01.13.2008', 'MAYAMUK', 'UNKNOWN'))
        self.assertEqual(find('11.01.01.2001', 'BAKONGAN', 'KEUDE BAKONGAN'), '11.01.01.2001')

    def test_point_is_inside_a_bent_area(self):
        bent = [[0, 0], [10, 0], [10, 1], [1, 1], [1, 10], [0, 10], [0, 0]]
        lat, lng = points.inner_point([bent])
        self.assertTrue(0 < lat < 1 or 0 < lng < 1)


class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = {name: check.load(name) for name in check.TOTALS}

    def test_has_no_problems(self):
        self.assertEqual(list(check.problems(self.tables)), [])

    def test_keeps_the_last_zero_of_a_code(self):
        self.assertIn('11.10', {row['code'] for row in self.tables['regencies']})

    def test_has_the_four_moved_islands_in_aceh(self):
        islands = {row['code']: row['name'] for row in self.tables['islands']}
        self.assertEqual(islands['11.10.40084'], 'Pulau Panjang')
        self.assertNotIn('12.01.40019', islands)

    def test_check_finds_a_missing_village(self):
        broken = self.tables | {'villages': self.tables['villages'][1:]}
        self.assertTrue(any('83761 rows' in problem for problem in check.problems(broken)))


if __name__ == '__main__':
    unittest.main()
