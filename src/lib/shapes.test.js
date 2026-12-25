import assert from 'node:assert/strict';
import { test } from 'node:test';
import { densityColor, densityColors, densityOf } from './density.js';
import { regencyRegions } from './regency-regions.js';
import { boundsOf, childShapes, contextShapes } from './shapes.js';

// Three squares of one degree in a row, each next to the other.
function squares(name, codes) {
  const arcs = codes.map((_, x) => [
    [x, 0],
    [x, 1],
    [x + 1, 1],
    [x + 1, 0],
    [x, 0],
  ]);

  return {
    type: 'Topology',
    arcs,
    objects: {
      [name]: {
        type: 'GeometryCollection',
        geometries: codes.map((properties, index) => ({ type: 'Polygon', arcs: [[index]], properties })),
      },
    },
  };
}

const country = squares('regencies', [{ code: '31.71' }, { code: '31.72' }, { code: '32.73' }]);
const village = (code, population, postal_code) => ({
  code,
  name: `Desa ${code}`,
  type: 'desa',
  postal_code,
  population,
  map_area_km2: 2,
  lat: 0.5,
  lng: 0.5,
});
const regency = {
  ...squares('villages', [
    village('31.71.01.1001', 100, '10110'),
    village('31.71.01.1002', 300, '10120'),
    village('31.71.02.1001', null, null),
  ]),
  districts: [
    { code: '31.71.01', name: 'Satu', lat: 0.5, lng: 0.5 },
    { code: '31.71.02', name: 'Dua', lat: null, lng: null },
  ],
};
// A village that is not on the map.
regency.objects.villages.geometries.push({
  type: null,
  properties: { ...village('31.71.02.1002', 5, null), map_area_km2: null },
});

const codes = (shapes) => shapes.map(({ properties }) => properties.code);

test('the map shows the regions one level below the selected one', () => {
  assert.deepEqual(codes(childShapes('', country)), ['31', '32']);
  assert.deepEqual(codes(childShapes('31', country)), ['31.71', '31.72']);
  assert.deepEqual(codes(childShapes('31.71', country, regency)), ['31.71.01', '31.71.02']);
  assert.deepEqual(codes(childShapes('31.71.01', country, regency)), ['31.71.01.1001', '31.71.01.1002']);
  assert.deepEqual(codes(childShapes('31.71.01.1001', country, regency)), ['31.71.01.1001', '31.71.01.1002']);
  assert.deepEqual(codes(childShapes('31.71.40001', country, regency)), ['31.71.01', '31.71.02']);
  assert.deepEqual(codes(childShapes('31.00.40001', country)), ['31.71', '31.72']);
});

test('the map shows the neighbours, and never the selected region twice', () => {
  assert.deepEqual(codes(contextShapes('', country)), []);
  assert.deepEqual(codes(contextShapes('31', country)), ['32']);
  assert.deepEqual(codes(contextShapes('31.71', country, regency)), ['32', '31.72']);

  // This island only has a province, so the map shows the regencies of 31.
  assert.deepEqual(
    contextShapes('31.00.40001', country).map(({ properties }) => properties),
    [{ code: '32', rough: false }],
  );

  const around = contextShapes('31.71.01.1001', country, regency);

  assert.deepEqual(codes(around), ['32', '31.72', '31.71.02']);
  assert.deepEqual(
    around.map(({ properties }) => properties.rough),
    [true, true, false],
  );
});

test('joined regions have the bounds of all their parts', () => {
  const [jakarta] = childShapes('', country);

  assert.deepEqual(boundsOf([jakarta]), [0, 0, 2, 1]);
});

test('a district adds up its villages, unless one of them is not known', () => {
  const list = regencyRegions(regency, { name: 'Kota X', parents: ['DKI Jakarta'] });
  const [first] = list;
  const second = list.find(({ code }) => code === '31.71.02');
  const last = list.at(-1);

  assert.deepEqual([first.population, first.area, first.villages], [400, 4, 2]);
  assert.deepEqual([second.population, second.area, second.point], [null, null, null]);
  assert.deepEqual(last.parents, ['Dua', 'Kota X', 'DKI Jakarta']);
  assert.equal(list.length, 6);
});

test('a density has one colour in every level, and an unknown one its own', () => {
  assert.equal(densityOf({ population: 400, area: 4 }), 100);
  assert.equal(densityOf({ population: null, area: 4 }), null);
  assert.equal(densityColor(0, 'light'), densityColors('light')[0]);
  assert.equal(densityColor(100, 'light'), densityColors('light')[2]);
  assert.equal(densityColor(1e6, 'dark'), densityColors('dark').at(-1));
  assert.ok(!densityColors('light').includes(densityColor(null, 'light')));
});
