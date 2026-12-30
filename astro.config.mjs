import { rename, rmdir, writeFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { paraglideVitePlugin } from '@inlang/paraglide-js';
import vue from '@astrojs/vue';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'astro/config';
import { publishMaps } from './src/vendor/pagepatrol/upload-maps.mjs';

const SITE = 'https://wilayah.datatins.com';

// Astro only writes the root 404 page as 404.html. Cloudflare serves the nearest 404.html up the path, so /en/ needs its own.
const englishNotFoundPage = {
  name: 'english-not-found-page',
  hooks: {
    'astro:build:done': async ({ dir }) => {
      const englishDirectory = fileURLToPath(new URL('en/', dir));

      await rename(`${englishDirectory}404/index.html`, `${englishDirectory}404.html`);
      await rmdir(`${englishDirectory}404`);
    },
  },
};

// The list of all pages for search engines. `public/robots.txt` says where it is.
const sitemap = {
  name: 'sitemap',
  hooks: {
    'astro:build:done': async ({ dir, pages }) => {
      const urls = pages
        .filter(({ pathname }) => !/(^|\/)404\/$/.test(pathname))
        .map(({ pathname }) => `<url><loc>${SITE}/${pathname}</loc></url>`);

      await writeFile(
        fileURLToPath(new URL('sitemap.xml', dir)),
        `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.join('\n')}\n</urlset>\n`,
      );
    },
  },
};

// Only `main` in Workers Builds uploads the source maps. Every build deletes them, because they are not public.
const sourceMaps = {
  name: 'source-maps',
  hooks: {
    // The upload token was made in Ooops!, which PagePatrol replaced, and the build secret keeps that name.
    'astro:build:done': ({ dir }) =>
      publishMaps(fileURLToPath(dir), {
        env: { ...process.env, PAGEPATROL_UPLOAD_TOKEN: process.env.OOOPS_UPLOAD_TOKEN },
      }),
  },
};

// Astro does not translate newer JavaScript and CSS for browsers. The map has some that iPhones only read since iOS 16.4,
// and so has every rule for a phone screen. The iPhone 7 and older ones stop at iOS 15.
const OLDER_PHONES = ['ios15.4', 'chrome100'];
const olderPhones = {
  name: 'older-phones',
  enforce: 'post',
  configEnvironment: (name) => ({
    build: { cssTarget: OLDER_PHONES, ...(name === 'client' ? { target: OLDER_PHONES } : {}) },
  }),
};

export default defineConfig({
  site: SITE,
  output: 'static',
  build: { concurrency: 1 },
  integrations: [vue({ appEntrypoint: '/src/lib/vue-app.js' }), englishNotFoundPage, sitemap, sourceMaps],
  vite: {
    environments: { client: { build: { sourcemap: 'hidden' } } },
    plugins: [
      olderPhones,
      tailwindcss(),
      paraglideVitePlugin({
        project: './project.inlang',
        outdir: './src/paraglide',
        // The locale is set per page at build time (src/middleware.js).
        strategy: ['globalVariable', 'baseLocale'],
      }),
    ],
  },
  i18n: {
    defaultLocale: 'id',
    locales: ['id', 'en'],
    routing: { prefixDefaultLocale: false },
  },
});
