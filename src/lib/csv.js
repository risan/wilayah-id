// Runs both at build time and in the browser, so it must not import Node modules.
export function parseCsv(text) {
  const rows = [];
  let row = [];

  for (const [, quoted, plain, end] of text.matchAll(/(?:"((?:[^"]|"")*)"|([^",\n]*))(,|\n|$)/g)) {
    row.push(quoted === undefined ? plain : quoted.replaceAll('""', '"'));

    if (end !== ',') {
      rows.push(row);
      row = [];
    }
  }

  // The end of the text gives one more, empty, match.
  rows.pop();

  const [header, ...lines] = rows;

  return lines.map((line) => Object.fromEntries(header.map((name, index) => [name, line[index]])));
}

const csvCell = (value) => {
  const text = String(value ?? '');

  return /[",\n]/.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
};

export const toCsv = (header, rows) => `${[header, ...rows].map((row) => row.map(csvCell).join(',')).join('\n')}\n`;
