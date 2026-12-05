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
