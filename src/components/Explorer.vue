<script setup>
import { computed, onMounted, onUnmounted, ref, shallowRef, watch } from 'vue';
import { getCoreRowModel, getPaginationRowModel, getSortedRowModel, useVueTable } from '@tanstack/vue-table';
import GridIntro from './GridIntro.vue';
import GridPager from './GridPager.vue';
import RegionCell from './RegionCell.vue';
import RegionSearch from './RegionSearch.vue';
import SegFilter from './SegFilter.vue';
import SortButton from './SortButton.vue';
import SortPicker from './SortPicker.vue';
import StatStrip from './StatStrip.vue';
import { toCsv } from '../lib/csv.js';
import { formatNumber } from '../lib/format.js';
import { icon } from '../lib/icons.js';
import { LEVELS, searchRegions, unpackBase, unpackIslands, unpackVillages } from '../lib/regions.js';
import { openRow, useGrid } from '../lib/use-grid.js';

const { packed, groups, labels } = defineProps({
  // The provinces and regencies. The other levels are loaded when they are needed.
  packed: { type: Object, required: true },
  // The parts of the country in the strip.
  groups: { type: Array, required: true },
  labels: { type: Object, required: true },
});
const PAGE_SIZES = [10, 25, 50, 100];
const DEFAULT_PAGE_SIZE = 50;
const DEFAULT_LEVEL = 'regency';
const SUGGESTIONS = 8;
const COLUMNS = {
  province: ['villages', 'area', 'population'],
  regency: ['place', 'kind', 'villages', 'area', 'population'],
  district: ['place', 'villages', 'population'],
  village: ['place', 'kind', 'postal', 'population'],
  island: ['place', 'kind', 'area'],
};
const FILES = { village: '/explorer/villages.json', island: '/explorer/islands.json' };
const TONES = { kota: 'money', kelurahan: 'money', desa_adat: 'mixed', inhabited: 'money', uninhabited: 'other' };

const { locale } = labels;
const base = unpackBase(packed);
const loaded = shallowRef({});
const failed = ref(false);
const query = ref('');
const level = ref(DEFAULT_LEVEL);
const group = ref('all');
const sorting = ref([]);
const pagination = ref({ pageIndex: 0, pageSize: DEFAULT_PAGE_SIZE });
const mounted = ref(false);

const fileOf = (name) => (name === 'district' ? 'village' : name);
const isReady = (name) => !FILES[fileOf(name)] || Boolean(loaded.value[fileOf(name)]);
const regions = computed(() => [...base, ...(loaded.value.village ?? []), ...(loaded.value.island ?? [])]);
const inGroup = computed(() =>
  group.value === 'all' ? regions.value : regions.value.filter((region) => region.group === group.value),
);
const isSearching = computed(() => Boolean(query.value.trim()));
const found = computed(() => (isSearching.value ? searchRegions(inGroup.value, query.value) : inGroup.value));
const byLevel = computed(() => {
  const lists = Object.fromEntries(LEVELS.map((name) => [name, []]));

  for (const region of found.value) {
    lists[region.level].push(region);
  }

  return lists;
});
const filtered = computed(() => byLevel.value[level.value]);
const levelOptions = computed(() =>
  LEVELS.map((value) => ({
    value,
    label:
      isSearching.value && isReady(value)
        ? `${labels.levels[value]} ${formatNumber(byLevel.value[value].length, locale)}`
        : labels.levels[value],
  })),
);
// Where else the words were found, for a level without a match.
const otherLevels = computed(() =>
  levelOptions.value.filter(({ value }) => value !== level.value && byLevel.value[value].length),
);

const loading = {};

// Loads the villages or the islands once. After a failure, the next call tries again.
function load(file) {
  loading[file] ??= (async () => {
    try {
      const response = await fetch(FILES[file]);

      if (!response.ok) {
        throw new Error(`${FILES[file]}: ${response.status}`);
      }

      const unpack = file === 'village' ? unpackVillages : unpackIslands;
      const list = unpack(await response.json(), base);

      loaded.value = { ...loaded.value, [file]: list };
      failed.value = false;
    } catch (error) {
      console.warn(error);
      delete loading[file];
      failed.value = true;
    }
  })();
}

