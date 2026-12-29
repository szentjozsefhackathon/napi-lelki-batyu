/**
 * idezet.mjs - a képek (og, lelkipakk) felirata: idézőjel CSAK akkor jár, ha
 * a szöveg szó szerint megvan a nap valamelyik szentírási szövegében. A
 * lekcionárium mottója (teaser), a könyörgés vagy a "Vö." hivatkozású,
 * átalakított vers nem idézet.
 */

const SZENTIRASI = ["olvasmány", "szentlecke", "evangélium", "passió", "zsoltár", "alleluja"];
// Ezek a mezők nem a szentírás szövegét tartalmazzák
const KIMARAD = new Set(["teaser", "title", "ref", "short_title", "ending", "tone", "type"]);

/** Csak a szavak, kisbetűvel: a jelölés, írásjel és tördelés nem számít. */
const szavak = (s) =>
  " " + (s.replace(/<br\s*\/?>/g, " ").replace(/<[^>]*>/g, "").toLowerCase().match(/[\p{L}\p{N}]+/gu) ?? []).join(" ") + " ";

function* szovegek(o) {
  if (typeof o === "string") yield o;
  else if (o && typeof o === "object")
    for (const [kulcs, ertek] of Object.entries(o)) if (!KIMARAD.has(kulcs)) yield* szovegek(ertek);
}

/** A nap (napi_batyuk JSON) szentírási részei, a választható változatokkal. */
function* reszek(nap) {
  for (const cel of nap.celebration)
    for (const p of [...(cel.parts ?? []), ...(cel.parts2 ?? [])].flat(2))
      if (SZENTIRASI.includes(p?.short_title) && !/^\s*vö/i.test(p.ref ?? "")) yield p;
}

export function pontosIdezet(szoveg, nap) {
  const keresett = szavak(szoveg);
  if (keresett.trim() === "") return false;
  return [...reszek(nap)].some((p) => [...szovegek(p)].some((t) => szavak(t).includes(keresett)));
}

/** A kiírandó felirat: pontos idézet „idézőjelben”, minden más anélkül. */
export function felirat(szoveg, nap) {
  if (!pontosIdezet(szoveg, nap)) return szoveg;
  return `„${belsoIdezet(kulsoNelkul(szoveg))}”`;
}

/** Leveszi a teljes szöveget körülfogó idézőjelpárt. Az „A” és „B” alak nem
 *  ilyen: ott a belső rész idézőjelei nem párosak. */
function kulsoNelkul(szoveg) {
  const belso = /^[„"](.*)[”"]$/s.exec(szoveg)?.[1];
  if (belso === undefined) return szoveg;
  let melyseg = 0;
  for (const jel of belso.match(/[„”]/g) ?? []) if ((melyseg += jel === "„" ? 1 : -1) < 0) return szoveg;
  return belso;
}

/** A belső idézőjelek »…« alakra: szó elején nyitó, egyébként záró. */
const belsoIdezet = (szoveg) =>
  szoveg.replace(/[„“”"]/g, (jel, i) => (jel === "„" || (jel !== "”" && /^$|[\s(–-]/.test(szoveg.charAt(i - 1))) ? "»" : "«"));

const first = (p) => (Array.isArray(p) ? p[0] : p);
const clean = (s) => (s ?? "").replace(/<br\s*\/?>/g, " ").replace(/<[^>]*>/g, "").replace(/\*/g, "").replace(/\s+/g, " ").trim();

/** A nap kézi kiemelése. Évhez kötött olvasmány idézete csak a saját évében
 *  érvényes: előbb az "|I" / "|II" kulcs, majd a sima kulcs, ha az "ev"
 *  mezője egyezik vagy nincs. */
export function kiemeles(celebration, kiemelesek) {
  const { readingsId, yearParity } = celebration;
  const sajat = kiemelesek[`${readingsId}|${yearParity}`];
  if (sajat) return sajat;
  const kozos = kiemelesek[readingsId];
  return kozos && (!kozos.ev || kozos.ev === yearParity) ? kozos : null;
}

/** A lelkipakk kép szövege: highlighted quote, else gospel motto, else psalm response, else first reading motto. */
export function kartyaIdezet(celebration, kiemelesek) {
  const picked = kiemeles(celebration, kiemelesek);
  if (picked?.szoveg) return { text: clean(picked.szoveg), ref: picked.ref };
  const part = (title) => (celebration.parts ?? []).map(first).find((p) => p?.short_title === title);
  for (const [title, field] of [["evangélium", "teaser"], ["zsoltár", "response"], ["olvasmány", "teaser"]]) {
    const p = part(title);
    const text = clean(p?.[field]).replace(/\s*\([^)]*tónus[^)]*\)/g, "");
    if (text) return { text, ref: p.ref };
  }
  return null;
}
