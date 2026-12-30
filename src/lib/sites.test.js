import assert from 'node:assert/strict';
import test from 'node:test';
import { isGood } from './sites.js';

const site = { origin: 'https://apbd.datatins.com' };
const both = (text) => ({ id: text, en: text });
const facts = {
  code: '32.04',
  url: both('https://apbd.datatins.com/daerah/kab-bandung/'),
  figures: [{ label: both('Belanja'), value: both('Rp7') }],
};

test('a file about this region, with all its texts, is good', () => {
  assert.ok(isGood(site, '32.04', facts));
  assert.ok(isGood(site, '32.04', { ...facts, note: both('2025') }));
});

test('any other file is not', () => {
  assert.ok(!isGood(site, '32.73', facts));

  for (const wrong of [
    null,
    {},
    { ...facts, url: undefined },
    { ...facts, url: both('') },
    { ...facts, url: both('/daerah/') },
    { ...facts, url: both('https://apbd.datatins.com.example.org/') },
    { ...facts, url: { id: facts.url.id } },
    { ...facts, note: 'text' },
    { ...facts, figures: undefined },
    { ...facts, figures: [null] },
    { ...facts, figures: [{ label: both('Belanja') }] },
  ]) {
    assert.ok(!isGood(site, '32.04', wrong), JSON.stringify(wrong));
  }
});
