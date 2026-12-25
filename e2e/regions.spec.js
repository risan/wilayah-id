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

test('a failed download of the villages can be tried again', async ({ page }) => {
  await page.route('**/explorer/villages.json', (route) => route.abort());
  await page.goto('/daftar/?level=district');
  await expect(page.locator('.empty')).toContainText('Data tidak dapat dimuat.');
  await page.unroute('**/explorer/villages.json');
  await page.getByRole('button', { name: 'Coba lagi' }).click();
  await expect(page.locator('#count')).toHaveText('7.285 kecamatan');
});
