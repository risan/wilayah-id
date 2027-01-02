import { localizeHref } from './i18n.js';
import * as m from '../paraglide/messages.js';

export const kindLabels = () => ({
  kabupaten: m.kind_kabupaten(),
  kota: m.kind_kota(),
  kelurahan: m.kind_kelurahan(),
  desa: m.kind_desa(),
  desa_adat: m.kind_desa_adat(),
  inhabited: m.kind_inhabited(),
  uninhabited: m.kind_uninhabited(),
});

export const siteLabels = (locale) => ({
  locale,
  title: m.sites_title(),
  sites: {
    apbd: { name: 'APBD', hint: m.site_apbd() },
    biayahidup: { name: 'Biaya Hidup', hint: m.site_biayahidup() },
    bencana: { name: 'Bencana', hint: m.site_bencana() },
    sekolah: { name: 'Sekolah', hint: m.site_sekolah() },
    mbgkopdes: { name: 'MBG & Kopdes', hint: m.site_mbgkopdes() },
  },
});

// What the map and the list both show.
export const regionLabels = (locale) => ({
  locale,
  hrefBase: localizeHref('/kode/11/', locale).replace('11/', ''),
  search: m.search_label(),
  placeholder: m.search_placeholder(),
  clearSearch: m.clear_search(),
  levels: {
    province: m.level_province(),
    regency: m.level_regency(),
    district: m.level_district(),
    village: m.level_village(),
    island: m.level_island(),
  },
  // One region in the search menu.
  tags: {
    province: m.one_province(),
    regency: m.one_regency(),
    district: m.one_district(),
    village: m.one_village(),
    island: m.one_island(),
  },
  counts: {
    province: m.count_province({ count: '{count}' }),
    regency: m.count_regency({ count: '{count}' }),
    district: m.count_district({ count: '{count}' }),
    village: m.count_village({ count: '{count}' }),
    island: m.count_island({ count: '{count}' }),
  },
  kinds: kindLabels(),
  country: 'Indonesia',
  columns: {
    code: m.col_code(),
    name: m.col_name(),
    place: m.col_place(),
    kind: m.col_kind(),
    postal: m.col_postal(),
    villages: m.col_villages(),
    area: m.col_area(),
    population: m.col_population(),
  },
  loading: m.loading(),
  failed: m.load_failed(),
  retry: m.retry(),
  noMatches: m.no_matches(),
});
