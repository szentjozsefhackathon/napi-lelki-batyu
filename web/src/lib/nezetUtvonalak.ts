/**
 * nezetUtvonalak.ts - közös getStaticPaths-logika a Mise és az Olvasmányok
 * nézethez (lásd a terv URL-sémáját).
 *
 * Három mód:
 * - "valaszto": több ünneplésű napon az unnep-szegmens nélküli cím egy
 *   választólap (lásd a terv "Mise (több ünneplés: választó)" sorát)
 * - "koznapi": az adott ünneplés alapértelmezett (parts) tartalma
 * - "sajat": az adott ünneplés saját/alternatív (parts2) tartalma, CSAK ha
 *   az adott nézeten (miseReszek/olvasmanyokReszek szűrve) ténylegesen
 *   különbözik a köznapitól (lásd a terv "parts2cause nem megbízható"
 *   pontját - a tartalmi eltérés dönt, nem a forrás szövege)
 */
import { ablakNapjai } from "../data/batyu";
import { vanErdemiKulonbseg } from "./parts";
import { unneplesSlugok } from "./unnep";
import type { Celebration, NapAdat, Part } from "../data/tipusok";

export type NezetMod = "valaszto" | "koznapi" | "sajat";

export interface NezetProps {
  mod: NezetMod;
  nap: NapAdat;
  cel?: Celebration;
  /** Az ünneplés slugja (null, ha a napon csak egy ünneplés van). */
  unnepSlug?: string | null;
  tobbUnnep: boolean;
}

export interface NezetUtvonal {
  params: { datum: string; unnep: string | undefined };
  props: NezetProps;
}

export function nezetUtvonalai(
  szuro: (parts: Part[] | undefined) => Part[],
): NezetUtvonal[] {
  const utak: NezetUtvonal[] = [];
  for (const nap of ablakNapjai()) {
    const tobbUnnep = nap.celebration.length > 1;
    if (tobbUnnep) {
      utak.push({
        params: { datum: nap.date.ISO, unnep: undefined },
        props: { mod: "valaszto", nap, tobbUnnep },
      });
    }
    for (const { celebration: cel, slug } of unneplesSlugok(nap)) {
      const koznapi = szuro(cel.parts);
      utak.push({
        params: { datum: nap.date.ISO, unnep: slug ?? undefined },
        props: { mod: "koznapi", nap, cel, unnepSlug: slug, tobbUnnep },
      });
      if (cel.parts2) {
        const sajat = szuro(cel.parts2);
        if (vanErdemiKulonbseg(koznapi, sajat)) {
          utak.push({
            params: { datum: nap.date.ISO, unnep: slug ? `${slug}/sajat` : "sajat" },
            props: { mod: "sajat", nap, cel, unnepSlug: slug, tobbUnnep },
          });
        }
      }
    }
  }
  return utak;
}
