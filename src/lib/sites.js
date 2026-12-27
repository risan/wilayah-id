// The sister sites that a page of a region opens. A new one needs an entry here, its name and hint in `labels.js`, and
// a file for each region at `/api/wilayah/<code>.json` on its own site:
// { url: { id, en }, note?: { id, en }, figures: [{ label: { id, en }, value: { id, en } }] }.
export const SITES = [
  { id: 'apbd', origin: 'https://apbd.risanb.com' },
  { id: 'biayahidup', origin: 'https://biayahidup.risanb.com' },
];

export const hasSites = (level) => level === 'province' || level === 'regency';
export const homeOf = ({ origin }, locale) => (locale === 'id' ? `${origin}/` : `${origin}/${locale}/`);

// Null when the site has nothing about this region, such as a budget of a city in Jakarta.
export async function loadSite({ origin }, code) {
  const path = `${origin}/api/wilayah/${code}.json`;
  const response = await fetch(path);

  if (response.status === 404) {
    return null;
  }

  if (!response.ok) {
    throw new Error(`${path}: ${response.status}`);
  }

  return response.json();
}
