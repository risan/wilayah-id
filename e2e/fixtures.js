// This file is the same in saham-id, reksadana-id and fx.
import { test as base, expect } from '@playwright/test';

export const test = base.extend({
  // Tests never reach another host, such as the statistics or the error tracker, and fail on an error in the page.
  page: async ({ page, baseURL }, use) => {
    const errors = [];

    page.on('pageerror', (error) => errors.push(error.message));
    await page.route(
      (url) => url.origin !== baseURL,
      (route) => route.abort(),
    );
    await use(page);
    expect(errors).toEqual([]);
  },
  // Opens a page and waits until its scripts run.
  open: async ({ page }, use) => {
    await use(async (path = '/', size = { width: 1440, height: 900 }) => {
      await page.setViewportSize(size);
      await page.goto(path);
      await expect(page.locator('.toolbar')).toBeVisible();
      await expect(page.locator('astro-island[ssr]')).toHaveCount(0);
      await expect(page.locator('tbody .item-line a').first()).toBeVisible();
    });
  },
});

export const PHONE = { width: 390, height: 844 };

export { expect };

// Picks from a SelectBox or a ComboBox. These are lists of their own, and not a <select>.
export async function choose(box, name) {
  const page = box.page();

  // Some parts start when the reader scrolls to them.
  await box.scrollIntoViewIfNeeded();
  await expect(page.locator('astro-island[ssr]', { has: box })).toHaveCount(0);
  await box.click();
  await page.getByRole('option', { name, exact: true }).click();
}
