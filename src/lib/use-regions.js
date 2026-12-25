// The regions of both explorers. The provinces and regencies come with the page, and the rest is loaded once when needed.
import { computed, shallowRef } from 'vue';
import { searchRegions, unpackBase, unpackIslands, unpackVillages } from './regions.js';

const FILES = { village: '/explorer/villages.json', island: '/explorer/islands.json' };
const SUGGESTIONS = 8;

export function useRegions(packed, labels) {
  const base = unpackBase(packed);
  const loaded = shallowRef({});
  // { file: true } for the files that did not load.
  const failed = shallowRef({});
  const loading = {};
  const fileOf = (level) => (level === 'district' ? 'village' : level);
  const isReady = (level) => !FILES[fileOf(level)] || Boolean(loaded.value[fileOf(level)]);
  const hasFailed = (level) => Boolean(failed.value[fileOf(level)]);
  // A search looks in all levels.
  const isSearchReady = computed(() => isReady('village') && isReady('island'));
  const hasSearchFailed = computed(() => hasFailed('village') || hasFailed('island'));
  const regions = computed(() => [...base, ...(loaded.value.village ?? []), ...(loaded.value.island ?? [])]);

  // After a failure, the next call tries again.
  function load(level) {
    const file = fileOf(level);

    loading[file] ??= (async () => {
      failed.value = { ...failed.value, [file]: false };

      try {
        const response = await fetch(FILES[file]);

        if (!response.ok) {
          throw new Error(`${FILES[file]}: ${response.status}`);
        }

        const unpack = file === 'village' ? unpackVillages : unpackIslands;
        const list = unpack(await response.json(), base);

        loaded.value = { ...loaded.value, [file]: list };
      } catch (error) {
        console.warn(error);
        delete loading[file];
        failed.value = { ...failed.value, [file]: true };
      }
    })();
  }

  function loadAll() {
    load('village');
    load('island');
  }

  // The best matches of a search in every level, for the search menu.
  const suggest = (found) =>
    found.slice(0, SUGGESTIONS).map((region) => ({
      code: region.code,
      name: region.name,
      detail: region.parents.join(', ') || labels.country,
      tag: region.postal ?? labels.tags[region.level],
    }));

  return {
    base,
    regions,
    isReady,
    hasFailed,
    isSearchReady,
    hasSearchFailed,
    load,
    loadAll,
    search: searchRegions,
    suggest,
  };
}

// Districts, villages and islands are rows on the page of their regency.
export function pageHref(code, hrefBase) {
  // Some islands only have a province.
  const page = code.slice(0, 5).replace(/\.00$/, '');

  return code === page ? `${hrefBase}${page}/` : `${hrefBase}${page}/#${code}`;
}
