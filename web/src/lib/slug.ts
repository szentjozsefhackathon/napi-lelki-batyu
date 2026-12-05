/**
 * slug.ts - magyar ékezetek kezelése URL-slugokhoz, ütközésfeloldással.
 *
 * Nem kell sorszámos tartalék cím, és a slug nem kell stabil legyen
 * hosszú távon (lásd a terv "Döntések" szakaszát: "a linkek pár év alatt
 * úgyis elavulnak") - de egy adott napon belül, az aznapi ünneplések
 * között egyedinek kell lennie.
 */

const EKEZET_TERKEP: Record<string, string> = {
  á: "a", é: "e", í: "i", ó: "o", ö: "o", ő: "o", ú: "u", ü: "u", ű: "u",
  Á: "a", É: "e", Í: "i", Ó: "o", Ö: "o", Ő: "o", Ú: "u", Ü: "u", Ű: "u",
};

export function slugify(szoveg: string): string {
  let s = szoveg.trim();
  s = s.replace(/[áéíóöőúüűÁÉÍÓÖŐÚÜŰ]/g, (ch) => EKEZET_TERKEP[ch] ?? ch);
  s = s.toLowerCase();
  s = s.replace(/[^a-z0-9]+/g, "-");
  s = s.replace(/^-+|-+$/g, "");
  return s || "unnep";
}

/**
 * Egy nap ünneplés-listájához egyedi slugokat ad, azonos sorrendben.
 * Ütközés esetén -2, -3, ... sorszámot told a slug végéhez.
 */
export function egyediSlugok(nevek: string[]): string[] {
  const alapSlugok = nevek.map(slugify);
  const elofordulas = new Map<string, number>();
  for (const s of alapSlugok) {
    elofordulas.set(s, (elofordulas.get(s) ?? 0) + 1);
  }
  const eddigiSorszam = new Map<string, number>();
  return alapSlugok.map((s) => {
    const osszesen = elofordulas.get(s) ?? 1;
    if (osszesen <= 1) return s;
    const sorszam = (eddigiSorszam.get(s) ?? 0) + 1;
    eddigiSorszam.set(s, sorszam);
    return sorszam === 1 ? s : `${s}-${sorszam}`;
  });
}
