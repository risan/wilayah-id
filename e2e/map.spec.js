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

// The middle of the map is on the region, as soon as the borders are there.
async function clickMap(page, address) {
  await expect(async () => {
    const box = await page.locator('.maplibregl-canvas').boundingBox();

    await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
    await expect(page).toHaveURL(address, { timeout: 500 });
  }).toPass();
}

test('the panel shows the emblem of a province or regency, and none for the country', async ({ page }) => {
  const asked = [];

  page.on('request', (request) => {
    const { pathname } = new URL(request.url());

    if (pathname.startsWith('/logos/')) {
      asked.push(pathname);
    }
  });

  await page.goto('/');
  await expect(page.locator('.map-panel .panel-logo')).toHaveCount(0);
  expect(asked).toEqual([]);

  await page.goto('/?kode=32');
  await expect(page.locator('.map-panel .panel-logo')).toHaveAttribute('src', '/logos/32.png');
  await expect(page.locator('.map-panel .panel-logo')).toHaveAttribute('alt', 'Lambang Jawa Barat');
  await expect.poll(() => asked).toEqual(['/logos/32.webp']);

  await page.goto('/?kode=32.73.02');
  await expect(page.locator('.map-panel .panel-logo')).toHaveCount(0);
});

test('a click on the map opens the region under the pointer', async ({ page }) => {
  // A click while the map still moves would stop it halfway.
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/?kode=51');
  await expect(heading(page)).toHaveText('Bali');
  await clickMap(page, /\?kode=51\.\d\d$/);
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

test('the map works on a phone without Map.groupBy', async ({ page }) => {
  await page.setViewportSize(PHONE);
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.addInitScript(() => {
    delete Map.groupBy;
  });
  await page.goto('/?kode=32.73');
  await expect(page.getByRole('heading', { level: 1 })).toHaveText('Kota Bandung');
  await clickMap(page, /\?kode=32\.73\.\d\d$/);
  await page.goto('/?kode=32.73.02');
  await expect(page.locator('.map-panel').getByRole('link', { name: /32\.73\.02\.\d{4}/ })).toHaveCount(6);
});

test('an unknown code shows the country', async ({ page }) => {
  // The last ones have a correct form, so only the files of the regency tell that they do not exist.
  for (const code of ['99.99', '32.00', '32.00.01.1001', '32.73abc', '32.73.99', '32.73.02.1999', '32.73.40001']) {
    await page.goto(`/?kode=${code}`);
    await expect(heading(page), code).toHaveText('Peta wilayah Indonesia');
    await expect(page.locator('.region-list li'), code).toHaveCount(38);
    await expect(page.getByRole('alert'), code).toHaveCount(0);
  }
});

test('an island without a regency, and one smaller than a hectare', async ({ page }) => {
  await page.goto('/?kode=35.00.40001');
  await expect(heading(page)).toHaveText('Pulau Madura');
  await expect(page.locator('.region-list li')).toHaveCount(38);
  await page.goto('/?kode=11.01.40001');
  await expect(page.locator('.facts')).toContainText('0,0006');
});

test('the same region again adds no step to the history', async ({ page }) => {
  await page.goto('/?kode=32.73.02');
  await page.getByRole('link', { name: /^Dago/ }).click();
  await page.getByRole('link', { name: /^Dago/ }).click();
  await page.goBack();
  await expect(heading(page)).toHaveText('Coblong');
});

test('the list and the search work without WebGL', async ({ page }) => {
  await page.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null;
  });
  await page.goto('/');
  await expect(page.locator('.map-message')).toBeVisible();
  await page.getByRole('link', { name: /^Jawa Barat/ }).click();
  await expect(heading(page)).toHaveText('Jawa Barat');
  await page.locator('#q').fill('40135');
  await page.getByRole('option').first().click();
  await expect(heading(page)).toHaveText('Dago');
});

test('a base map that never answers does not keep the map empty', async ({ page }) => {
  await page.route('https://tiles.openfreemap.org/**', () => {});
  await page.goto('/?kode=51');
  await expect(page.locator('.maplibregl-canvas')).toBeVisible({ timeout: 8000 });
});

test('a failed download can be tried again, and each file is asked for once', async ({ page }) => {
  const asked = [];

  page.on('request', (request) => asked.push(new URL(request.url()).pathname));
  await page.goto('/?kode=32.73');
  await expect(page.locator('.region-list li')).toHaveCount(30);
  expect(asked.filter((path) => path.startsWith('/api/borders/')).sort()).toEqual([
    '/api/borders/32.73.json',
    '/api/borders/regencies.json',
  ]);

  await page.route('**/api/borders/32.04.json', (route) => route.abort());
  await page.goto('/?kode=32.04');
  await expect(page.getByRole('alert')).toContainText('Data tidak dapat dimuat.');
  await page.unroute('**/api/borders/32.04.json');
  await page.getByRole('button', { name: 'Coba lagi' }).click();
  await expect(page.locator('.region-list li')).toHaveCount(31);
});

test('a search says when its data did not load, also when only one file failed', async ({ page }) => {
  await page.route('**/explorer/villages.json', (route) => route.abort());
  await page.goto('/');
  await page.locator('#q').fill('40135');
  await expect(page.locator('.picker-list')).toContainText('Data tidak dapat dimuat.');
  await page.unroute('**/explorer/villages.json');
  await page.locator('.picker-list').getByRole('button', { name: 'Coba lagi' }).click();
  await expect(page.getByRole('option').first()).toContainText('40135');
});

test('the tip of a region near the bottom stays inside the map', async ({ page }) => {
  // Yogyakarta is as high as the map.
  await page.goto('/?kode=34');
  await expect(heading(page)).toContainText('Yogyakarta');
  const tip = page.locator('.map-tip');
  const box = await page.locator('.map-view').boundingBox();

  await expect(async () => {
    for (const part of [0.4, 0.5, 0.6, 0.7]) {
      await page.mouse.move(box.x + box.width * part, box.y + box.height - 80);

      if (await tip.isVisible()) {
        return;
      }
    }

    throw new Error('No region is under the pointer yet.');
  }).toPass();
  const { y, height } = await tip.boundingBox();

  expect(y).toBeLessThan(box.y + box.height - 80);
  expect(y + height).toBeLessThanOrEqual(box.y + box.height);
});
