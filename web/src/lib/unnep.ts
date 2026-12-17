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

/**
 * A nap helyi ünneplései (egyházmegye, templom, rend), mindig névvel képzett
 * sluggal (a helyi ünneplésnek nincs "alapértelmezett", slug nélküli címe).
 *
 * Ha a helyi ünneplés neve megegyezik egy általános ünneplésével (pl. Szent Mór
 * pécsi főünnepe az általános emléknap mellett), a rangja is bekerül a slugba;
 * ha a neve egyedi (pl. "Vác: A székesegyház felszentelése"), a slug a puszta
 * névből jön, így a korábban már létező linkek is élnek. A hely neve szándékosan
 * NEM kerül bele: egy ünneplés több helyé is lehet, és a felsorolás bővülésekor
 * a link ne változzon.
 */
export function helyiUnneplesek(nap: NapAdat): UnneplesSlug[] {
  const altalanosNevek = new Set(nap.celebration.map((c) => c.name));
  const nevek = nap.helyi.map((c) => {
    // Szerzetesrendnél mindig a rend jele a végződés (RR-24), így egy később
    // letöltött rend nem mozdítja el a meglévő linkeket. A név az első vesszőig
    // kell csak, mert a rendi nevek néha egész mondatok.
    if (c.local?.id) return `${c.name.split(/[,;]/)[0]} ${c.local.id}`;
    return altalanosNevek.has(c.name) ? `${c.name} helyi ${c.celebrationType ?? ""}` : c.name;
  });
  // Az általános nevek is bekerülnek az egyediség-ellenőrzésbe (elöl állnak, így
  // az ő slugjuk nem változik), a helyiek az utánuk következő szeletet kapják.
  const slugok = egyediSlugok([...nap.celebration.map((c) => c.name), ...nevek]).slice(
    nap.celebration.length,
  );
  return nap.helyi.map((celebration, i) => ({ celebration, slug: slugok[i] }));
}

/** A helyi ünneplés helyeinek emberi felsorolása ("A, B és C"). */
export function helyLista(c: Celebration): string {
  const who = c.local?.who ?? [];
  if (who.length <= 1) return who[0] ?? "";
  return `${who.slice(0, -1).join(", ")} és ${who[who.length - 1]}`;
}

/**
 * A helyi ünneplés neve elé írandó szöveg, kettősponttal ("Pécsi Egyházmegye: ").
 * Ha a név már a hellyel kezdődik ("Vác: A székesegyház felszentelése"), nem
 * ismételjük; szerzetesi templomnál ilyenkor az áll ott, hogy kié a templom.
 */
export function helyElotag(c: Celebration): string {
  const hely = helyLista(c);
  if (!hely) return "";
  if (!c.name.startsWith(`${hely}:`)) return `${hely}: `;
  const note = c.local?.id ? c.local.note : null;
  return note ? `${note[0].toUpperCase()}${note.slice(1)}: ` : "";
}

/** Egy adott slug (vagy undefined, ha csak egy általános ünneplés van) feloldása. */
export function unneplesSlugAlapjan(
  nap: NapAdat,
  slug: string | undefined,
): UnneplesSlug | undefined {
  const lista = unneplesSlugok(nap);
  if (slug === undefined) {
    return lista.length === 1 ? lista[0] : undefined;
  }
  return lista.find((u) => u.slug === slug) ?? helyiUnneplesek(nap).find((u) => u.slug === slug);
}