function loadNeeded() {
  if (isSearching.value) {
    load('village');
    load('island');
  } else if (!isReady(level.value)) {
    load(fileOf(level.value));
  }
}

const columns = [
  { accessorKey: 'code', header: labels.columns.code },
  { accessorKey: 'name', header: labels.columns.name },
  { id: 'place', accessorFn: (region) => region.parents.join(', '), header: labels.columns.place },
  { accessorKey: 'kind', header: labels.columns.kind },
  { accessorKey: 'postal', header: labels.columns.postal },
  { accessorKey: 'villages', header: labels.columns.villages, meta: { isNumber: true }, sortDescFirst: true },
  { accessorKey: 'area', header: labels.columns.area, meta: { isNumber: true }, sortDescFirst: true },
  { accessorKey: 'population', header: labels.columns.population, meta: { isNumber: true }, sortDescFirst: true },
].map((column) => ({
  sortDescFirst: false,
  sortUndefined: 'last',
  ...column,
  // The table puts undefined last in both directions, but not null.
  accessorFn: (region) => (column.accessorFn ? column.accessorFn(region) : region[column.accessorKey]) ?? undefined,
  id: column.id ?? column.accessorKey,
}));
const isShown = (id) => COLUMNS[level.value].includes(id);
const canSortBy = (id) => ['code', 'name'].includes(id) || isShown(id);
// The first column shows the name too, so the name has no column of its own; it is there to sort by.
const columnVisibility = computed(() => ({
  name: false,
  ...Object.fromEntries(columns.slice(2).map(({ id }) => [id, isShown(id)])),
}));

const table = useVueTable({
  get data() {
    return filtered.value;
  },
  columns,
  getRowId: (region) => region.code,
  state: {
    get columnVisibility() {
      return columnVisibility.value;
    },
    get sorting() {
      return sorting.value;
    },
    get pagination() {
      return pagination.value;
    },
  },
  onSortingChange: (updater) => {
    sorting.value = typeof updater === 'function' ? updater(sorting.value) : updater;
    pagination.value = { ...pagination.value, pageIndex: 0 };
  },
  onPaginationChange: (updater) => {
    pagination.value = typeof updater === 'function' ? updater(pagination.value) : updater;
  },
  enableMultiSort: false,
  autoResetPageIndex: false,
  getCoreRowModel: getCoreRowModel(),
  getSortedRowModel: getSortedRowModel(),
  getPaginationRowModel: getPaginationRowModel(),
});

const sortOptions = computed(() => [
  { id: '', label: labels.sortDefault },
  ...columns.filter(({ id }) => canSortBy(id)).map(({ id, header }) => ({ id, label: header })),
]);
// The first column sorts by its code and by its name.
function ariaSort(column) {
  const [sort] = sorting.value;
  const ids = column.id === 'code' ? ['code', 'name'] : [column.id];

  return ids.includes(sort?.id) ? (sort.desc ? 'descending' : 'ascending') : undefined;
}
const isSorted = (id) => sorting.value[0]?.id === id;

function hrefOf(region) {
  const page = `${labels.hrefBase}${region.page}/`;

  return region.code === region.page ? page : `${page}#${region.code}`;
}

const suggestions = computed(() =>
  isSearching.value
    ? found.value.slice(0, SUGGESTIONS).map((region) => ({
        code: region.code,
        name: region.name,
        detail: region.parents.join(', ') || labels.country,
        tag: region.postal ?? labels.tags[region.level],
        href: hrefOf(region),
      }))
    : [],
);
const isWaiting = computed(
  () => !isReady(level.value) || (isSearching.value && !(isReady('village') && isReady('island'))),
);
const countLabel = computed(() => {
  if (!isReady(level.value)) {
    return failed.value ? labels.failed : labels.loading;
  }

  return labels.counts[level.value].replace('{count}', formatNumber(filtered.value.length, locale));
});
const root = ref(null);
const { showTop } = useGrid(root, () => [query.value, level.value, group.value, sorting.value]);

