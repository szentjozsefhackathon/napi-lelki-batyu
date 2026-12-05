/**
 * datum.ts - megosztott dátum-segédfüggvények.
 *
 * Csak naptári (nem óra/időzóna-függő) számolásra - minden dátum helyi idő
 * szerinti éjfélre normalizálva, hogy a hónap/nap léptetés ne csússzon el
 * nyári időszámítás-váltáskor.
 */

export function parseIso(iso: string): Date {
  const [ev, honap, nap] = iso.split("-").map(Number);
  return new Date(ev, honap - 1, nap);
}

export function datumIso(d: Date): string {
  const ev = d.getFullYear();
  const honap = String(d.getMonth() + 1).padStart(2, "0");
  const nap = String(d.getDate()).padStart(2, "0");
  return `${ev}-${honap}-${nap}`;
}

export function addNap(d: Date, n: number): Date {
  const uj = new Date(d);
  uj.setDate(uj.getDate() + n);
  return uj;
}

export function addHonap(d: Date, n: number): Date {
  const uj = new Date(d);
  uj.setMonth(uj.getMonth() + n);
  return uj;
}

/** A hét vasárnapja (0 = vasárnap), az adott dátum napjával bezárólag. */
export function vasarnapja(d: Date): Date {
  return addNap(d, -d.getDay());
}
