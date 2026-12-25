<script setup>
import { nextTick, onMounted } from 'vue';
import { ComboboxAnchor, ComboboxContent, ComboboxInput, ComboboxItem, ComboboxPortal, ComboboxRoot } from 'reka-ui';
import { icon } from '../lib/icons.js';

defineProps({
  // The best matches in every level: code, name, detail and tag.
  matches: { type: Array, required: true },
  isLoading: Boolean,
  hasFailed: Boolean,
  labels: { type: Object, required: true },
});
const emit = defineEmits(['wake', 'pick']);
const query = defineModel({ type: String, required: true });
// On a slow phone, a reader can type before Vue starts, which then empties the box.
const typed = import.meta.env.SSR ? '' : (document.querySelector('#q')?.value ?? '');

onMounted(async () => {
  // The page first reads its address. A browser can restore the same words after a reload.
  await nextTick();

  if (typed && typed !== query.value) {
    const input = document.querySelector('#q');

    input.value = typed;
    input.dispatchEvent(new Event('input', { bubbles: true }));
  }
});

// A reader can be in the box before Vue starts, and then no focus event comes.
function search(words) {
  query.value = words;
  emit('wake');
}

function pick(code) {
  if (code) {
    emit('pick', code);
  }
}
</script>

<template>
  <ComboboxRoot
    :model-value="''"
    ignore-filter
    :reset-search-term-on-blur="false"
    :reset-search-term-on-select="false"
    :reset-model-value-on-clear="false"
    @update:model-value="pick"
  >
    <ComboboxAnchor class="combo-anchor">
      <span class="lens" v-html="icon('search', { size: 16 })"></span>
      <ComboboxInput
        id="q"
        class="combo-search"
        type="text"
        :aria-label="labels.search"
        :placeholder="labels.placeholder"
        :model-value="query"
        autocomplete="off"
        spellcheck="false"
        @focus="emit('wake')"
        @update:model-value="search"
      />
      <button
        v-if="query"
        type="button"
        class="combo-clear"
        :aria-label="labels.clearSearch"
        @mousedown.prevent
        @click="query = ''"
        v-html="icon('x', { size: 15 })"
      ></button>
      <kbd aria-hidden="true">/</kbd>
    </ComboboxAnchor>
    <ComboboxPortal>
      <ComboboxContent
        v-if="query.trim()"
        class="combo-menu search-menu"
        position="popper"
        :side-offset="5"
        :collision-padding="8"
      >
        <div v-if="hasFailed" class="combo-empty" role="status">
          {{ labels.failed }}
          <button type="button" class="btn" @mousedown.prevent @click="emit('wake')">{{ labels.retry }}</button>
        </div>
        <div v-else-if="!matches.length" class="combo-empty" role="status">
          {{ isLoading ? labels.loading : labels.noMatches }}
        </div>
        <ComboboxItem
          v-for="match in matches"
          :key="match.code"
          class="combo-option"
          :value="match.code"
          :text-value="match.name"
        >
          <span class="option-text">
            <strong>{{ match.name }}</strong>
            <span class="option-detail">{{ match.detail }}</span>
          </span>
          <span class="option-side">
            <span>{{ match.tag }}</span>
            <span class="mono">{{ match.code }}</span>
          </span>
        </ComboboxItem>
      </ComboboxContent>
    </ComboboxPortal>
  </ComboboxRoot>
</template>

<style>
.search-menu {
  width: var(--reka-combobox-trigger-width);
}
</style>

<style scoped>
.option-text {
  display: grid;
  min-width: 0;
}
.option-text > * {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.option-detail,
.option-side {
  color: var(--muted);
  font-size: var(--fs-xs);
}
.option-side {
  display: grid;
  flex: none;
  margin-left: auto;
  text-align: right;
}
</style>