const rows = computed(() =>
  table.getRowModel().rows.map(({ original: region }) => ({
    region,
    href: hrefOf(region),
    place: region.parents.join(', '),
    kind: region.kind ? labels.kinds[region.kind] : '–',
    tone: TONES[region.kind] ?? 'bond',
    villages: formatNumber(region.villages, locale),
    area: formatNumber(region.area, locale, region.level === 'island' ? 4 : 0),
    population: formatNumber(region.population, locale),
  })),
);

function exportCsv() {
  const list = table.getPrePaginationRowModel().rows.map((row) => row.original);
  const fields = {
    code: (region) => region.code,
    name: (region) => region.name,
    parents: (region) => region.parents.join(', '),
    kind: (region) => region.kind,
    postal_code: (region) => region.postal,
    villages: (region) => region.villages,
    area_km2: (region) => region.area,
    population: (region) => region.population,
  };
  const names = { place: 'parents', postal: 'postal_code', area: 'area_km2' };
  const header = ['code', 'name', ...COLUMNS[level.value].map((id) => names[id] ?? id)];
  const text = toCsv(
    header,
    list.map((region) => header.map((name) => fields[name](region))),
  );
  const link = document.createElement('a');

  link.href = URL.createObjectURL(new Blob([text], { type: 'text/csv;charset=utf-8' }));
  link.download = `wilayah-${level.value}.csv`;
  link.click();
  // Safari reads the file only after its own question to the reader.
  setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
}

function reset() {
  query.value = '';
  group.value = 'all';
}

function restoreUrl() {
  const params = new URLSearchParams(location.search);
  const size = Number(params.get('size'));
  const page = Number(params.get('page'));

  query.value = params.get('q') ?? '';
  level.value = LEVELS.includes(params.get('level')) ? params.get('level') : DEFAULT_LEVEL;
  group.value = groups.some(({ key }) => key === params.get('group')) ? params.get('group') : 'all';
  sorting.value =
    columns.some(({ id }) => id === params.get('sort')) && canSortBy(params.get('sort'))
      ? [{ id: params.get('sort'), desc: params.get('direction') === 'desc' }]
      : [];
  pagination.value = {
    pageSize: PAGE_SIZES.includes(size) ? size : DEFAULT_PAGE_SIZE,
    pageIndex: Number.isSafeInteger(page) && page > 0 ? page - 1 : 0,
  };
}

function saveUrl() {
  if (!mounted.value) {
    return;
  }

  const { pageIndex, pageSize } = pagination.value;
  const [sort] = sorting.value;
  const url = new URL(location.href);
  const values = {
    q: query.value,
    level: level.value === DEFAULT_LEVEL ? '' : level.value,
    group: group.value === 'all' ? '' : group.value,
    sort: sort?.id,
    direction: sort?.desc ? 'desc' : '',
    size: pageSize === DEFAULT_PAGE_SIZE ? '' : String(pageSize),
    page: pageIndex === 0 ? '' : String(pageIndex + 1),
  };

  for (const [key, value] of Object.entries(values)) {
    if (value) {
      url.searchParams.set(key, value);
    } else {
      url.searchParams.delete(key);
    }
  }

  history.replaceState(history.state, '', url);
}

// These run at once, so that a page number from the address, which is set after the filters, is not lost.
watch(
  [query, level, group],
  () => {
    pagination.value = { ...pagination.value, pageIndex: 0 };
  },
  { flush: 'sync' },
);
watch(
  level,
  () => {
    if (sorting.value.length && !canSortBy(sorting.value[0].id)) {
      sorting.value = [];
    }
  },
  { flush: 'sync' },
);
watch([query, level, group, sorting, pagination], saveUrl);
watch([query, level], loadNeeded);
// An address can have a page that does not exist, which is only known when the rows are there.
watch([filtered, pagination], () => {
  const last = Math.max(0, table.getPageCount() - 1);

  if (mounted.value && !isWaiting.value && pagination.value.pageIndex > last) {
    pagination.value = { ...pagination.value, pageIndex: last };
  }
});

onMounted(() => {
  restoreUrl();
  mounted.value = true;
  loadNeeded();
  window.addEventListener('popstate', restoreUrl);
});
onUnmounted(() => {
  window.removeEventListener('popstate', restoreUrl);
});
</script>

