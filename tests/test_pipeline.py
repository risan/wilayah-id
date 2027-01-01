import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from shapely import Point, unary_union
from shapely.geometry import MultiPolygon

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'pipeline'))

import borders
import bps
import check
import decree
import history
import links
import neighbours
import news
import points
import postal
import stats
from common import DATA, ROOT, read_json, read_table
from names import island_area, repair


def shapes(path):
    """The shape of each region in a TopoJSON file, by its code."""
    topology = read_json(path)
    (width, height), (left, top) = topology['transform']['scale'], topology['transform']['translate']
    arcs = []

    for steps in topology['arcs']:
        x = y = 0
        arc = []

        for step_x, step_y in steps:
            x, y = x + step_x, y + step_y
            arc.append((x * width + left, y * height + top))

        arcs.append(arc)

    def ring(numbers):
        return [point for number in numbers for point in (arcs[number] if number >= 0 else arcs[~number][::-1])]

    [layer] = topology['objects'].values()

    for region in layer['geometries']:
        parts = region['arcs'] if region['type'] == 'MultiPolygon' else [region['arcs']]
        yield region['properties']['c'], MultiPolygon([(ring(area), [ring(hole) for hole in holes]) for area, *holes in parts])


class News(unittest.TestCase):
    def test_finds_every_other_decree_of_the_current_data(self):
        old = '- **db/archive/pulau_2025.sql** sesuai Kepmendagri No 300.2.2-2138 Tahun 2025'
        page = f'{old}\n- **db/wilayah.sql** sesuai dengan Kepmendagri No. {{}}'

        self.assertIsNone(news.find_news(page.format('300.2.2-2430 Tahun 2025')))
        self.assertIn('99/2027', news.find_news(page.format('300.2.2-99/2027')))
        self.assertIn('no longer', news.find_news(old))


