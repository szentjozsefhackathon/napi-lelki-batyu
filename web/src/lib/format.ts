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
 * A heti nézet élőfejének dátum-intervalluma ("2026. november 7 - 12."),
 * lásd RR-11: a liturgikus címke helyett ez áll az élőfejben, mert
 * időbeli kapaszkodót ad a hétnek. Három eset: azonos hónapban csak a
 * nap ismétlődik ("7 - 12."), azonos éven belüli hónapváltásnál a
 * második hónap is kiírva ("november 25 - december 5."), évváltásnál
 * mindkét oldal teljes dátum ("2026. december 25 - 2027. január 2.").
 */
export function hetiDatumTartomany(elsoIso: string, utolsoIso: string): string {
  const d1 = parseIso(elsoIso);
  const d2 = parseIso(utolsoIso);
  const ev1 = d1.getFullYear();
  const ev2 = d2.getFullYear();
  const honap1 = HONAPOK[d1.getMonth()];
  const honap2 = HONAPOK[d2.getMonth()];
  const nap1 = d1.getDate();
  const nap2 = d2.getDate();

  if (ev1 !== ev2) {
    return `${ev1}. ${honap1} ${nap1} - ${ev2}. ${honap2} ${nap2}.`;
  }
  if (honap1 !== honap2) {
    return `${ev1}. ${honap1} ${nap1} - ${honap2} ${nap2}.`;
  }
  return `${ev1}. ${honap1} ${nap1} - ${nap2}.`;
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
