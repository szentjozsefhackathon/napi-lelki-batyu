/**
 * hetek.ts - vasárnap-szombat hetek és a heti címke képzése.
 *
 * A hetet NEM (season, week) pár alapján csoportosítjuk, hanem a
 * vasárnapi dátum szerint - lásd a terv "A hét meghatározása" szakaszát:
 * a szezonazonosító hét közben is változhat (pl. advent I. -> advent II.
 * egy adott napon), és az kettévágna egy naptári hetet.
 */
import { addNap, datumIso, parseIso, vasarnapja } from "./datum";
import type { NapAdat } from "../data/tipusok";

/** Az adott nap hetének vasárnapja, ISO-dátumként - ez a hét URL-kulcsa. */
export function hetKulcsa(napIso: string): string {
  return datumIso(vasarnapja(parseIso(napIso)));
}

/** A hét hét napja (vasárnaptól szombatig), ISO-dátumokként. */
export function hetNapjai(vasarnapIso: string): string[] {
  const vasarnap = parseIso(vasarnapIso);
  return Array.from({ length: 7 }, (_, i) => datumIso(addNap(vasarnap, i)));
}

/**
 * Emberi heti címke a vasárnap celebrationjéből, pl. "adventi idő 2. hete".
 * A vasárnap első ünneplésének `seasonText` + `week` mezőjéből épül, mert
 * ez minden napon konzisztens az adott héten belül.
 */
export function hetiCimke(vasarnapAdat: NapAdat | undefined): string {
  const elso = vasarnapAdat?.celebration?.[0];
  if (!elso) return "";
  const het = elso.week ? `${elso.week}. hete` : "hete";
  return `${elso.seasonText} ${het}`;
}

/** Az adott napokat (ISO lista) vasárnap-szombat hetekbe csoportosítja. */
export function hetekbeCsoportositva(napok: NapAdat[]): Map<string, NapAdat[]> {
  const csoportok = new Map<string, NapAdat[]>();
  for (const nap of napok) {
    const kulcs = hetKulcsa(nap.date.ISO);
    const lista = csoportok.get(kulcs);
    if (lista) {
      lista.push(nap);
    } else {
      csoportok.set(kulcs, [nap]);
    }
  }
  return csoportok;
}
