import { PHONE, expect, test } from './fixtures.js';

const APBD = 'apbd.datatins.com';
const LIVING = 'biayahidup.datatins.com';
const DISASTERS = 'bencana.datatins.com';
const SCHOOLS = 'sekolah.datatins.com';

const factsOf = (host, code, value) => ({
  code,
  url: { id: `https://${host}/${code}/`, en: `https://${host}/en/${code}/` },
  figures: [
    {
      label: { id: 'Upah bersih rata-rata, Feb 2026', en: 'Average net wage, Feb 2026' },
      value: { id: value, en: `${value} EN` },
    },
    {
      label: { id: 'Inflasi 1 tahun, Nov 2026', en: 'Inflation in a year, Nov 2026' },
      value: { id: '2,65%', en: '2.65%' },
    },
  ],
});

// The real sites are never asked. `answers` has a body, or a function that gives one, for each host and code.
const serve = (page, answers) =>
  page.route('https://*.datatins.com/api/wilayah/*.json', async (route) => {
    const { hostname, pathname } = new URL(route.request().url());
    const answer = answers[`${hostname} ${pathname.slice('/api/wilayah/'.length, -'.json'.length)}`];
    const json = typeof answer === 'function' ? await answer() : answer;

    await route.fulfill({
      status: json ? 200 : 404,
      headers: { 'Access-Control-Allow-Origin': '*' },
      json: json ?? {},
    });
  });
const card = (page, name) => page.locator('.sites').getByRole('link', { name });

test('the page of a region shows the numbers of each site, in the language of the reader', async ({ page }) => {
  await serve(page, {
    [`${APBD} 32.04`]: factsOf(APBD, '32.04', 'Rp1'),
    [`${LIVING} 32.04`]: factsOf(LIVING, '32.04', 'Rp2'),
    [`${DISASTERS} 32.04`]: factsOf(DISASTERS, '32.04', '89'),
    // As the site gives it: its pages have a name in the address, and not the code.
    [`${SCHOOLS} 32.04`]: {
      code: '32.04',
      url: { id: `https://${SCHOOLS}/daerah/kab-bandung/`, en: `https://${SCHOOLS}/en/daerah/kab-bandung/` },
      figures: [{ label: { id: 'Jumlah sekolah', en: 'Schools' }, value: { id: '6.044', en: '6,044' } }],
    },
  });
  await page.goto('/kode/32.04/');
  await expect(card(page, 'APBD')).toContainText('Rp1');
  await expect(card(page, 'APBD')).toHaveAttribute('href', `https://${APBD}/32.04/`);
  await expect(card(page, 'Biaya Hidup')).toContainText('Rp2');
  await expect(card(page, 'Biaya Hidup')).toHaveAttribute('href', `https://${LIVING}/32.04/`);
  await expect(card(page, 'Bencana')).toContainText('89');
  await expect(card(page, 'Bencana')).toHaveAttribute('href', `https://${DISASTERS}/32.04/`);
  await expect(card(page, 'Sekolah')).toContainText('Jumlah sekolah6.044');
  await expect(card(page, 'Sekolah')).toHaveAttribute('href', `https://${SCHOOLS}/daerah/kab-bandung/`);

  await page.goto('/en/kode/32.04/');
  await expect(card(page, 'APBD')).toContainText('Rp1 EN');
  await expect(card(page, 'APBD')).toHaveAttribute('href', `https://${APBD}/en/32.04/`);
  await expect(card(page, 'Sekolah')).toContainText('Schools6,044');
  await expect(card(page, 'Sekolah')).toHaveAttribute('href', `https://${SCHOOLS}/en/daerah/kab-bandung/`);

  // This site has no numbers of a province.
  const none = page.waitForResponse(`https://${SCHOOLS}/api/wilayah/32.json`);

  await page.goto('/en/kode/32/');
  await (await none).finished();
  await expect(card(page, 'Sekolah')).toHaveAttribute('href', `https://${SCHOOLS}/en/`);
  await expect(card(page, 'Sekolah').locator('dl')).toHaveCount(0);
});

test('the map opens each site, and never shows the numbers of the region before', async ({ page }) => {
  const asked = [];
  let answer;
  const held = new Promise((resolve) => {
    answer = resolve;
  });

  page.on('request', (request) => request.url().includes('/api/wilayah/') && asked.push(request.url()));
  await serve(page, {
    [`${APBD} 32`]: factsOf(APBD, '32', 'Rp1'),
    [`${LIVING} 32`]: () => held,
    [`${LIVING} 32.73`]: factsOf(LIVING, '32.73', 'Rp3'),
  });
  await page.goto('/');
  // Before the scripts start, a region is a link to its page.
  await expect(page.locator('.maplibregl-canvas')).toBeVisible();
  await expect(card(page, 'Biaya Hidup')).toHaveAttribute('href', `https://${LIVING}/`);
  expect(asked).toEqual([]);

  // One site is slow, and the other one does not wait for it.
  await page.getByRole('link', { name: /^Jawa Barat/ }).click();
  await expect(card(page, 'APBD')).toContainText('Rp1');
  await expect(card(page, 'Biaya Hidup')).toHaveAttribute('href', `https://${LIVING}/`);

  await page.getByRole('link', { name: /^Kota Bandung 32\.73/ }).click();
  await expect(card(page, 'Biaya Hidup')).toContainText('Rp3');
  await expect(card(page, 'APBD')).toHaveAttribute('href', `https://${APBD}/`);
  await expect(card(page, 'APBD')).not.toContainText('Rp');

  const late = page.waitForResponse(`https://${LIVING}/api/wilayah/32.json`);

  answer(factsOf(LIVING, '32', 'Rp2'));
  await (await late).finished();
  await expect(card(page, 'Biaya Hidup')).toContainText('Rp3');
  await expect(card(page, 'Biaya Hidup')).not.toContainText('Rp2');

  await page.getByRole('link', { name: /^Coblong/ }).click();
  await expect(page.locator('.sites')).toHaveCount(0);
});

test('a site with a wrong file keeps its link, and the other site its numbers', async ({ page }) => {
  await serve(page, { [`${LIVING} 32.04`]: factsOf(LIVING, '32.04', 'Rp2') });

  for (const wrong of [{ code: '32.04' }, factsOf(APBD, '32.73', 'Rp1')]) {
    await page.route(`https://${APBD}/api/wilayah/*.json`, (route) =>
      route.fulfill({ headers: { 'Access-Control-Allow-Origin': '*' }, json: wrong }),
    );

    const warned = page.waitForEvent('console', (message) => message.text().includes('not in the form'));

    await page.goto('/kode/32.04/');
    await warned;
    await expect(card(page, 'Biaya Hidup')).toContainText('Rp2');
    await expect(card(page, 'APBD')).toHaveAttribute('href', `https://${APBD}/`);
    await expect(card(page, 'APBD')).not.toContainText('Rp');
  }
});

test('the numbers fit on a phone, and a site that does not answer keeps its link', async ({ page }) => {
  await page.setViewportSize({ ...PHONE, width: 320 });
  await page.goto('/kode/32.04/');
  await expect(card(page, 'Biaya Hidup')).toHaveAttribute('href', `https://${LIVING}/`);

  await serve(page, { [`${APBD} 32.04`]: factsOf(APBD, '32.04', 'Rp3.712.133') });
  await page.reload();
  await expect(card(page, 'APBD')).toContainText('Rp3.712.133');
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(320);
});
