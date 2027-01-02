// The sister sites that a page of a region opens. A new one needs an entry here, its name and hint in `labels.js`, and
// a file for each region at `/api/wilayah/<code>.json` on its own site:
// { code, url: { id, en }, note?: { id, en }, figures: [{ label: { id, en }, value: { id, en } }] }.
export const SITES = [
  { id: 'apbd', origin: 'https://apbd.datatins.com' },
  { id: 'biayahidup', origin: 'https://biayahidup.datatins.com' },
  { id: 'bencana', origin: 'https://bencana.datatins.com' },
  { id: 'sekolah', origin: 'https://sekolah.datatins.com' },
  { id: 'mbgkopdes', origin: 'https://mbgkopdes.datatins.com' },
];

export const hasSites = (level) => level === 'province' || level === 'regency';
export const homeOf = ({ origin }, locale) => (locale === 'id' ? `${origin}/` : `${origin}/${locale}/`);

const isText = (text) => ['id', 'en'].every((locale) => typeof text?.[locale] === 'string' && text[locale] !== '');

// A file that is wrong must not break the page, or show the numbers of another region.
export const isGood = ({ origin }, code, facts) =>
  facts?.code === code &&
  isText(facts.url) &&
  Object.values(facts.url).every((url) => url.startsWith(`${origin}/`)) &&
  (facts.note === undefined || isText(facts.note)) &&
  Array.isArray(facts.figures) &&
  facts.figures.every((figure) => isText(figure?.label) && isText(figure.value));

// Null when the site has nothing about this region, such as a budget of a city in Jakarta.
export async function loadSite(site, code) {
  const path = `${site.origin}/api/wilayah/${code}.json`;
  const response = await fetch(path);

  if (response.status === 404) {
    return null;
  }

  if (!response.ok) {
    throw new Error(`${path}: ${response.status}`);
  }

  const facts = await response.json();

  if (!isGood(site, code, facts)) {
    throw new Error(`${path}: not in the form that this page needs`);
  }

  return facts;
}
