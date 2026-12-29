#!/usr/bin/env node
/**
 * copy-data.mjs - a generált JSON API-fájlok átmásolása a web/public/ alá.
 *
 * A `static/*.json` (évi összesítők, igenaptar.json) és a
 * `napi_batyuk/*.json` (napi fájlok) a generate.py kimenete, lokálisan
 * generálva és a repóba commitolva (lásd a gyökér DEVELOPMENT.md-jét). Az
 * Astro build ezeket a web/public/ gyökerébe másolja, hogy a kimenetben
 * (dist/) is a megszokott lapos szerkezetben, a megszokott címeken
 * (2026.json, 2026-12-06.json, igenaptar.json) legyenek elérhetők - a
 * meglévő API-t (lásd API.md) ez nem változtatja meg.
 *
 * A *.json fájlok mellett csak a static/images.zip-et másolja (a
 * celebration `image` kulcsában hivatkozott képek); a static/ alatti többi
 * kézzel karbantartott fájlt (régi *.html, igenaptar.css) nem érinti.
 *
 * Ez a script predev/prebuild npm-hookként fut (lásd package.json),
 * tehát `npm run dev` és `npm run build` előtt mindig lefrissíti a
 * web/public/ tartalmát.
 */

import { cp, mkdir, readdir } from "node:fs/promises";
import { existsSync } from "node:fs";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..");
const publicDir = path.resolve(here, "..", "public");

const sources = [
  path.join(repoRoot, "static"),
  path.join(repoRoot, "napi_batyuk"),
];

async function copyJsonFiles(sourceDir) {
  if (!existsSync(sourceDir)) {
    console.warn(`  (nincs ilyen könyvtár, kihagyva: ${sourceDir})`);
    return 0;
  }
  const entries = await readdir(sourceDir, { withFileTypes: true });
  const jsonFiles = entries.filter(
    (entry) => entry.isFile() && entry.name.endsWith(".json"),
  );
  await Promise.all(
    jsonFiles.map((entry) =>
      cp(
        path.join(sourceDir, entry.name),
        path.join(publicDir, entry.name),
      ),
    ),
  );
  return jsonFiles.length;
}

async function main() {
  await mkdir(publicDir, { recursive: true });

  console.log("JSON API-fájlok másolása a web/public/ alá...");
  let total = 0;
  for (const sourceDir of sources) {
    const count = await copyJsonFiles(sourceDir);
    console.log(`  ${path.relative(repoRoot, sourceDir)}: ${count} fájl`);
    total += count;
  }
  await cp(
    path.join(repoRoot, "static", "images.zip"),
    path.join(publicDir, "images.zip"),
  );
  // Kibontva is (kepek/), mert az /attekintes/ oldal nem lát bele a zipbe
  execFileSync("unzip", ["-o", "-q", path.join(publicDir, "images.zip"), "-d", path.join(publicDir, "kepek")]);
  console.log(`Kész (${total} JSON + images.zip).`);
}

main().catch((err) => {
  console.error("Hiba a JSON-fájlok másolása közben:", err);
  process.exit(1);
});