<template>
  <section ref="root" class="grid-explorer" :aria-label="labels.search">
    <GridIntro :facts="labels.facts" :download-href="labels.downloadHref" :download-label="labels.downloadAll">
      <RegionSearch
        v-model="query"
        :matches="suggestions"
        :is-loading="isWaiting && !failed"
        :labels="labels"
        @wake="(load('village'), load('island'))"
      />
    </GridIntro>
    <StatStrip v-model="group" :items="groups" :label="labels.group" />
    <div class="grid-body">
      <div class="toolbar">
        <span id="count" class="result-count" aria-live="polite">{{ countLabel }}</span>
        <SegFilter v-model="level" :options="levelOptions" :label="labels.level" />
        <SortPicker :table="table" :options="sortOptions" :labels="labels" />
        <div class="toolbar-actions">
          <button
            id="export"
            class="btn"
            type="button"
            :title="labels.csvTitle"
            :aria-label="labels.csvTitle"
            :disabled="!filtered.length"
            @click="exportCsv"
          >
            <span v-html="icon('download', { size: 14 })"></span><span class="btn-label">CSV</span>
          </button>
        </div>
      </div>
      <div class="table-scroll">
        <table :class="['tbl', `level-${level}`]">
          <caption class="visually-hidden">
            {{ labels.levels[level] }}
          </caption>
          <thead>
            <tr>
              <th
                v-for="column in table.getVisibleLeafColumns()"
                :key="column.id"
                scope="col"
                :class="[`c-${column.id === 'code' ? 'main' : column.id}`, { num: column.columnDef.meta?.isNumber }]"
                :aria-sort="ariaSort(column)"
              >
                <div v-if="column.id === 'code'" class="sort-pair-group">
                  <SortButton v-for="id in ['code', 'name']" :key="id" :column="table.getColumn(id)">{{
                    labels.columns[id]
                  }}</SortButton>
                </div>
                <SortButton v-else :column="column">{{ column.columnDef.header }}</SortButton>
              </th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in rows" :key="row.region.code" :data-href="row.href" @click="openRow($event, row.href)">
              <td class="c-main"><RegionCell :row="row" :labels="labels" /></td>
              <td v-if="isShown('place')" :class="['c-place', { 'is-sorted': isSorted('place') }]" :title="row.place">
                {{ row.place }}
              </td>
              <td v-if="isShown('kind')" class="c-kind">
                <span v-if="row.region.kind" :class="['tag tag-type', `type-${row.tone}`]">{{ row.kind }}</span>
              </td>
              <td v-if="isShown('postal')" :class="['c-postal mono', { 'is-sorted': isSorted('postal') }]">
                {{ row.region.postal ?? '–' }}
              </td>
              <td v-if="isShown('villages')" :class="['num', { 'is-sorted': isSorted('villages') }]">
                {{ row.villages }}
              </td>
              <td v-if="isShown('area')" :class="['num', { 'is-sorted': isSorted('area') }]">{{ row.area }}</td>
              <td v-if="isShown('population')" :class="['num', { 'is-sorted': isSorted('population') }]">
                {{ row.population }}
              </td>
            </tr>
            <tr v-if="!rows.length">
              <td :colspan="table.getVisibleLeafColumns().length" class="empty">
                <template v-if="isWaiting">
                  {{ failed ? labels.failed : labels.loading }}
                  <button v-if="failed" class="btn" type="button" @click="loadNeeded">{{ labels.retry }}</button>
                </template>
                <template v-else>
                  {{ labels.noMatches }}
                  <button
                    v-for="option in otherLevels"
                    :key="option.value"
                    class="btn"
                    type="button"
                    @click="level = option.value"
                  >
                    {{ option.label }}
                  </button>
                  <button class="btn" type="button" @click="reset">{{ labels.reset }}</button>
                </template>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    <GridPager :table="table" :count="countLabel" :labels="labels" @turn="showTop" />
    <p class="muted small">{{ labels.note }}</p>
  </section>
</template>

<style scoped>
.c-place {
  width: 34%;
  max-width: 360px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
@media (min-width: 720px) and (max-width: 959px) {
  .c-place {
    max-width: 180px;
  }
}
</style>