class BordersTest(unittest.TestCase):
    def test_the_borders_join_and_have_the_small_islands(self):
        regencies = dict(shapes(DATA / 'borders' / 'regencies.json'))

        self.assertEqual(sorted(regencies), sorted(row['code'] for row in read_table('regencies')))
        self.assertGreater(unary_union(list(regencies.values())).area, 150)
        # An island of Raja Ampat.
        self.assertTrue(regencies['96.03'].contains(Point(129.467108, -1.182637)))

        # Before the program repaired the shapes, these villages did not join.
        for code in ('11.03', '64.03'):
            self.assertTrue(unary_union([shape for _, shape in shapes(DATA / 'borders' / f'{code}.json')]).area)

    def test_a_ring_to_the_left_is_a_hole_in_the_area_around_it(self):
        near = [[0, 0], [0, 9], [9, 9], [9, 0], [0, 0]]
        far = [[20, 0], [20, 9], [29, 9], [29, 0], [20, 0]]
        hole = [[22, 2], [25, 2], [25, 5], [22, 5], [22, 2]]

        self.assertEqual(borders.polygons([near, hole, far]), [[near], [far, hole]])
        self.assertEqual(borders.polygons([near, far]), [[near], [far]])
        self.assertEqual(borders.polygons([[[0, 0], [1, 1], [0, 0]]]), [])

    def test_a_failed_run_keeps_the_borders_that_are_there(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            kept = folder / 'borders-made' / '11.01.json'
            kept.parent.mkdir()
            kept.write_text('{}')

            with patch.object(borders, 'RAW', folder), patch.object(borders, 'BORDERS', kept.parent):
                with self.assertRaisesRegex(RuntimeError, 'is empty'):
                    borders.main()

            self.assertTrue(kept.exists())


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

    def test_keeps_the_mark_of_an_outermost_island(self):
        row = {'code': '18.04.40002', 'body': 'Pulau Bertuah 05°53\'31.99" S 104°26\'34.00" T 0.6283 TBP (PPKT)'}
        self.assertEqual(decree.parse_island(row)['note'], '(PPKT)')

        with self.assertRaises(ValueError):
            decree.parse_island(row | {'body': row['body'] + ' unknown'})

    def test_continues_a_note_from_the_page_before(self):
        village = ('detail', {'code': '11.01.03.2010', 'desa': '10 Contoh', 'note': 'Surat No. 1'})
        more = ('continued', {'note': 'tgl 14 Oktober'})
        moved = ('other', {'desa': 'Naca', 'note': 'Pindah'})
        self.assertEqual(decree.collect([village, more])[0]['11.01.03.2010']['note'], 'Surat No. 1 tgl 14 Oktober')
        self.assertEqual(decree.collect([village, moved, more])[0]['11.01.03.2010']['note'], 'Surat No. 1')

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


    def test_never_mixes_two_numbers(self):
        self.assertEqual(postal.number_key('Tempang Tiga'), postal.number_key('Tempang III'))
        self.assertIsNone(postal.closest(postal.number_key('Tempang II'), [postal.number_key('Tempang Tiga')]))
        found = self.match(('98352', 'Mokwan III', 'Warmare'), ('98353', 'Meyes', 'Warmare'))
        self.assertNotIn('92.02.03.2003', found)

    def test_does_not_give_one_district_to_two_names(self):
        found = self.match(('98352', 'Meyes', 'Warmare'), ('98360', 'Madrat', 'Warmares'))
        self.assertNotEqual(found.get('92.02.03.2002'), ('98360', 'exact'))


class Bps(unittest.TestCase):
    regions = {code: {'name': name} for code, name in {
        '74.08.13': 'Katoi', '74.08.13.2003': 'Katoi', '74.08.13.2004': 'Simbula',
        '74.08.15': 'Tolala', '74.08.15.2003': 'Tolala', '74.08.15.2004': 'Bahari',
        '53.03.09': 'Insana Utara', '53.03.09.2009': 'Humusu Oekolo', '53.03.09.2010': 'Humusu Wini',
        '92.02.03': 'Warmare', '92.02.04': 'Prafi',
    }.items()}

    def test_repairs_a_whole_crossed_district(self):
        found = bps.match(self.regions, [
            ('7408021', 'KATOI', '74.08.15'), ('7408062', 'TOLALA', '74.08.13'),
            ('7408021002', 'KATOI', '74.08.15.2003'), ('7408062003', 'TOLALA', '74.08.13.2003'),
            ('7408021003', 'SIMBULA', '74.08.15.2004'), ('7408062004', 'BAHARI', '74.08.13.2004'),
        ])
        self.assertEqual(found, {
            '74.08.13': '7408021', '74.08.13.2003': '7408021002', '74.08.13.2004': '7408021003',
            '74.08.15': '7408062', '74.08.15.2003': '7408062003', '74.08.15.2004': '7408062004',
        })

    def test_drops_a_contradiction_that_it_cannot_repair(self):
        found = bps.match(self.regions, [
            ('5305041', 'INSANA UTARA', '53.03.09'),
            ('5305041010', 'HUMUSU WINI', '53.03.09.2009'), ('5305041008', 'HUMUSU B', '53.03.09.2010'),
        ])
        self.assertEqual(found, {'53.03.09': '5305041'})

    def test_keeps_one_code_that_covers_two_regions(self):
        found = bps.match(self.regions, [
            ('9105110', 'WARMARE', '92.02.03'), ('9105120', 'PRAFI', '92.02.03'), ('9105120', 'PRAFI', '92.02.04'),
        ])
        self.assertEqual(found, {'92.02.03': '9105110 9105120', '92.02.04': '9105120'})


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

    def test_follows_names_that_changed_places(self):
        old = {'74.08.13': 'Tolala', '74.08.13.2001': 'Loka', '74.08.15': 'Katoi', '74.08.15.2001': 'Lambuno'}
        new = {'74.08.13': 'Katoi', '74.08.13.2001': 'Lambuno', '74.08.15': 'Tolala', '74.08.15.2001': 'Loka'}
        self.assertEqual(list(history.compare(old, new)), [
            ('recoded', '74.08.13', '74.08.15'), ('recoded', '74.08.13.2001', '74.08.15.2001'),
            ('recoded', '74.08.15', '74.08.13'), ('recoded', '74.08.15.2001', '74.08.13.2001'),
        ])

    def test_does_not_call_a_reused_code_a_new_name(self):
        old = {'73.10.05': 'A', '73.10.05.1003': 'Tonasa', '73.10.05.1004': 'Majannang'}
        new = {'73.10.05': 'A', '73.10.05.1003': 'Kassi', '73.10.05.1004': 'Tonasa'}
        self.assertEqual([change for change, *_ in history.compare(old, new)], ['removed', 'added'] * 2)

    def test_keeps_a_district_that_still_has_its_villages(self):
        old = {'14.71.06': 'Rumbai', '14.71.06.1001': 'A', '14.71.12': 'Rumbai Pesisir', '14.71.12.1001': 'B'}
        new = {'14.71.06': 'Rumbai Barat', '14.71.06.1001': 'A', '14.71.12': 'Rumbai', '14.71.12.1001': 'B'}
        self.assertEqual([change for change, *_ in history.compare(old, new)], ['renamed', 'renamed'])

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


class Links(unittest.TestCase):
    def test_reads_a_logo_from_a_formatted_infobox(self):
        wikitext = '| lambang = <small>[[File:Seal of Blora Regency.svg|thumb|100px]]'
        self.assertEqual(links.lambang_from_wikitext(wikitext), 'Seal of Blora Regency.svg')
        self.assertEqual(links.clean_filename('Berkas:Lambang Kabupaten Maluku Tenggara.gif'), 'Lambang Kabupaten Maluku Tenggara.gif')

    def test_skips_a_logo_that_is_only_a_wikidata_property(self):
        self.assertEqual(links.lambang_from_wikitext('| logo = {{#property:P94}}'), '')
        self.assertEqual(links.lambang_from_wikitext('| image_shield = Foo.png\n| logo = Bar.png'), 'Foo.png')

    def test_keeps_a_province_logo_apart_from_its_regencies(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / 'logos').mkdir()
            (folder / 'logos' / '11.png').write_bytes(b'x')
            (folder / 'logos' / '11.01.png').write_bytes(b'y')

            with patch.object(links, 'RAW', folder):
                self.assertEqual(links.logo_path('11').name, '11.png')
                self.assertEqual(links.logo_path('11.01').name, '11.01.png')

    def test_writes_a_png_and_a_smaller_webp(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            (folder / 'logos').mkdir()
            Image.new('RGBA', (400, 400), (46, 58, 140, 255)).save(folder / 'logos' / '11.png')

            with patch.object(links, 'RAW', folder), patch.object(links, 'PUBLIC_LOGOS', folder / 'out'):
                links.write_logos({'11'})

            with Image.open(folder / 'out' / '11.png') as png:
                self.assertEqual(png.width, links.LOGO_WIDTH)

            with Image.open(folder / 'out' / '11.webp') as webp:
                self.assertEqual(webp.width, links.WEBP_WIDTH)


class Stats(unittest.TestCase):
    def test_parses_indonesian_numbers_and_rounds_rupiah(self):
        self.assertEqual(stats.parse_number('76,23'), 76.23)
        self.assertEqual(stats.rupiah('Rp 4.431.175'), 4431175)
        self.assertEqual(stats.rupiah('Rp 3.932.552,50'), 3932553)

    def test_falls_back_to_the_province_wage(self):
        tables = {name: read_table(name) for name in ('provinces', 'regencies', 'stats')}
        wages = {row['code']: (int(row['wage_2026']), row['wage_kind']) for row in tables['stats']}
        for regency in tables['regencies']:
            province = regency['province_code']
            self.assertIn(wages[regency['code']][1], ('ump', 'umk'))
            if wages[regency['code']][1] == 'ump':
                self.assertEqual(wages[regency['code']], wages[province])


class Neighbours(unittest.TestCase):
    def test_joins_regions_that_share_an_arc_and_adds_their_provinces(self):
        topology = {
            'objects': {
                'regencies': {
                    'geometries': [
                        {'properties': {'c': '11.01'}, 'arcs': [[[0]]]},
                        {'properties': {'c': '11.02'}, 'arcs': [[[0], [1]]]},
                        {'properties': {'c': '12.01'}, 'arcs': [[[-1]]]},
                    ]
                }
            }
        }
        codes = ['11', '11.01', '11.02', '12', '12.01']
        self.assertEqual(neighbours.from_topology(topology, codes), [
            ['11', '12'],
            ['11.01', '11.02'],
            ['11.02', '11.01 12.01'],
            ['12', '11'],
            ['12.01', '11.02'],
        ])


class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = {name: read_table(name) for name in (*check.TOTALS, *check.NEW_TABLES)}

    def test_has_no_problems(self):
        for find in (
            check.problems,
            check.bps_problems,
            check.island_problems,
            check.province_meta_problems,
            check.stats_problems,
            check.neighbour_problems,
        ):
            self.assertEqual(list(find(self.tables)), [])

        self.assertEqual(list(check.link_problems(self.tables, ROOT / 'public' / 'logos')), [])

    def test_keeps_the_last_zero_of_a_code(self):
        self.assertIn('11.10', {row['code'] for row in self.tables['regencies']})

    def test_has_the_four_moved_islands_in_aceh(self):
        islands = {row['code']: row['name'] for row in self.tables['islands']}
        self.assertEqual(islands['11.10.40084'], 'Pulau Panjang')
        self.assertNotIn('12.01.40019', islands)

    def test_check_finds_a_missing_village(self):
        broken = self.tables | {'villages': self.tables['villages'][1:]}
        self.assertTrue(any('83761 rows' in problem for problem in check.problems(broken)))
        self.assertEqual(
            list(check.summary_problems({'villages': [{'code': '11.01.01.2001', 'type': 'desa'}]}, {'11.01': {'kelurahan': 0, 'desa': 2}})),
            ['11.01: 1 desa, the decree says 2'],
        )

    def test_check_finds_a_regency_without_bps_codes(self):
        villages = [row | {'bps_code': ''} if row['code'].startswith('73.72') else row for row in self.tables['villages']]
        self.assertEqual(len(list(check.bps_problems(self.tables | {'villages': villages}))), 1)

    def test_check_finds_an_island_near_another_region(self):
        islands = [{'code': '82.04.40451', 'lat': '-0.002972', 'lng': '109.914842'}]
        self.assertEqual(len(list(check.island_problems(self.tables | {'islands': islands}))), 1)

    def test_check_finds_an_unknown_neighbour(self):
        rows = [row | {'neighbours': '12 99'} if row['code'] == '11' else row for row in self.tables['neighbours']]
        self.assertTrue(any('unknown code 99' in problem for problem in check.neighbour_problems(self.tables | {'neighbours': rows})))


if __name__ == '__main__':
    unittest.main()
