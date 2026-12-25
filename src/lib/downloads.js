import { readFileSync, statSync } from 'node:fs';
import path from 'node:path';
import { zipSync } from 'fflate';
import { DATA_DIR, listTables, loadTable } from './data.js';

const fileOf = (table) => path.join(DATA_DIR, `${table}.csv`);

let zip = null;

// Every CSV file and the README, which explains the columns.
export function buildZip() {
  zip ??= zipSync(
    Object.fromEntries([
      ...listTables().map((table) => [`wilayah/${table}.csv`, readFileSync(fileOf(table))]),
      ['wilayah/README.md', readFileSync('README.md')],
    ]),
    { level: 6 },
  );

  return zip;
}

export function listDownloads() {
  const files = listTables().map((table) => ({
    name: `${table}.csv`,
    href: `/csv/${table}.csv`,
    rows: loadTable(table).length,
    bytes: statSync(fileOf(table)).size,
  }));
  const rows = files.reduce((total, file) => total + file.rows, 0);

  return [{ name: 'wilayah.zip', href: '/download/wilayah.zip', rows, bytes: buildZip().length }, ...files];
}
