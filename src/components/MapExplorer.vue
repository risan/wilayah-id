<script setup>
import { computed, onMounted, onUnmounted, ref, shallowRef, watch } from 'vue';
import RegionSearch from './RegionSearch.vue';
import { DENSITY_STEPS, densityColors, densityOf } from '../lib/density.js';
import { formatCompact, formatNumber } from '../lib/format.js';
import { regencyRegions } from '../lib/regency-regions.js';
import { codeLevel } from '../lib/regions.js';
import { boundsOf, childShapes, contextShapes } from '../lib/shapes.js';
import { pageHref, useRegions } from '../lib/use-regions.js';

const { packed, labels } = defineProps({
  packed: { type: Object, required: true },
  labels: { type: Object, required: true },
});

const { locale } = labels;
const { base, failed: searchFailed, regions, isReady, loadAll, search, suggest } = useRegions(packed, labels);
const baseByCode = new Map(base.map((region) => [region.code, region]));

// The code of the selected region, or an empty text for the whole country.
const code = ref('');
const query = ref('');
const theme = ref('light');
const hovered = ref(null);
const failed = ref(false);
const noMap = ref(false);
const canvas = ref(null);
const country = shallowRef(null);
// { regency code: { topology, regions } } and { regency code: islands }.
const regencies = shallowRef({});
const islands = shallowRef({});
let map = null;

const level = computed(() => (code.value ? codeLevel(code.value) : 'country'));
const regencyCode = computed(() =>
  code.value.length >= 5 && !code.value.startsWith('.00', 2) ? code.value.slice(0, 5) : '',
);
const regency = computed(() => regencies.value[regencyCode.value]);
const byCode = computed(
  () =>
    new Map([
      ...baseByCode,
      ...(regency.value?.regions ?? []).map((region) => [region.code, region]),
      ...(islands.value[code.value.slice(0, 5)] ?? []).map((region) => [region.code, region]),
    ]),
);
const selected = computed(() => byCode.value.get(code.value));
const isLoading = computed(() => Boolean(code.value) && !selected.value && !failed.value);

// The region that the list and the map show the inside of. A village and an island have nothing inside.
const parent = computed(() => {
  if (level.value === 'village') {
    return code.value.slice(0, 8);
  }

  return level.value === 'island' ? regencyCode.value || code.value.slice(0, 2) : code.value;
});
const children = computed(() => {
  const list = [...byCode.value.values()].filter(
    (region) =>
      region.level !== 'island' &&
      region.code.length === { 0: 2, 2: 5, 5: 8, 8: 13 }[parent.value.length] &&
      region.code.startsWith(parent.value),
  );

  return list.sort((a, b) => (b.population ?? -1) - (a.population ?? -1));
});
const childLevel = computed(() => children.value[0]?.level);
// The roads show through the colours of a regency.
const opacity = computed(() => (parent.value.length >= 5 ? 0.65 : 0.9));
const crumbs = computed(() => {
  const codes = [2, 5, 8].map((length) => code.value.slice(0, length)).filter((part) => part !== code.value);

  return [...new Set(codes)].map((part) => byCode.value.get(part)).filter(Boolean);
});

const matches = computed(() => (query.value.trim() ? suggest(search(regions.value, query.value)) : []));
const isSearchLoading = computed(() => !searchFailed.value && !(isReady('village') && isReady('island')));

const hrefOf = (target) => pageHref(target, labels.hrefBase);
const number = (value) => formatNumber(value, locale);
const density = (region) => {
  const value = densityOf(region);

  return value === null ? '–' : labels.perKm2.replace('{value}', number(Math.round(value)));
};
const facts = computed(() => {
  const region = selected.value;

  if (!region) {
    return [];
  }

  return [
    [labels.columns.code, region.code],
    region.level === 'village' && [labels.columns.postal, region.postal ?? '–'],
    region.kind && [labels.columns.kind, labels.kinds[region.kind]],
    region.level !== 'island' && [labels.columns.population, number(region.population)],
    region.level !== 'island' && [labels.density, density(region)],
    region.villages && [labels.columns.villages, number(region.villages)],
    [labels.columns.area, formatNumber(region.area, locale, region.area < 100 ? 2 : 0)],
  ].filter(Boolean);
});
const legend = computed(() =>
  densityColors(theme.value).map((color, index) => ({ color, from: index ? DENSITY_STEPS[index - 1] : 0 })),
);

async function fetchJson(path) {
  const response = await fetch(path);

  if (!response.ok) {
    throw new Error(`${path}: ${response.status}`);
  }

  return response.json();
}

