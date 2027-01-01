import assert from 'node:assert/strict';
import { test } from 'node:test';
import { formerCodes, groupTable, loadTable, sumPopulation } from './data.js';

test('codes stay text and missing values are null', () => {
  const regency = loadTable('regencies').find((row) => row.code === '11.10');
  const island = loadTable('islands').find((row) => row.code === '82.04.40451');

  assert.equal(regency.name, 'Kabupaten Aceh Singkil');
  assert.equal(typeof regency.population, 'number');
  assert.equal(regency.bps_code, '1102');
  assert.equal(island.lat, null);
  assert.equal(island.inhabited, false);
});

test('links, stats and neighbours are typed and complete', () => {
  const province = loadTable('provinces').find((row) => row.code === '11');
  const link = loadTable('links').find((row) => row.code === '11');
  const stats = loadTable('stats');
  const neighbour = loadTable('neighbours').find((row) => row.code === '11');

  assert.equal(province.abbreviation, 'Aceh');
  assert.equal(province.iso_3166_2, 'ID-AC');
  assert.equal(province.island_group, 'sumatera');
  assert.equal(link.logo, '/logos/11.png');
  assert.equal(loadTable('links').length, 552);
  assert.equal(stats.length, 552);
  assert.ok(stats.every((row) => typeof row.wage_2026 === 'number' && typeof row.hdi_2025 === 'number'));
  assert.ok(stats.every((row) => typeof row.poverty_2026 === 'number' && ['ump', 'umk'].includes(row.wage_kind)));
  assert.equal(neighbour.neighbours, '12');
  assert.equal(loadTable('neighbours').length, 552);
});

test('every village has a district, and every district a regency', () => {
  const districts = new Set(loadTable('districts').map((row) => row.code));
  const regencies = new Set(loadTable('regencies').map((row) => row.code));

  assert.ok([...groupTable('villages').keys()].every((code) => districts.has(code)));
  assert.ok([...groupTable('districts', 'regency_code').keys()].every((code) => regencies.has(code)));
});

test('a sum with an unknown village is unknown', () => {
  assert.equal(sumPopulation([{ population: 2 }, { population: 3 }]), 5);
  assert.equal(sumPopulation([{ population: 2 }, { population: null }]), null);
});

test('a moved regency knows its former code', () => {
  assert.equal(formerCodes('96.01')[0].code, '92.01');
  assert.deepEqual(formerCodes('11.01'), []);
  // This decree swapped two districts.
  assert.deepEqual(formerCodes('74.08.13'), [{ code: '74.08.15', decree: 'Permendagri 137/2017' }]);
});
