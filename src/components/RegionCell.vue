<script setup>
import { icon } from '../lib/icons.js';

defineProps({
  // A row of the grid: the region and its texts.
  row: { type: Object, required: true },
  labels: { type: Object, required: true },
});
</script>

<template>
  <div class="item-cell">
    <span class="icon-tile" v-html="icon('map-pin', { size: 14 })"></span>
    <div class="item-text">
      <div class="item-line">
        <a :href="row.href">{{ row.region.name }}</a>
      </div>
      <div class="item-sub">
        <span class="mono">{{ row.region.code }}</span>
      </div>
    </div>
  </div>
  <div class="card-main">
    <b v-if="row.region.level === 'village'" class="mono">{{ row.region.postal ?? '–' }}</b>
    <b v-else-if="row.region.level === 'island'">{{ row.area }} km²</b>
    <b v-else class="tnum">{{ row.population }}</b>
  </div>
  <div class="card-line">
    <span>{{ row.place || labels.country }}</span>
    <span v-if="row.region.level === 'village'">{{ labels.columns.population }} {{ row.population }}</span>
    <span v-else-if="row.region.level === 'island'">{{ row.kind }}</span>
    <span v-else>{{ row.villages }} {{ labels.columns.villages }}</span>
  </div>
</template>