// Loads what the selected region needs. Files that are already there are kept.
async function loadSelected() {
  const target = regencyCode.value;
  const group = code.value.slice(0, 5);

  failed.value = false;

  try {
    await Promise.all([
      (async () => {
        country.value ??= await fetchJson('/api/borders/regencies.json');
      })(),
      (async () => {
        if (target && !regencies.value[target]) {
          const topology = await fetchJson(`/api/borders/${target}.json`);

          regencies.value = {
            ...regencies.value,
            [target]: { topology, regions: regencyRegions(topology, baseByCode.get(target)) },
          };
        }
      })(),
      (async () => {
        if (level.value === 'island' && !islands.value[group]) {
          const list = await fetchJson(`/api/islands/${group}.json`);
          const parents = [baseByCode.get(group), baseByCode.get(group.slice(0, 2))].filter(Boolean);

          islands.value = {
            ...islands.value,
            [group]: list.map((island) => ({
              code: island.code,
              level: 'island',
              name: island.name,
              parents: parents.map(({ name }) => name),
              kind: island.inhabited === null ? null : island.inhabited ? 'inhabited' : 'uninhabited',
              area: island.area_km2,
              population: null,
              point: island.lat === null ? null : [island.lng, island.lat],
            })),
          };
        }
      })(),
    ]);
  } catch (error) {
    console.warn(error);
    failed.value = true;
  }
}

// A short name fits on the map: "Bandung" and "Kota Bandung" stay different.
const shortName = (name) => name.replace(/^Kabupaten (Administrasi )?/, '').replace(/^Kota Administrasi /, '');

// An island only has a point, so its area tells how much of the map it needs. One degree is 111 km.
function aroundIsland({ point: [lng, lat], area }) {
  const reach = Math.max(0.02, Math.sqrt(area ?? 0) / 111);

  return [lng - reach, lat - reach, lng + reach, lat + reach];
}

function show() {
  if (!map || !country.value || (regencyCode.value && !regency.value)) {
    return;
  }

  const topology = regency.value?.topology;
  const shapes = childShapes(code.value, country.value, topology);

  for (const shape of shapes) {
    shape.properties.density = densityOf(byCode.value.get(shape.properties.code));
  }

  const region = selected.value;
  const own = shapes.filter(({ properties }) => properties.code === code.value);
  const point = level.value === 'island' ? region?.point : null;
  const focus = own.length ? own : shapes;
  const bounds = point ? aroundIsland(region) : focus.length ? boundsOf(focus) : null;

  map.show(
    {
      children: shapes,
      context: contextShapes(code.value, country.value, topology),
      names: children.value
        .filter((child) => child.point)
        .map((child) => ({ point: child.point, name: shortName(child.name), order: -(child.population ?? 0) })),
      marker: point,
      selected: code.value,
      opacity: opacity.value,
    },
    bounds,
  );
}

function select(target, { isBack = false } = {}) {
  code.value = target;
  query.value = '';
  hovered.value = null;

  if (!isBack) {
    const url = new URL(location.href);

    url.search = target ? `?kode=${target}` : '';
    history.pushState(null, '', url);
    // On a phone the map is above the list.
    window.scrollTo({ top: 0 });
  }
}

// A click with a key or another button opens the page of the region, as every link does.
function follow(event, target) {
  if (event.button === 0 && !event.metaKey && !event.ctrlKey && !event.shiftKey && !event.altKey) {
    event.preventDefault();
    select(target);
  }
}

function restoreUrl() {
  const target = new URLSearchParams(location.search).get('kode') ?? '';
  const known = codeLevel(target) && baseByCode.has(target.slice(0, 5).replace(/\.00$/, ''));

  select(known ? target : '', { isBack: true });
}

function hoverMap(target, point) {
  const region = byCode.value.get(target);

  hovered.value = region ? { region, x: point.x, y: point.y } : null;
}

const darkMode = () => matchMedia('(prefers-color-scheme: dark)');
const currentTheme = () => document.documentElement.dataset.theme ?? (darkMode().matches ? 'dark' : 'light');

function syncTheme() {
  if (theme.value !== currentTheme()) {
    theme.value = currentTheme();
    map?.setTheme(theme.value);
  }
}

function focusSearch(event) {
  if (event.key === '/' && !event.target.closest('input, select, textarea')) {
    event.preventDefault();
    document.querySelector('#q').focus();
  }
}

let themeObserver = null;

watch(code, loadSelected);
watch([code, country, regency, islands], show);

