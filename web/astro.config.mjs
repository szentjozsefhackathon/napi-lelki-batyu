// @ts-check
import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

// https://astro.build/config
export default defineConfig({
  // A GitHub Pages aldomain alatt szolgál ki:
  // https://szentjozsefhackathon.github.io/napi-lelki-batyu/
  site: 'https://szentjozsefhackathon.github.io',
  base: '/napi-lelki-batyu',
  trailingSlash: 'always',
  integrations: [
    sitemap({
      // Átirányító és belépő lapok (nap, mise, olvasmanyok, naptar) kimaradnak:
      // ezek noindex-ek, és nem tartalmi oldalak (lásd a tervet).
      filter: (page) =>
        !["nap/", "mise/", "olvasmanyok/", "naptar/", "attekintes/"].some((s) =>
          page.endsWith(`/napi-lelki-batyu/${s}`),
        ),
      // Az URL-ekbe ágyazott ISO-dátumot használjuk lastmod-nak (nem a
      // build idejét - lásd a SEO-terv "lastmod a nap adatának
      // dátumából" pontját), hogy a sitemap ne változzon minden egyes
      // build-nél, csak akkor, ha az adott nap tartalma ténylegesen más
      // dátumra esik (ami sosem történik meg - tehát a sitemap stabil).
      serialize(item) {
        const datumMatch = item.url.match(/\/(\d{4}-\d{2}-\d{2})\//);
        if (datumMatch) {
          return { ...item, lastmod: `${datumMatch[1]}T00:00:00.000Z` };
        }
        return item;
      },
    }),
  ],
});
