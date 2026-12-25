import { intlLocale } from './i18n.js';

export const formatDate = (isoDate, locale) =>
  new Intl.DateTimeFormat(intlLocale(locale), { dateStyle: 'medium', timeZone: 'UTC' }).format(
    new Date(`${isoDate}T00:00:00Z`),
  );

export const formatNumber = (value, locale, digits = 0) =>
  value === null || value === undefined
    ? '–'
    : new Intl.NumberFormat(intlLocale(locale), { maximumFractionDigits: digits }).format(value);

// 284,973,643 is "284,97 jt" in Indonesian.
export const formatCompact = (value, locale) =>
  new Intl.NumberFormat(intlLocale(locale), { notation: 'compact', maximumSignificantDigits: 3 }).format(value);

export const formatBytes = (bytes) =>
  bytes < 1024 * 1024 ? `${Math.ceil(bytes / 1024)} KiB` : `${(bytes / (1024 * 1024)).toFixed(1)} MiB`;
