<script setup>
import { computed } from 'vue';
import SelectBox from './SelectBox.vue';
import { icon } from '../lib/icons.js';

// Sorts the list on a phone, where the table has no head.
const props = defineProps({
  // A TanStack Table instance.
  table: { type: Object, required: true },
  // The columns to choose from: the id and the label of each. An empty id is the order without a choice.
  options: { type: Array, required: true },
  labels: { type: Object, required: true },
});

const sorting = computed(() => props.table.atoms.sorting.get()[0] ?? { id: '', desc: false });

// The list accepts no empty value.
const NONE = 'none';
const choices = computed(() => props.options.map(({ id, label }) => ({ value: id || NONE, label })));

function choose(id) {
  props.table.setSorting(id !== NONE ? [{ id, desc: Boolean(props.table.getColumn(id).columnDef.sortDescFirst) }] : []);
}
</script>

<template>
  <div class="sort-picker">
    <SelectBox
      id="sort-select"
      :model-value="sorting.id || NONE"
      :label="labels.sortBy"
      :options="choices"
      is-label-hidden
      @update:model-value="choose"
    />
    <button
      v-if="sorting.id"
      type="button"
      class="icon-btn"
      :aria-label="labels.sortDirection"
      :title="sorting.desc ? labels.sortDesc : labels.sortAsc"
      @click="table.setSorting([{ id: sorting.id, desc: !sorting.desc }])"
    >
      <span class="flex" v-html="icon(sorting.desc ? 'chevron-down' : 'chevron-up', { size: 14 })"></span>
    </button>
  </div>
</template>
