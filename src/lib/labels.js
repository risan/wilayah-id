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
