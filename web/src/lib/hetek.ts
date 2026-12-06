/**
 * hetek.ts - vasárnap-szombat hetek és a heti címke képzése.
 *
 * A hetet NEM (season, week) pár alapján csoportosítjuk, hanem a
 * vasárnapi dátum szerint - lásd a terv "A hét meghatározása" szakaszát:
 * a szezonazonosító hét közben is változhat (pl. advent I. -> advent II.
 * egy adott napon), és az kettévágna egy naptári hetet.
 */
import { addNap, datumIso, parseIso, vasarnapja } from "./datum";
import { nagyKezdobetu } from "./format";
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
 * Emberi heti címkék, soronként - általában egyetlen elem (pl. "adventi
 * idő 2. hete"), DE a hét közben a szezon válthat (pl. advent 4. hete
 * karácsonyba fut át, ha dec. 25. erre a hétre esik) - ilyenkor minden
 * előforduló szezon saját sort kap, a megjelenítés dönti el, hogyan
 * törik tördelve (lásd het/[vasarnap]/index.astro, ahol <br>-ekkel,
 * nem egy string-ben kerülnek egymás alá).
 *
 * Az ELSŐ (a vasárnapé) "{seasonText} {week}. hete" formát kap, a
 * TOVÁBBIAK csak a saját seasonText-jüket - egy új szezonban a
 * vasárnaphoz képesti hét-sorszám már nem feltétlenül értelmes.
 */
export function hetiCimkek(hetNapjai: NapAdat[]): string[] {
  const eredmeny: string[] = [];
  let elozoSzezon: string | null = null;
  hetNapjai.forEach((nap, i) => {
    const cel = nap.celebration?.[0];
    if (!cel || cel.seasonText === elozoSzezon) return;
    elozoSzezon = cel.seasonText;
    if (i === 0) {
      const het = cel.week ? `${cel.week}. hete` : "hete";
      eredmeny.push(nagyKezdobetu(`${cel.seasonText} ${het}`));
    } else {
      eredmeny.push(nagyKezdobetu(cel.seasonText));
    }
  });
  return eredmeny;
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
