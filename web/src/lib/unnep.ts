/**
 * unnep.ts - egy nap ünneplés(ek)ének slug-feloldása.
 *
 * Egy napon egy vagy több ünneplés lehet (lásd a terv "Döntések" szakaszát:
 * "Ünneplés az URL-ben névből képzett sluggal, egynél elhagyva"). Ez a
 * modul adja a közös logikát a napi címlap, a Mise és az Olvasmányok
 * útvonalak számára, hogy ne kelljen háromszor újraírni.
 */
import { egyediSlugok } from "./slug";
import type { Celebration, NapAdat } from "../data/tipusok";

export interface UnneplesSlug {
  celebration: Celebration;
  /** null, ha a napon csak egy ünneplés van (nincs az URL-ben). */
  slug: string | null;
}

export function unneplesSlugok(nap: NapAdat): UnneplesSlug[] {
  if (nap.celebration.length === 1) {
    return [{ celebration: nap.celebration[0], slug: null }];
  }
  const slugok = egyediSlugok(nap.celebration.map((c) => c.name));
  return nap.celebration.map((celebration, i) => ({
    celebration,
    slug: slugok[i],
  }));
}

/** Egy adott slug (vagy undefined, ha csak egy ünneplés van) feloldása. */
export function unneplesSlugAlapjan(
  nap: NapAdat,
  slug: string | undefined,
): UnneplesSlug | undefined {
  const lista = unneplesSlugok(nap);
  if (slug === undefined) {
    return lista.length === 1 ? lista[0] : undefined;
  }
  return lista.find((u) => u.slug === slug);
}
