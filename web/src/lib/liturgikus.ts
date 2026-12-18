/**
 * liturgikus.ts - liturgikus szín és bűnbánati nap megjelenítése.
 *
 * Forrás: API.md "Liturgikus szín (colorId)" táblázata, és a régi
 * naptar.html színkódjai (`szinek` tömb).
 */

const EGYSZINU: Record<string, string> = {
  "1": "#d80707", // piros
  "2": "#ffffff", // fehér
  "3": "#186420", // zöld
  "4": "#800080", // lila
  "5": "#f485ba", // rózsaszín
  "6": "#000000", // fekete
};

/**
 * Osztott színek (két liturgikus szín közül választható, vagy a nap
 * folyamán kettő is érvényes) - fele-fele, balról jobbra (lásd a
 * felhasználó eredeti CSS-ötletét: "varázsoltam egy olyan gömböt CSS-sel
 * aminek a fele ilyen, fele olyan színű"). Forrás: a tényleges generált
 * adat (2025-2028) - ezek azok a colorId-k, amik az API.md "Liturgikus
 * szín" táblázatában `colorText`-ben "|"-vel vannak jelölve.
 */
const OSZTOTT_SZIN: Record<string, [string, string]> = {
  "7": [EGYSZINU["4"], EGYSZINU["6"]], // lila|fekete - Halottak napja
  "8": [EGYSZINU["4"], EGYSZINU["2"]], // lila|fehér - Nagycsütörtök
  "9": [EGYSZINU["5"], EGYSZINU["4"]], // rózsaszín|lila - Gaudete/Laetare vasárnap
};

/**
 * A liturgikus szín CSS `background` értéke - egyszínű colorId-nál sima
 * szín, osztott colorId-nál (7/8/9) fele-fele lineáris gradiens. Mindkét
 * forma közvetlenül használható `background:`-ként, akár kör (pötty),
 * akár csík alakú elemen.
 */
export function szinHatter(colorId: string | undefined): string | null {
  if (!colorId) return null;
  if (colorId in OSZTOTT_SZIN) {
    const [a, b] = OSZTOTT_SZIN[colorId];
    return `linear-gradient(to right, ${a} 50%, ${b} 50%)`;
  }
  return EGYSZINU[colorId] ?? null;
}

/**
 * Igaz, ha a szín (egyszínűként vagy az osztott szín egyik feleként)
 * fehéret tartalmaz - ilyenkor kell egy halvány szegély, különben a
 * fehér rész beleolvadna a papír-háttérbe.
 */
export function szinSzegelyKell(colorId: string | undefined): boolean {
  if (!colorId) return false;
  if (colorId === "2") return true;
  const osztott = OSZTOTT_SZIN[colorId];
  return osztott ? osztott.includes(EGYSZINU["2"]) : false;
}

/**
 * Az osztott liturgikus szín ("lila|fehér") emberi, "vagy"-gyal összefűzött
 * alakja ("lila vagy fehér") - lásd a SEO-terv RSS-Döntését: a nyers "|"-t
 * nem akarjuk a feedbe tenni. Egyszínű `colorText`-en (nincs benne "|")
 * nem változtat.
 */
