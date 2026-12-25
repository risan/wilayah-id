// The rows of the explorer. Runs both at build time and in the browser, so it must not import Node modules.
export const LEVELS = ['province', 'regency', 'district', 'village', 'island'];

// The first digit of a code is its part of the country.
export const ISLAND_GROUPS = ['1', '3', '5', '6', '7', '8', '9'];
export const groupOf = (code) => (code[0] === '2' ? '1' : code[0]);

// 32 is a province, 32.73 a regency, 32.73.02 a district, 32.73.02.1004 a village and 32.73.40001 an island.
const CODE_FORMATS = {
  province: /^\d\d$/,
  regency: /^\d\d\.\d\d$/,
  district: /^\d\d\.\d\d\.\d\d$/,
  village: /^\d\d\.\d\d\.\d\d\.[123]\d{3}$/,
  island: /^\d\d\.\d\d\.4\d{4}$/,
};

export const codeLevel = (code) => LEVELS.find((level) => CODE_FORMATS[level].test(code));

const VILLAGE_KINDS = { 1: 'kelurahan', 2: 'desa', 3: 'desa_adat' };

const simplify = (text) =>
  text
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .trim();

function region(code, level, name, parents, values) {
  return {
    code,
    level,
    name,
    parents,
    kind: null,
    villages: null,
    postal: null,
    area: null,
    population: null,
    group: groupOf(code),
    ...values,
  };
}

// packed.provinces and packed.regencies are arrays of values, in the order of packBase below.
export function unpackBase(packed) {
  const provinces = packed.provinces.map(([code, name, villages, area, population, point]) =>
    region(code, 'province', name, [], { villages, area, population, point }),
  );
  const names = new Map(provinces.map((province) => [province.code, province.name]));
  const regencies = packed.regencies.map(([code, name, villages, area, population, point]) =>
    region(code, 'regency', name, [names.get(code.slice(0, 2))], {
      kind: name.startsWith('Kota ') ? 'kota' : 'kabupaten',
      villages,
      area,
      population,
      point,
    }),
  );

  return [...provinces, ...regencies];
}

// Each district is [code, name, population, villages], and each village [last four digits, name, postal code, population].
export function unpackVillages(packed, base) {
  const parents = new Map(base.map((row) => [row.code, [row.name, ...row.parents]]));
  const districts = [];
  const villages = [];

  for (const [code, name, population, members] of packed) {
    const above = parents.get(code.slice(0, 5));

    districts.push(region(code, 'district', name, above, { villages: members.length, population }));

    for (const [last, village, postal, people] of members) {
      villages.push(
        region(`${code}.${last}`, 'village', village, [name, ...above], {
          kind: VILLAGE_KINDS[last[0]],
          postal,
          population: people,
        }),
      );
    }
  }

  return [...districts, ...villages];
}

// Each island is [code, name, area, inhabited].
export function unpackIslands(packed, base) {
  const parents = new Map(base.map((row) => [row.code, [row.name, ...row.parents]]));

  return packed.map(([code, name, area, inhabited]) =>
    region(code, 'island', name, parents.get(code.slice(0, 5)) ?? parents.get(code.slice(0, 2)), {
      kind: inhabited === null ? null : inhabited ? 'inhabited' : 'uninhabited',
      area,
    }),
  );
}

const texts = new WeakMap();

// Made at the first search, because there are 109,000 regions.
function textOf(row) {
  if (!texts.has(row)) {
    const name = simplify(row.name);

    texts.set(row, {
      name,
      // "Kota Bandung" is also found, and as well, by "Bandung".
      short: row.level === 'regency' ? name.replace(/^(kota|kabupaten)( administrasi)? /, '') : name,
      joined: name.replaceAll(' ', ''),
      above: ` ${simplify(row.parents.join(' '))}`,
    });
  }

  return texts.get(row);
}

// How far a row is from the words, or -1 when it does not match.
function distance(row, words, phrase) {
  const { name, short, joined, above } = textOf(row);

  if (name === phrase || short === phrase) {
    return 0;
  }

  if (short.startsWith(phrase)) {
    return 1;
  }

  let inName = 0;

  for (const word of words) {
    if (` ${name}`.includes(` ${word}`)) {
      inName += 1;
    } else if (!above.includes(` ${word}`)) {
      return joined.includes(phrase.replaceAll(' ', '')) ? 4 : -1;
    }
  }

  return inName === words.length ? 2 : inName ? 3 : 5;
}

// Finds a name with or without the names above it, a region code with or without its dots, or a postal code.
export function searchRegions(rows, query) {
  const code = query.trim();

  if (/^[\d.]*\d[\d.]*$/.test(code)) {
    const digits = code.replaceAll('.', '');
    const parts = (...ends) => ends.map((end, index) => digits.slice(ends[index - 1] ?? 0, end));
    const dotted = (list) => list.filter(Boolean).join('.');
    const start = dotted(parts(2, 4, 6, digits.length));
    // An island has five digits after its regency.
    const island = dotted(parts(2, 4, digits.length));
    const inCode = rows.filter((row) => row.code.startsWith(row.level === 'island' ? island : start));

    if (code.includes('.')) {
      return inCode;
    }

    const inPostal = rows.filter((row) => row.postal?.startsWith(code));

    // 11110 is a postal code of Jakarta, and also the start of the codes of a regency in Aceh.
    return [...new Set(code.length === 5 ? [...inPostal, ...inCode] : [...inCode, ...inPostal])];
  }

  const phrase = simplify(query);

  if (!phrase) {
    return rows;
  }

  const words = phrase.split(' ');
  const found = [];

  for (const row of rows) {
    const far = distance(row, words, phrase);

    if (far >= 0) {
      found.push([far, row]);
    }
  }

  // The rows are in the order of their level and code, and the sort keeps that order for equal distances.
  return found.sort((a, b) => a[0] - b[0]).map(([, row]) => row);
}
