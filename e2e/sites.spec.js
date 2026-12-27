import { PHONE, expect, test } from './fixtures.js';

const facts = (name) => ({
  url: { id: `https://apbd.risanb.com/daerah/${name}/`, en: `https://apbd.risanb.com/en/daerah/${name}/` },
  note: { id: 'Realisasi 2025', en: 'Actual numbers of 2025' },
  figures: [{ label: { id: 'Belanja', en: 'Spending' }, value: { id: 'Rp6,96 triliun', en: 'Rp6.96 trillion' } }],
});
// The real sites are never asked.
const serve = (page, answers) =>
  page.route('https://*.risanb.com/api/wilayah/*.json', (route) => {
    const json = answers[new URL(route.request().url()).pathname.slice('/api/wilayah/'.length, -'.json'.length)];

    return route.fulfill({
      status: json ? 200 : 404,
      headers: { 'Access-Control-Allow-Origin': '*' },
      json: json ?? {},
    });
  });
const card = (page, name) => page.locator('.sites').getByRole('link', { name });

test('the page of a region shows the numbers of the other sites, in the language of the reader', async ({ page }) => {
  await serve(page, { 32.04: facts('kab-bandung') });
  await page.goto('/kode/32.04/');
  await expect(card(page, 'APBD')).toContainText('Rp6,96 triliun');
  await expect(card(page, 'APBD')).toHaveAttribute('href', 'https://apbd.risanb.com/daerah/kab-bandung/');

  await page.goto('/en/kode/32.04/');
  await expect(card(page, 'APBD')).toContainText('Rp6.96 trillion');
  await expect(card(page, 'APBD')).toHaveAttribute('href', 'https://apbd.risanb.com/en/daerah/kab-bandung/');
});

test('the map opens each site, and shows the numbers of the region that is open', async ({ page }) => {
  const asked = [];

  page.on('request', (request) => request.url().includes('/api/wilayah/') && asked.push(request.url()));
  await serve(page, { 32: facts('jawa-barat') });
  await page.goto('/');
  // Before the scripts start, a region is a link to its page.
  await expect(page.locator('.maplibregl-canvas')).toBeVisible();
  await expect(card(page, 'Biaya Hidup')).toHaveAttribute('href', 'https://biayahidup.risanb.com/');
  expect(asked).toEqual([]);

  await page.getByRole('link', { name: /^Jawa Barat/ }).click();
  await expect(card(page, 'APBD')).toHaveAttribute('href', 'https://apbd.risanb.com/daerah/jawa-barat/');

  // Bandung has no file here, so the numbers of its province must be gone.
  await page.getByRole('link', { name: /^Kota Bandung 32\.73/ }).click();
  await expect(card(page, 'APBD')).toHaveAttribute('href', 'https://apbd.risanb.com/');
  await expect(card(page, 'APBD')).not.toContainText('Rp');

  await page.getByRole('link', { name: /^Coblong/ }).click();
  await expect(page.locator('.sites')).toHaveCount(0);
});

test('a site that does not answer keeps its link', async ({ page }) => {
  await page.setViewportSize(PHONE);
  await page.goto('/kode/32.04/');
  await expect(card(page, 'Biaya Hidup')).toHaveAttribute('href', 'https://biayahidup.risanb.com/');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(PHONE.width);
});
