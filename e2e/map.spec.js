import { PHONE, expect, test } from './fixtures.js';

// The tests never reach the base map, so they also prove that the map works without it.
const heading = (page) => page.getByRole('heading', { level: 1 });

test('a reader goes from the country to a village, and back', async ({ page }) => {
  await page.goto('/');
  await expect(page.locator('.maplibregl-canvas')).toBeVisible();
  await page.getByRole('link', { name: /^Jawa Barat/ }).click();
  await page.getByRole('link', { name: /^Kota Bandung 32\.73/ }).click();
  await page.getByRole('link', { name: /^Coblong/ }).click();
  await page.getByRole('link', { name: /^Dago/ }).click();
  await expect(heading(page)).toHaveText('Dago');
  await expect(page).toHaveURL(/\?kode=32\.73\.02\.1004$/);
  await expect(page.locator('.facts')).toContainText('40135');
  await expect(page.getByRole('link', { name: 'Lihat semua data' })).toHaveAttribute(
    'href',
    '/kode/32.73/#32.73.02.1004',
  );
  await page.goBack();
  await expect(heading(page)).toHaveText('Coblong');
  await page.locator('.map-panel .crumbs').getByText('Indonesia').click();
  await expect(heading(page)).toHaveText('Peta wilayah Indonesia');
});

test('a click on the map opens the region under the pointer', async ({ page }) => {
  await page.goto('/?kode=51');
  await expect(heading(page)).toHaveText('Bali');
  // The map moves to Bali first. Its middle is on the island then.
  await expect(async () => {
    const box = await page.locator('.maplibregl-canvas').boundingBox();

    await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
    await expect(page).toHaveURL(/\?kode=51\.\d\d$/, { timeout: 500 });
  }).toPass();
  await expect(heading(page)).toHaveText(/^(Kabupaten|Kota) /);
});

test('the search finds a postal code and an island on the map', async ({ page }) => {
  await page.goto('/en/');
  await page.locator('#q').fill('40135');
  await page.getByRole('option').first().click();
  await expect(heading(page)).toHaveText('Dago');
  await page.locator('#q').fill('sebatik');
  await page.getByRole('option', { name: /65\.03\.40018/ }).click();
  await expect(heading(page)).toHaveText('Pulau Sebatik');
  await expect(page.locator('.facts')).toContainText('Inhabited');
});

test('a phone shows the map above the list, and nothing is wider than the screen', async ({ page }) => {
  await page.setViewportSize({ ...PHONE, width: 320 });
  await page.goto('/?kode=32.73');
  await expect(heading(page)).toHaveText('Kota Bandung');

  const map = await page.locator('.map-view').boundingBox();
  const panel = await page.locator('.map-panel').boundingBox();

  expect(panel.y).toBeGreaterThanOrEqual(map.y + map.height - 1);
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBe(
    0,
  );
});

test('an unknown code shows the country', async ({ page }) => {
  await page.goto('/?kode=99.99');
  await expect(heading(page)).toHaveText('Peta wilayah Indonesia');
});