onMounted(async () => {
  theme.value = currentTheme();
  themeObserver = new MutationObserver(syncTheme);
  themeObserver.observe(document.documentElement, { attributeFilter: ['data-theme'] });
  darkMode().addEventListener('change', syncTheme);
  window.addEventListener('popstate', restoreUrl);
  window.addEventListener('keydown', focusSearch);
  restoreUrl();
  loadSelected();

  try {
    const { createMap } = await import('../lib/map-canvas.js');

    map = await createMap(canvas.value, { theme: theme.value, labels, onHover: hoverMap, onPick: select });
    show();
  } catch (error) {
    // Without WebGL there is no map, but the list and the search work.
    console.warn(error);
    noMap.value = true;
  }
});
onUnmounted(() => {
  themeObserver.disconnect();
  darkMode().removeEventListener('change', syncTheme);
  window.removeEventListener('popstate', restoreUrl);
  window.removeEventListener('keydown', focusSearch);
  map?.remove();
});
</script>

<template>
  <div class="map-page" :style="{ '--map-icon-filter': theme === 'dark' ? 'invert(1)' : 'none' }">
    <section class="map-view" :aria-label="labels.mapLabel">
      <div ref="canvas" class="map-canvas"></div>
      <p v-if="noMap" class="map-message">{{ labels.noMap }}</p>
      <div
        v-if="hovered"
        :class="['map-tip', { 'is-right': hovered.x < 270 }]"
        :style="{ left: `${hovered.x}px`, top: `${hovered.y}px` }"
      >
        <strong>{{ hovered.region.name }}</strong>
        <span class="mono">{{ hovered.region.code }}</span>
        <span>{{ density(hovered.region) }}</span>
        <span>{{ number(hovered.region.population) }} {{ labels.people }}</span>
        <span v-if="hovered.region.postal">{{ labels.columns.postal }} {{ hovered.region.postal }}</span>
      </div>
      <div class="map-legend">
        <p>{{ labels.legend }}</p>
        <ol>
          <li v-for="step in legend" :key="step.from">
            <span class="swatch" :style="{ background: step.color, opacity }"></span
            >{{ formatCompact(step.from, locale) }}
          </li>
        </ol>
      </div>
    </section>
    <aside class="map-panel">
      <RegionSearch
        v-model="query"
        class="panel-search"
        :matches="matches"
        :is-loading="isSearchLoading"
        :labels="labels"
        @wake="loadAll"
        @pick="select"
      />
      <nav v-if="code" class="crumbs" :aria-label="labels.crumbs">
        <a :href="labels.homeHref" @click="follow($event, '')">Indonesia</a>
        <template v-for="crumb in crumbs" :key="crumb.code">
          › <a :href="hrefOf(crumb.code)" @click="follow($event, crumb.code)">{{ crumb.name }}</a>
        </template>
      </nav>
      <h1 class="page-title">{{ code ? (selected?.name ?? code) : labels.title }}</h1>
      <p v-if="!code" class="lede">{{ labels.lede }}</p>
      <dl v-if="facts.length" class="facts">
        <div v-for="[label, value] in facts" :key="label">
          <dt>{{ label }}</dt>
          <dd>{{ value }}</dd>
        </div>
      </dl>
      <p v-if="selected" class="panel-actions">
        <a class="btn" :href="hrefOf(code)">{{ labels.openPage }}</a>
      </p>
      <p v-if="isLoading" role="status">{{ labels.loading }}</p>
      <p v-if="failed" role="alert">
        {{ labels.failed }} <button class="btn" type="button" @click="loadSelected">{{ labels.retry }}</button>
      </p>
      <template v-if="children.length">
        <h2 class="list-head">
          <span>{{ labels.counts[childLevel].replace('{count}', number(children.length)) }}</span>
          <span>{{ childLevel === 'village' ? labels.columns.postal : labels.columns.population }}</span>
        </h2>
        <ul class="region-list">
          <li v-for="child in children" :key="child.code">
            <a
              :href="hrefOf(child.code)"
              :aria-current="child.code === code ? 'true' : undefined"
              @click="follow($event, child.code)"
              @mouseenter="map?.hover(child.code)"
              @mouseleave="map?.hover('')"
            >
              <span class="list-name">{{ child.name }}</span>
              <span class="list-code mono">{{ child.code }}</span>
              <span class="list-value">{{
                childLevel === 'village' ? (child.postal ?? '–') : number(child.population)
              }}</span>
            </a>
          </li>
        </ul>
      </template>
    </aside>
  </div>
</template>

