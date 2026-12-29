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
  await expect.poll(() => box.evaluate((field) => field.value || field.textContent.trim())).toBe(name);
}

// What a SelectBox must do for a reader without a mouse: open by a click of a screen reader, have a name, and show where
// the arrow keys are.
export async function checkSelect(box, label) {
  const page = box.page();
  const list = page.getByRole('listbox', { name: label, exact: true });

  await box.scrollIntoViewIfNeeded();
  await expect(page.locator('astro-island[ssr]', { has: box })).toHaveCount(0);

  const options = list.getByRole('option');
  const active = list.locator('[data-highlighted]');
  const moveUpFromEnd = async () => {
    // The list moves a moment after each key.
    await expect(active).toBeFocused();
    await page.keyboard.press('End');
    await expect(options.last()).toBeFocused();
    await page.keyboard.press('ArrowUp');
    await expect(options.nth(-2)).toBeFocused();
  };

  // A click with no pointer before it.
  await box.evaluate((button) => button.click());
  await moveUpFromEnd();

  const color = (element) => getComputedStyle(element).backgroundColor;

  expect(await active.evaluate(color)).not.toBe(await options.last().evaluate(color));
  await expect(active).toBeInViewport();
  await page.keyboard.press('Escape');
  await expect(list).toHaveCount(0);
  await expect(box).toBeFocused();

  await page.keyboard.press('Enter');
  await moveUpFromEnd();

  const name = (await active.textContent()).trim();

  await page.keyboard.press('Enter');
  await expect(list).toHaveCount(0);
  await expect(box).toHaveText(name);
}
