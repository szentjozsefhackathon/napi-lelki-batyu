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