<style scoped>
.map-page {
  display: grid;
  grid-template-columns: 380px minmax(0, 1fr);
  height: calc(100svh - var(--header-h));
  border-bottom: 1px solid var(--rule);
}
.map-panel {
  display: flex;
  flex-direction: column;
  gap: var(--s-4);
  grid-column: 1;
  grid-row: 1;
  overflow-y: auto;
  padding: var(--s-5) var(--gutter);
  border-right: 1px solid var(--rule);
  background: var(--paper);
}
.map-panel > * {
  flex: none;
  margin: 0;
}
.map-view {
  position: relative;
  grid-column: 2;
  overflow: hidden;
  background: var(--panel);
}
.map-canvas {
  position: absolute;
  inset: 0;
}
.map-message {
  position: absolute;
  inset: 0;
  display: grid;
  place-content: center;
  margin: 0;
  padding: var(--s-5);
  color: var(--muted);
}
.map-tip {
  position: absolute;
  z-index: 2;
  display: grid;
  max-width: 240px;
  padding: var(--s-3) var(--s-4);
  border: 1px solid var(--rule);
  border-radius: var(--r-2);
  background: var(--surface);
  box-shadow: var(--shadow-pop);
  font-size: var(--fs-xs);
  pointer-events: none;
  transform: translate(calc(-100% - 12px), 12px);
}
.map-tip.is-right {
  transform: translate(12px, 12px);
}
.map-tip strong {
  font-size: var(--fs-sm);
}
.map-legend {
  position: absolute;
  bottom: var(--s-4);
  left: var(--s-4);
  padding: var(--s-3) var(--s-4);
  border: 1px solid var(--rule);
  border-radius: var(--r-2);
  background: var(--surface);
  font-size: var(--fs-2xs);
}
.map-legend p {
  margin: 0 0 var(--s-2);
  color: var(--muted);
}
.map-legend ol {
  display: flex;
  margin: 0;
  padding: 0;
  list-style: none;
}
.map-legend li {
  display: grid;
  gap: 2px;
  width: 40px;
  color: var(--ink-2);
  font-variant-numeric: tabular-nums;
}
.swatch {
  height: 10px;
}
.crumbs {
  color: var(--muted);
  font-size: var(--fs-xs);
}
.facts {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1px;
  overflow: hidden;
  border: 1px solid var(--rule);
  border-radius: 8px;
  background: var(--rule);
}
.facts > div {
  padding: 7px 12px;
  background: var(--surface);
}
.facts > div:last-child:nth-child(odd) {
  grid-column: 1 / -1;
}
.facts dt {
  color: var(--muted);
  font-size: var(--fs-xs);
}
.facts dd {
  margin: 1px 0 0;
  font-size: var(--fs-sm);
  font-weight: var(--fw-strong);
}
.list-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: var(--fs-base);
}
.list-head span + span {
  color: var(--muted);
  font-size: var(--fs-xs);
  font-weight: var(--fw-body);
}
.region-list {
  padding: 0;
  border: 1px solid var(--rule);
  border-radius: 8px;
  background: var(--surface);
  list-style: none;
}
.region-list li + li {
  border-top: 1px solid var(--rule);
}
.region-list a {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0 var(--s-4);
  padding: 6px 12px;
  color: var(--ink);
  text-decoration: none;
}
.region-list a:hover {
  background: var(--accent-wash);
}
.region-list a[aria-current] {
  box-shadow: inset 3px 0 var(--accent);
  background: var(--accent-wash);
}
.list-name {
  font-weight: var(--fw-label);
}
.list-code {
  grid-row: 2;
  color: var(--muted);
  font-size: var(--fs-2xs);
}
.list-value {
  grid-row: 1 / 3;
  grid-column: 2;
  align-self: center;
  font-size: var(--fs-sm);
  font-variant-numeric: tabular-nums;
}
.map-view :deep(.maplibregl-ctrl-group) {
  border: 1px solid var(--rule);
  background: var(--surface);
  box-shadow: none;
}
.map-view :deep(.maplibregl-ctrl-group button + button) {
  border-color: var(--rule);
}
.map-view :deep(.maplibregl-ctrl-icon) {
  filter: var(--map-icon-filter);
}
.map-view :deep(.maplibregl-ctrl-attrib) {
  background: var(--surface);
  color: var(--muted);
  font-family: var(--sans);
  font-size: var(--fs-2xs);
}
.map-view :deep(.maplibregl-ctrl-attrib a) {
  color: inherit;
}
.map-view :deep(.maplibregl-ctrl-attrib-button) {
  background-color: transparent;
  filter: var(--map-icon-filter);
}
@media (max-width: 759px) {
  .map-page {
    display: block;
    height: auto;
  }
  .map-view {
    height: 52svh;
    border-bottom: 1px solid var(--rule);
  }
  .map-panel {
    overflow: visible;
    border-right: 0;
  }
  /* The credits of the map are at the bottom, over the whole width. */
  .map-legend {
    top: var(--s-3);
    bottom: auto;
    left: var(--s-3);
  }
  .map-legend li {
    width: 34px;
  }
}
</style>
