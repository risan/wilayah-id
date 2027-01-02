import { expect, test } from './fixtures.js';

// Written out here, so a mistake in SiteFamily.astro does not change what the test expects.
for (const [path, name, links] of [
  [
    '/en/',
    'More Indonesia data',
    [
      'https://biayahidup.datatins.com/en/',
      'https://sekolah.datatins.com/en/',
      'https://bencana.datatins.com/en/',
      'https://apbd.datatins.com/en/',
      'https://mbgkopdes.datatins.com/en/',
      'https://datatins.com/',
    ],
  ],
  [
    '/',
    'Data Indonesia lainnya',
    [
      'https://biayahidup.datatins.com/',
      'https://sekolah.datatins.com/',
      'https://bencana.datatins.com/',
      'https://apbd.datatins.com/',
      'https://mbgkopdes.datatins.com/',
      'https://datatins.com/id/',
    ],
  ],
]) {
  test(`the footer of ${path} links to the sister sites`, async ({ page }) => {
    await page.goto(path);
    const family = page.getByRole('navigation', { name, exact: true }).getByRole('link');
    await expect(family).toHaveCount(links.length);
    expect(await family.evaluateAll((items) => items.map(({ href }) => href))).toEqual(links);
  });
}
