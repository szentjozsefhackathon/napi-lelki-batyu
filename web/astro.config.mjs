// @ts-check
import { defineConfig } from 'astro/config';

// https://astro.build/config
export default defineConfig({
  // A GitHub Pages aldomain alatt szolgál ki:
  // https://szentjozsefhackathon.github.io/napi-lelki-batyu/
  site: 'https://szentjozsefhackathon.github.io',
  base: '/napi-lelki-batyu',
  trailingSlash: 'always',
});
