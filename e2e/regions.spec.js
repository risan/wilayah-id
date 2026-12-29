import { expect, test } from './fixtures.js';

const firstRow = (page) => page.locator('tbody .item-line a').first();

test('a village is found by its name, its code and its postal code, and opens on its regency page', async ({
  page,
}) => {
  await page.goto('/daftar/');
  await page.locator('#q').fill('dago bandung');
  const option = page.getByRole('option').filter({ hasText: '32.73.02.1004' });

  await expect(option).toContainText('Dago');
  await expect(page.locator('.empty')).toContainText('Desa/Kelurahan 1');

  for (const query of ['32.73.02.1004', '3273021004']) {
    await page.locator('#q').fill(query);
    await expect(page.getByRole('option')).toHaveCount(1);
  }

  await page.locator('#q').fill('40135');
  await expect(option).toContainText('40135');
  await option.click();
  await expect(page).toHaveURL(/\/kode\/32\.73\/#32\.73\.02\.1004$/);
  await expect(page.locator('tr:target')).toContainText('Dago');
  await expect(page.locator('tr:target')).toBeInViewport();
});

test('every level shows its regions, and the address keeps the level, the words and the page', async ({ page }) => {
  await page.goto('/daftar/?level=village&group=9&page=3');
  await expect(page.locator('#count')).not.toHaveText('Memuat data…');
  await expect(page.locator('.pager')).toContainText('3');
  await expect(page).toHaveURL(/page=3/);
  await expect(firstRow(page)).toHaveAttribute('href', /^\/kode\/9/);

  await page.goto('/en/daftar/?level=island&q=sebatik');
  await expect(firstRow(page)).toHaveText(/Sebatik/);
  await expect(firstRow(page)).toHaveAttribute('href', /^\/en\/kode\/65\.\d\d\/#65\.\d\d\.4\d{4}$/);
});

// Holds back the scripts of the page until the returned function is called.
async function holdScripts(page) {
  let start;
  const started = new Promise((resolve) => {
    start = resolve;
  });

  await page.route(/\/_astro\/(Map)?Explorer[^/]*\.js$/, async (route) => {
    await started;
    await route.continue();
  });

  return async () => {
    await expect(page.locator('astro-island[ssr]')).toHaveCount(1);
    start();
    await expect(page.locator('astro-island[ssr]')).toHaveCount(0);
  };
}

for (const path of ['/', '/daftar/']) {
  test(`words typed before the scripts start are searched on ${path}`, async ({ page }) => {
    const start = await holdScripts(page);

    await page.goto(path, { waitUntil: 'commit' });
    await page.locator('#q').fill('40135');
    await start();
    await expect(page.locator('#q')).toHaveValue('40135');
    await expect(page.getByRole('option').first()).toContainText('40135');
  });
}

for (const path of ['/', '/daftar/']) {
  test(`the results of a search keep their height and the focus on ${path}`, async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 360 });
    await page.goto(path);
    await expect(page.locator('astro-island[ssr]')).toHaveCount(0);
    await page.locator('#q').fill('bandung');

    const results = page.getByRole('option');

    await expect(results).toHaveCount(8);
    // In a list that does not fit, two lines of text must not be squeezed into a lower row.
    expect(await results.evaluateAll((all) => all.filter((row) => row.scrollHeight > row.clientHeight))).toEqual([]);

    // A click beside a result moves the focus to the list. There, the key of the search box and of Firefox does nothing.
    const isDone = await page.getByRole('listbox').evaluate((list) => {
      list.focus();

      return !list.dispatchEvent(new KeyboardEvent('keydown', { key: '/', bubbles: true, cancelable: true }));
    });

    expect(isDone).toBe(true);
    await expect(page.locator('#q')).not.toBeFocused();
  });
}

test('a reader who is in the search box before the scripts start can search', async ({ page }) => {
  const start = await holdScripts(page);

  await page.goto('/', { waitUntil: 'commit' });
  await page.locator('#q').focus();
  await start();
  await page.keyboard.type('40135');
  await expect(page.getByRole('option').first()).toContainText('40135');
});

test('words that the browser restores with the address do not open the menu', async ({ page }) => {
  const start = await holdScripts(page);

  await page.goto('/daftar/?level=island&q=sebatik', { waitUntil: 'commit' });
  await page.locator('#q').evaluate((input) => {
    input.value = 'sebatik';
  });
  await start();
  await expect(firstRow(page)).toHaveText(/Sebatik/);
  await expect(page.locator('.picker-list')).toHaveCount(0);
});

test('a failed download of the villages can be tried again', async ({ page }) => {
  await page.route('**/explorer/villages.json', (route) => route.abort());
  await page.goto('/daftar/?level=district');
  await expect(page.locator('.empty')).toContainText('Data tidak dapat dimuat.');
  await page.unroute('**/explorer/villages.json');
  await page.getByRole('button', { name: 'Coba lagi' }).click();
  await expect(page.locator('#count')).toHaveText('7.285 kecamatan');
});

test('the back button restores the list', async ({ page }) => {
  await page.goto('/daftar/?level=village&group=9&page=3');
  await expect(firstRow(page)).toHaveAttribute('href', /^\/kode\/9/);
  const href = await firstRow(page).getAttribute('href');

  await firstRow(page).click();
  await expect(page).toHaveURL(/\/kode\/9/);
  await page.goBack();
  await expect(page).toHaveURL(/level=village/);
  await expect(page).toHaveURL(/page=3/);
  await expect(firstRow(page)).toHaveAttribute('href', href);
});

test('provinces, both languages and a missing page have their own page', async ({ page }) => {
  await page.goto('/kode/32/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Jawa Barat');
  await page.goto('/en/kode/32.73/');
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Kota Bandung');
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  expect((await page.goto('/kode/99.99/')).status()).toBe(404);
});

test('the JSON API keeps codes as text and unknown values as null', async ({ request }) => {
  const get = async (path) => (await request.get(path)).json();
  const regencies = await get('/api/regencies/11.json');
  const islands = await get('/api/islands/82.04.json');
  const borders = await get('/api/borders/32.73.json');

  expect(await get('/api/provinces.json')).toHaveLength(38);
  expect(regencies.map(({ code }) => code)).toContain('11.10');
  expect(islands.some(({ lat, lng }) => lat === null && lng === null)).toBe(true);
  expect(borders.type).toBe('Topology');
  expect(borders.objects.villages.geometries).toHaveLength(151);
  expect((await request.get('/api/islands/32.73.json')).status()).toBe(404);

  const csv = await (await request.get('/csv/regencies.csv')).text();

  expect(csv).toContain('\n11.10,');
});
