/**
 * batyu.ts - a napi_batyuk/*.json beolvasása build-időben, és a generálási
 * ablak (lásd a terv "Döntések" és "A generálási ablak következményei"
 * szakaszát) kiszámítása.
 *
 * Csak build-időben fut (Node-kontextusban, az Astro oldalak
 * frontmatterjéből / getStaticPaths-ából) - nem kerül a kliensnek küldött
 * kódba.
 */
import { readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { addHonap, addNap, datumIso, parseIso } from "../lib/datum";
import type { NapAdat } from "./tipusok";

// FONTOS: nem import.meta.url-ből számolt relatív úttal dolgozunk, mert ezt
// a modult a Vite build-kor becsomagolja és áthelyezi (dist/.prerender/
// chunks/ alá) - onnan számolva a relatív út már nem a repó gyökerére
// mutatna. Ehelyett process.cwd()-re támaszkodunk: minden hívási út (npm
// run dev/build, és a CI workflow is) a web/ könyvtárból indul.
const repoRoot = path.resolve(process.cwd(), "..");
const napiBatyukDir = path.join(repoRoot, "napi_batyuk");

/** A generálási ablak: ennyi nap a múltba, ennyi hónap a jövőbe.
 *  Egyetlen hangolható konstans, lásd a terv "Döntések" szakaszát. */
export const ABLAK_MULT_NAP = 30;
export const ABLAK_JOVO_HONAP = 9;

/**
 * A build "mája" - kivonható env-változóból determinisztikus teszteléshez
 * (pl. CI-ban mindig ugyanazt az ablakot kapjuk egy adott futásnál), alapból
 * a build pillanatának dátuma.
 */
export function maBuildkor(): Date {
  const nyers = process.env.BATYU_MA;
  const d = nyers ? parseIso(nyers) : new Date();
  d.setHours(0, 0, 0, 0);
  return d;
}

export function ablakEleje(ma: Date = maBuildkor()): Date {
  return addNap(ma, -ABLAK_MULT_NAP);
}

export function ablakVege(ma: Date = maBuildkor()): Date {
  return addHonap(ma, ABLAK_JOVO_HONAP);
}

/** Igaz, ha az adott ISO-dátum a generálási ablakon belül esik. */
export function ablakban(iso: string, ma: Date = maBuildkor()): boolean {
  const eleje = datumIso(ablakEleje(ma));
  const vege = datumIso(ablakVege(ma));
  return iso >= eleje && iso <= vege;
}

let gyorsitotar: Map<string, NapAdat> | null = null;

function osszesNapBetoltve(): Map<string, NapAdat> {
  if (gyorsitotar) return gyorsitotar;
  gyorsitotar = new Map();
  const fajlok = readdirSync(napiBatyukDir).filter((f) => f.endsWith(".json"));
  for (const fajlnev of fajlok) {
    const iso = fajlnev.replace(/\.json$/, "");
    const nyers = readFileSync(path.join(napiBatyukDir, fajlnev), "utf-8");
    // A napi fájl a NapAdat-ot közvetlenül a gyökerén tartalmazza
    // ({date, celebration}), NEM egy ISO-kulccsal becsomagolva - ez eltér
    // az API.md egy mondatától, amit emiatt javítottunk (lásd ott).
    const nap = JSON.parse(nyers) as NapAdat;
    if (nap?.date?.ISO) {
      // Helyi ünneplések (RR-8): külön listába, hogy minden mai oldal és
      // link az általános ünnepléseknek megfelelően működjön tovább.
      const mind = nap.celebration;
      nap.celebration = mind.filter((c) => !c.local);
      nap.helyi = mind.filter((c) => c.local);
      gyorsitotar.set(iso, nap);
    }
  }
  return gyorsitotar;
}

/** Egy adott nap adata, vagy undefined, ha nincs ilyen generált nap. */
export function napAdat(iso: string): NapAdat | undefined {
  return osszesNapBetoltve().get(iso);
}

/** Minden betöltött nap, ISO szerint növekvő sorrendben. */
export function mindenNap(): NapAdat[] {
  return [...osszesNapBetoltve().values()].sort((a, b) =>
    a.date.ISO.localeCompare(b.date.ISO),
  );
}

/** A generálási ablakba eső napok, ISO szerint növekvő sorrendben. */
export function ablakNapjai(ma: Date = maBuildkor()): NapAdat[] {
  const eleje = datumIso(ablakEleje(ma));
  const vege = datumIso(ablakVege(ma));
  return mindenNap().filter((n) => n.date.ISO >= eleje && n.date.ISO <= vege);
}
