import { readFileSync, readdirSync } from 'node:fs';
import path from 'node:path';
import { parseCsv } from './csv.js';

export const DATA_DIR = path.resolve('data');

// The date of Kepmendagri 300.2.2-2430/2025, the newest decree in the data.
export const DATA_DATE = '2025-06-23';

const NUMBERS = new Set(['area_km2', 'population', 'villages', 'lat', 'lng', 'wage_2026', 'hdi_2025', 'poverty_2026']);
const FLAGS = new Set(['inhabited', 'outermost']);

const typed = (name, value) => {
  if (value === '') {
    return null;
  }

  if (FLAGS.has(name)) {
    return value === 'yes';
  }

  // Codes stay text: 11.10 is not 11.1.
  return NUMBERS.has(name) ? Number(value) : value;
};

const tables = new Map();

export function loadTable(name) {
  if (!tables.has(name)) {
    const rows = parseCsv(readFileSync(path.join(DATA_DIR, `${name}.csv`), 'utf8'));

    tables.set(
      name,
      rows.map((row) => Object.fromEntries(Object.entries(row).map(([key, value]) => [key, typed(key, value)]))),
    );
  }

  return tables.get(name);
}

export const listTables = () =>
  readdirSync(DATA_DIR)
    .filter((name) => name.endsWith('.csv'))
    .map((name) => name.slice(0, -4));

const groups = new Map();

// The rows of a table by a column, or by the start of the code for islands: { '11.01': [...] }.
export function groupTable(name, keyOf = 'district_code') {
  const id = `${name}:${keyOf}`;

  if (!groups.has(id)) {
    groups.set(
      id,
      Map.groupBy(loadTable(name), (row) => (name === 'islands' ? row.code.slice(0, 5) : row[keyOf])),
    );
  }

  return groups.get(id);
}

// The total of the villages, or null when one of them is not known.
export function sumPopulation(villages) {
  return villages.every((village) => village.population !== null)
    ? villages.reduce((total, village) => total + village.population, 0)
    : null;
}

// The codes that a region had before, from the newest to the oldest, each with the decree that replaced it.
export function formerCodes(code) {
  const steps = loadTable('code-changes').filter((change) => change.change === 'recoded');
  const found = [];
  let current = code;
  let decree = null;

  // The file starts with the oldest decree. One decree can swap two codes, so it counts once.
  for (const step of steps.toReversed()) {
    if (step.new_code === current && step.decree !== decree) {
      found.push({ code: step.old_code, decree: step.decree });
      current = step.old_code;
      decree = step.decree;
    }
  }

  return found;
}
