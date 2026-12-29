<script setup>
import { onMounted, shallowRef, watch } from 'vue';
import { SITES, homeOf, loadSite } from '../lib/sites.js';

// `code` is a province or a regency, or empty for the whole country.
const { code, labels } = defineProps({
  code: { type: String, default: '' },
  labels: { type: Object, required: true },
});

const { locale } = labels;
// { site: what it knows about this region }.
const found = shallowRef({});

async function load() {
  const asked = code;

  found.value = {};

  if (!asked) {
    return;
  }

  await Promise.all(
    SITES.map(async (site) => {
      try {
        const facts = await loadSite(site, asked);

        // The reader can be in another region by now.
        if (facts && code === asked) {
          found.value = { ...found.value, [site.id]: facts };
        }
      } catch (error) {
        // The link to the site stays, so the reader does not need a message.
        console.warn(error);
      }
    }),
  );
}

onMounted(load);
watch(() => code, load);
</script>

<template>
  <section class="sites" :aria-label="labels.title">
    <h2>{{ labels.title }}</h2>
    <ul>
      <li v-for="site in SITES" :key="site.id">
        <a :href="found[site.id]?.url[locale] ?? homeOf(site, locale)">
          <strong>{{ labels.sites[site.id].name }}</strong>
          <span class="hint">{{ labels.sites[site.id].hint }}</span>
          <dl v-if="found[site.id]">
            <div v-for="{ label, value } in found[site.id].figures" :key="label.id">
              <dt>{{ label[locale] }}</dt>
              <dd>{{ value[locale] }}</dd>
            </div>
          </dl>
          <span v-if="found[site.id]?.note" class="hint">{{ found[site.id].note[locale] }}</span>
        </a>
      </li>
    </ul>
  </section>
</template>

<style scoped>
.sites {
  container-type: inline-size;
}
h2 {
  margin: 0 0 var(--s-3);
  font-size: var(--fs-base);
}
ul {
  display: grid;
  gap: var(--s-3);
  margin: 0;
  padding: 0;
  list-style: none;
}
a {
  display: block;
  height: 100%;
  padding: 10px 12px;
  border: 1px solid var(--rule);
  border-radius: var(--r-2);
  background: var(--surface);
  color: var(--ink);
  text-decoration: none;
}
a:hover {
  border-color: var(--accent);
  background: var(--accent-wash);
}
strong {
  color: var(--accent);
}
strong::after {
  content: ' →';
}
.hint {
  display: block;
  color: var(--muted);
  font-size: var(--fs-xs);
}
dl {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: var(--s-3) var(--s-4);
  margin: var(--s-3) 0;
}
dt {
  color: var(--muted);
  font-size: var(--fs-xs);
}
dd {
  margin: 1px 0 0;
  font-size: var(--fs-sm);
  font-weight: var(--fw-strong);
}
@container (min-width: 700px) {
  ul {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
