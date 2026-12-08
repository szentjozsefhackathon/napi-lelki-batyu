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

/**
 * A direktórium-kártya dátuma: csak akkor szerepel benne az évszám, ha a
 * nap NEM az adott (összehasonlító) évben van - lásd a felhasználó
 * kérését: "December 3." az idei évben, de "2027. január 2." máskor.
 * Évszám nélkül a hónap nagy kezdőbetűs (ez a címke eleje), évszámmal
 * kicsi (mint eddig, az évszám-pont után).
 */
export function magyarDatumRovidenHaAzEv(iso: string, ezAzEv: number): string {
  const d = parseIso(iso);
  return d.getFullYear() === ezAzEv ? nagyKezdobetu(magyarDatumEvNelkul(iso)) : magyarDatum(iso);
}

/** Az első betűt nagybetűsíti - pl. a heti-címke sorok (seasonText a
 *  forrásban kisbetűs) mindig nagybetűvel kezdődjenek, lásd lib/hetek.ts
 *  hetiCimkek() és a felhasználó visszajelzését. */
export function nagyKezdobetu(s: string): string {
  return s.length > 0 ? s[0].toUpperCase() + s.slice(1) : s;
}
