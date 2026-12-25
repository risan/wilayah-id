import assert from 'node:assert/strict';
import { test } from 'node:test';
import { parseCsv, toCsv } from './csv.js';

test('a CSV file keeps its quotes, commas, empty cells and zeros', () => {
  const rows = [
    ['11.10', 'Rantau, "Baru"', ''],
    ['11.20', '', '0'],
  ];
  const text = toCsv(['code', 'name', 'note'], rows);

  assert.equal(text, 'code,name,note\n11.10,"Rantau, ""Baru""",\n11.20,,0\n');
  assert.deepEqual(
    parseCsv(text).map((row) => Object.values(row)),
    rows,
  );
});
