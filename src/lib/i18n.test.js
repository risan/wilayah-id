import assert from 'node:assert/strict';
import { test } from 'node:test';
import { localizeHref, unlocalizedPath } from './i18n.js';

test('page links get the locale prefix and file links do not', () => {
  assert.equal(localizeHref('/kode/11.01/', 'en'), '/en/kode/11.01/');
  assert.equal(localizeHref('/kode/11.01/#11.01.02', 'en'), '/en/kode/11.01/#11.01.02');
  assert.equal(localizeHref('/', 'en'), '/en/');
  assert.equal(localizeHref('/api/villages/11.01.02.json', 'en'), '/api/villages/11.01.02.json');
  assert.equal(localizeHref('/kode/11.01/', 'id'), '/kode/11.01/');
  assert.equal(unlocalizedPath('/en/api/'), '/api/');
});
