<script setup>
// A short list of choices. For a long one, ComboBox.vue can search. This file is the same in wilayah-id, biaya-hidup, apbd and bencana.
import { computed, ref } from 'vue';
import {
  SelectContent,
  SelectItem,
  SelectItemIndicator,
  SelectItemText,
  SelectPortal,
  SelectRoot,
  SelectTrigger,
  SelectValue,
  SelectViewport,
} from 'reka-ui';
import { icon } from '../lib/icons.js';
import '../styles/pickers.css';

const { id, label, options, isInline, isLabelHidden } = defineProps({
  id: { type: String, required: true },
  label: { type: String, required: true },
  // { value, label }. A value is a text, and never empty.
  options: { type: Array, required: true },
  isInline: Boolean,
  isLabelHidden: Boolean,
});
const value = defineModel({ type: String, required: true });
const open = ref(false);
// Reka knows the text only after the list was open once, so the page would start with an empty button.
const selected = computed(() => options.find((option) => option.value === value.value)?.label ?? '');
</script>

<template>
  <div :class="['picker', { 'is-inline': isInline }]">
    <label :for="id" :class="isLabelHidden ? 'visually-hidden' : 'picker-label'">{{ label }}</label>
    <SelectRoot v-model="value" v-model:open="open">
      <!-- A screen reader can send a click alone, and Reka opens the list only for a pointer or a key. -->
      <SelectTrigger :id="id" class="picker-button" @click="open = open || $event.detail === 0">
        <SelectValue>{{ selected }}</SelectValue>
        <span class="picker-chevron" v-html="icon('chevron-down', { size: 16 })"></span>
      </SelectTrigger>
      <!-- Enter closes the list, and must not also click the button, which has the focus by then. -->
      <SelectPortal>
        <SelectContent
          class="picker-list is-select"
          :aria-label="label"
          position="popper"
          :side-offset="4"
          :collision-padding="8"
          :body-lock="false"
          @keydown.enter.prevent
        >
          <SelectViewport>
            <SelectItem v-for="option in options" :key="option.value" class="picker-option" :value="option.value">
              <SelectItemText>{{ option.label }}</SelectItemText>
              <SelectItemIndicator class="picker-check"
                ><span class="picker-chevron" v-html="icon('check', { size: 16 })"></span
              ></SelectItemIndicator>
            </SelectItem>
          </SelectViewport>
        </SelectContent>
      </SelectPortal>
    </SelectRoot>
  </div>
</template>