export function szinSzoveg(colorText: string | undefined): string {
  if (!colorText) return "";
  return colorText.replace(/\|/g, " vagy ");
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
 * A GY/V jelölés (T-17) rövid megfejtése a `?` jel tooltipjéhez, pl.
 * "Temetési mise mondható. Votív mise csak engedéllyel." - csak az, hogy
 * MI mondható, nem az, hogy MIKOR (az a "Mi ez?" lap #gy-v szakasza).
 * A szintek jelentése: lásd lib/gyv_processor.py a generátorban.
 */
export function gyvCim(gy: number, v: number): string {
  const gyaszmise =
    ["Gyászmise nem mondható.", "Temetési mise mondható.", "Gyászmise mondható (halálhír, temetés, első évforduló).", "Megemlékező gyászmise is mondható."][gy] ?? "";
  const votiv =
    [
      "Rituális és votív mise nem mondható.",
      "Rituális mise mondható, votív mise csak az ordinárius engedélyével.",
      "Votív mise a templomigazgató vagy a miséző pap megítélése szerint.",
      "Votív mise szabadon mondható.",
    ][v] ?? "";
  return `${gyaszmise} ${votiv}`.trim();
}

/**
 * A vasárnapi (és parancsolt ünnepi) kereszt magyarázó szövege - ez NEM a
 * bűnbánati jellel azonos jelentés, hanem a "pro populo" / "ad
 * intentionem Ordinarii" mise-kötelezettséget jelzi a plébánosok (és a
 * jog szerint érintettek) számára - lásd CIC 534. Mindig piros (lásd a
 * felhasználó visszajelzését), nem a tinta-színt örökli.
 *
 * Hogy VALÓJÁBAN melyik nap "pro populo" nap (vasárnap vagy parancsolt
 * ünnep), azt a generátor dönti el (lib.data_transformer.isProPopuloDay,
 * lásd a `date.proPopulo` mezőt) - a frontend ezt csak megjeleníti, nem
 * számolja újra (lásd a felhasználó visszajelzését: "a frontend minél
 * kevesebbet gondolkozzon").
 */
export const PRO_POPULO_CIM =
  '"pro populo" (a népért bemutatandó) mise napja - CIC 534.';

/**
 * Az ünnep rangjának megjelenítendő szövege és stílusosztálya (RR-7) - a
 * naptár-nézetben és a direktórium-kártyán egyaránt ugyanez a szabály:
 *
 * - "köznap" és "saját szöveg": nem jelenik meg semmi (`null`) - a
 *   felhasználó visszajelzése szerint ezek nem adnak érdemi információt.
 * - "tetszés szerinti emléknap": változatlanul kisbetűvel, dőlten.
 * - "emléknap": "Emléknap", nagy kezdőbetűvel, sima stílusban.
 * - "ünnep": "Ünnep", nagy kezdőbetűvel, pirosan.
 * - "főünnep": "FŐÜNNEP", csupa nagybetűvel, pirosan.
 *
 * Minden más (ismeretlen) `celebrationType` szintén `null` - korábban a
 * hívó oldal `rang: ${level}` tartalékra esett vissza, ezt a felhasználó
 * kérésére megszüntettük: ismeretlen típust sem írunk ki.
 */
export function rangSzoveg(
  celebrationType: string | undefined,
): { szoveg: string; osztaly?: "dolt" | "piros" } | null {
  switch (celebrationType) {
    case "tetszés szerinti emléknap":
      return { szoveg: celebrationType, osztaly: "dolt" };
    case "emléknap":
      return { szoveg: "Emléknap" };
    case "megemlékezésül":
      return { szoveg: "megemlékezésül", osztaly: "dolt" };
    case "ünnep":
      return { szoveg: "Ünnep", osztaly: "piros" };
    case "főünnep":
      return { szoveg: "FŐÜNNEP", osztaly: "piros" };
    default:
      return null;
  }
}

/**
 * A rangSzoveg() rövidített alakja a naptár-nézet tömör táblázatához -
 * ugyanaz a szabály (lásd ott), csak a szöveg egy-két betűre rövidítve:
 * "e" (tetszés szerinti emléknap, kisbetű, dőlt), "m" (megemlékezésül,
 * dőlt), "E" (emléknap), "Ü"
 * (ünnep, piros), "FÜ" (főünnep, piros). Köznap/saját szöveg/egyéb: `null`.
 *
 * A "megemlékezésül" (T-10) jelölése "m" (dőlt), hogy a naptárban se
 * keveredjen az "e"/"E" emléknappal.
 */
export function rangRovidSzoveg(
  celebrationType: string | undefined,
): { szoveg: string; osztaly?: "dolt" | "piros" } | null {
  switch (celebrationType) {
    case "megemlékezésül":
      return { szoveg: "m", osztaly: "dolt" };
    case "tetszés szerinti emléknap":
      return { szoveg: "e", osztaly: "dolt" };
    case "emléknap":
      return { szoveg: "E" };
    case "ünnep":
      return { szoveg: "Ü", osztaly: "piros" };
    case "főünnep":
      return { szoveg: "FÜ", osztaly: "piros" };
    default:
      return null;
  }
}
