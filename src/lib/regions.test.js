import assert from 'node:assert/strict';
import { test } from 'node:test';
import { codeLevel, searchRegions, unpackBase, unpackIslands, unpackVillages } from './regions.js';
import { pageHref } from './use-regions.js';

const base = unpackBase({
  provinces: [
    ['31', 'DKI Jakarta', 267, 660, 11000000],
    ['32', 'Jawa Barat', 5957, 37000, 51000000],
    ['21', 'Kepulauan Riau', 419, 8000, 2000000],
  ],
  regencies: [
    ['31.71', 'Kota Administrasi Jakarta Pusat', 44, 47, 1100000],
    ['32.04', 'Kabupaten Bandung', 280, 1740, 3700000],
    ['32.73', 'Kota Bandung', 151, 166, 2500000],
  ],
});
const rows = [
  ...base,
  ...unpackVillages(
    [
      ['31.71.06', 'Menteng', 90000, [['1001', 'Menteng', '10310', 30000]]],
      [
        '32.73.02',
        'Coblong',
        null,
        [
          ['1002', 'Lebak Gede', '40132', null],
          ['1005', 'Dago', '40135', 28000],
        ],
      ],
    ],
    base,
  ),
  ...unpackIslands(
    [
      ['31.71.40001', 'Pulau Contoh', 0.1, true],
      ['32.00.40001', 'Pulau Lain', null, null],
    ],
    base,
  ),
];
const codes = (query) => searchRegions(rows, query).map((row) => row.code);

test('a name finds the region itself before the regions inside it', () => {
  assert.deepEqual(codes('bandung').slice(0, 2), ['32.04', '32.73']);
  assert.deepEqual(codes('kota bandung'), ['32.73', '32.73.02', '32.73.02.1002', '32.73.02.1005']);
  assert.deepEqual(codes('Menteng'), ['31.71.06', '31.71.06.1001']);
});

test('a search can name the regions above, skip spaces, and ignore punctuation', () => {
  assert.deepEqual(codes('dago, bandung'), ['32.73.02.1005']);
  assert.deepEqual(codes('lebakgede'), ['32.73.02.1002']);
  assert.deepEqual(codes('nowhere'), []);
});

test('a code works with and without dots, and a postal code finds its villages', () => {
  assert.deepEqual(codes('32.73.02.1005'), ['32.73.02.1005']);
  assert.deepEqual(codes('3273021005'), ['32.73.02.1005']);
  assert.deepEqual(codes('40135'), ['32.73.02.1005']);
  assert.deepEqual(codes('31.71.40001'), ['31.71.40001']);
});

test('a short code finds everything inside it, and a postal code comes before a region code', () => {
  const both = [
    ...unpackBase({ provinces: [['31', 'DKI Jakarta', 1, 1, 1]], regencies: [['31.71', 'Kota X', 1, 1, 1]] }),
    { ...rows.at(-1), code: '99.71.06.1001', level: 'village', postal: '31710' },
    { ...rows.at(-1), code: '31.71.0', level: 'district', postal: null },
  ];

  assert.deepEqual(codes('32').slice(-1), ['32.00.40001']);
  assert.deepEqual(codes('3200'), ['32.00.40001']);
  assert.deepEqual(
    searchRegions(both, '31710').map((row) => row.code),
    ['99.71.06.1001', '31.71.0'],
  );
  assert.equal(searchRegions(both, '31')[0].code, '31');
  assert.deepEqual(codes('.'), codes(''));
});

test('a region knows its kind, and its part of the country', () => {
  const find = (code) => rows.find((row) => row.code === code);

  assert.equal(find('31.71.06.1001').kind, 'kelurahan');
  assert.deepEqual(find('31.71.06.1001').parents, ['Menteng', 'Kota Administrasi Jakarta Pusat', 'DKI Jakarta']);
  assert.equal(find('21').group, '1');
  assert.deepEqual(find('32.00.40001').parents, ['Jawa Barat']);
});

test('a region opens its own page, or its row on the page of its regency', () => {
  assert.equal(pageHref('31', '/kode/'), '/kode/31/');
  assert.equal(pageHref('31.71', '/en/kode/'), '/en/kode/31.71/');
  assert.equal(pageHref('31.71.06.1001', '/kode/'), '/kode/31.71/#31.71.06.1001');
  assert.equal(pageHref('32.00.40001', '/kode/'), '/kode/32/#32.00.40001');
});

test('only a complete code has a level', () => {
  const codes = ['32', '32.73', '32.73.02', '32.73.02.1004', '32.73.40001', '35.00.40001'];

  assert.deepEqual(codes.map(codeLevel), ['province', 'regency', 'district', 'village', 'island', 'island']);

  for (const code of ['', '3', '32.7', '32.73abc', '32.73.02.9999', '32.73.99999', '3273', '32.73.02.']) {
    assert.equal(codeLevel(code), undefined, code);
  }
});
