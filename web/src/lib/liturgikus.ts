/**
 * liturgikus.ts - liturgikus szín és bűnbánati nap megjelenítése.
 *
 * Forrás: API.md "Liturgikus szín (colorId)" táblázata, és a régi
 * naptar.html színkódjai (`szinek` tömb).
 */

const SZIN_HEX: Record<string, string> = {
  "1": "#d80707", // piros
  "2": "#ffffff", // fehér
  "3": "#186420", // zöld
  "4": "#800080", // lila
  "5": "#f485ba", // rózsaszín
  "6": "#000000", // fekete
};

export function szinHex(colorId: string | undefined): string | null {
  if (!colorId) return null;
  return SZIN_HEX[colorId] ?? null;
}

/** Igaz, ha a szín "rózsaszín vagy lila" (választható, colorId 9). */
export function szinValaszthato(colorId: string | undefined): boolean {
  return colorId === "9";
}

/** A bűnbánati nap jele (†, ††, vagy †††), vagy üres string. */
export function bunbanatJel(dayOfPenance: number | undefined): string {
  if (!dayOfPenance) return "";
  return "†".repeat(Math.min(dayOfPenance, 3));
}

/**
 * A bűnbánati jel magyarázó szövege (title attribútumhoz).
 *
 * A pontos megnevezés a felhasználó által idézett egyházfegyelmi forrás
 * szerint (CIC 1249-1253; MKPK 1966. XII. 13-i rendelkezése, vö.:
 * Bűnbánat és Oltáriszentség Szertartáskönyv, Budapest 1976, 318.):
 * † bűnbánati nap, †† hústilalmi nap, ††† szigorú böjti nap. Ez NEM
 * ugyanaz, mint amit melyik NAP (dátum alapján) hordoz - lib.
 * data_transformer.dayOfPenance a Python oldalon ADJA a szintet, ez
 * csak a szöveges magyarázat hozzá.
 */
export function bunbanatCim(dayOfPenance: number | undefined): string {
  switch (dayOfPenance) {
    case 1:
      return "bűnbánati nap";
    case 2:
      return "hústilalmi nap";
    case 3:
      return "szigorú böjti nap";
    default:
      return "";
  }
}

/**
 * A vasárnapi (és kötelező ünnepi) kereszt magyarázó szövege - ez NEM a
 * bűnbánati jellel azonos jelentés, hanem a "pro populo" / "ad
 * intentionem Ordinarii" mise-kötelezettséget jelzi a plébánosok (és a
 * jog szerint érintettek) számára - lásd CIC 534. Mindig piros (lásd a
 * felhasználó visszajelzését), nem a tinta-színt örökli.
 */
/**
 * Hogy VALÓJÁBAN melyik nap "pro populo" nap (vasárnap vagy parancsolt
 * ünnep), azt a generátor dönti el (lib.data_transformer.isProPopuloDay,
 * lásd a `date.proPopulo` mezőt) - a frontend ezt csak megjeleníti, nem
 * számolja újra (lásd a felhasználó visszajelzését: "a frontend minél
 * kevesebbet gondolkozzon").
 */
export const PRO_POPULO_CIM =
  '"pro populo" (a népért bemutatandó) mise napja - CIC 534.';
