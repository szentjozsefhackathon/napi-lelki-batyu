/**
 * format.ts - magyar dátumformázás a megjelenítéshez.
 */
import { parseIso } from "./datum";

const HONAPOK = [
  "január", "február", "március", "április", "május", "június",
  "július", "augusztus", "szeptember", "október", "november", "december",
];

/** Pl. "2026. december 6." */
export function magyarDatum(iso: string): string {
  const d = parseIso(iso);
  return `${d.getFullYear()}. ${HONAPOK[d.getMonth()]} ${d.getDate()}.`;
}

/** Pl. "december 6." - évszám nélkül, rövidebb kontextusokhoz. */
export function magyarDatumEvNelkul(iso: string): string {
  const d = parseIso(iso);
  return `${HONAPOK[d.getMonth()]} ${d.getDate()}.`;
}

/** Az első betűt nagybetűsíti - pl. a heti-címke sorok (seasonText a
 *  forrásban kisbetűs) mindig nagybetűvel kezdődjenek, lásd lib/hetek.ts
 *  hetiCimkek() és a felhasználó visszajelzését. */
export function nagyKezdobetu(s: string): string {
  return s.length > 0 ? s[0].toUpperCase() + s.slice(1) : s;
}
