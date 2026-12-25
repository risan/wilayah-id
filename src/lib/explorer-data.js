// Packs the data for the explorer. regions.js unpacks it in the browser.
import { groupTable, loadTable, sumPopulation } from './data.js';

export function packBase() {
  const regencies = groupTable('districts', 'regency_code');
  const count = (code) => regencies.get(code).reduce((total, district) => total + district.villages, 0);
  const villages = new Map(loadTable('regencies').map((row) => [row.code, count(row.code)]));
  const pack = (row, total) => [row.code, row.name, total, row.area_km2, row.population, [row.lng, row.lat]];

  return {
    provinces: loadTable('provinces').map((row) =>
      pack(
        row,
        [...villages].reduce((total, [code, value]) => total + (code.startsWith(`${row.code}.`) ? value : 0), 0),
      ),
    ),
    regencies: loadTable('regencies').map((row) => pack(row, villages.get(row.code))),
  };
}

export function packVillages() {
  const villages = groupTable('villages');

  return loadTable('districts').map(({ code, name }) => {
    const members = villages.get(code);

    return [
      code,
      name,
      sumPopulation(members),
      members.map((village) => [village.code.slice(-4), village.name, village.postal_code, village.population]),
    ];
  });
}

export const packIslands = () =>
  loadTable('islands').map(({ code, name, area_km2, inhabited }) => [code, name, area_km2, inhabited]);
