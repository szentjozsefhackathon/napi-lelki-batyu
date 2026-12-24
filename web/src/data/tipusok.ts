/**
 * tipusok.ts - a napi_batyuk/*.json szerkezete.
 *
 * Csak amire ténylegesen szükségünk van kimondva, a többi mező `[key:
 * string]: unknown`-ként marad elérhető - a terv "Döntések" szakasza és a
 * "comunia" ismert korlát miatt fontos, hogy semmilyen mezőt ne dobjunk el
 * útközben, mert később (pl. a comunia címke) ezekre is szükség lesz.
 */

/** Egy előeste-bejegyzés a `date.anticipatedMass` listában. */
export interface EloesteBejegyzes {
  type: "vigília" | "másnapról";
  /** A holnapi ünneplés neve. */
  name: string;
  /** Helyi (egyházmegyei, rendi) előesténél a közösség, az általánosnál null. */
  local: LocalAdat | null;
}

/** Egy elmaradó vagy áthelyezett ünneplés a `date.celebrationShifts` listában
 *  (T-11, T-22). Az áthelyezés a RÉGI (törzs-)napon áll, a célnapon nincs. */
export interface EltolodasBejegyzes {
  type: "elmarad" | "áthelyezve";
  name: string;
  /** A liturgikus rang száma (kisebb = magasabb). */
  level: number;
  /** Az áthelyezés célnapja (ISO); elmaradásnál null. */
  movedTo: string | null;
  /** A rend vagy közösség, akire az eltérés vonatkozik; az alapnaptárnál null. */
  local: LocalAdat | null;
  /** Az alap elmaradásánál azok a rendek, ahol a szent a napon ott van („kivéve"). */
  except: LocalAdat[];
}

export interface Datum {
  ISO: string;
  dayOfYear: string;
  dayofWeek: string;
  dayofWeekText: string;
  /** "pro populo" kötelezettség napja (vasárnap vagy parancsolt ünnep) -
   *  a generátor (lib.data_transformer.isProPopuloDay) számolja, a
   *  frontend csak megjeleníti, nem dönt róla. */
  proPopulo: boolean;
  /** "Előeste" (T-14): ha a mai nap esti szentmiséjén már a holnapi
   *  ünneplést kell venni. Lista, üres ha nincs; az általános bejegyzés
   *  (`local: null`) az első, utána a helyi (egyházmegyei, rendi) főünnepek
   *  előestéi. `type`: `"vigília"` ha a holnapi ünneplés saját vigília-mise,
   *  `"másnapról"` ha a holnap saját szövegeit vesszük. A generátor
   *  (lib.data_transformer.determineAnticipatedMass és
   *  .localAnticipatedMasses) számolja, a frontend csak megjeleníti. */
  anticipatedMass: EloesteBejegyzes[];
  /** A nap elmaradó és áthelyezett ünneplései (T-11, T-22), üres lista, ha
   *  nincs. A generátor (lib.calendar_shifts.shiftEntries) számolja. */
  celebrationShifts: EltolodasBejegyzes[];
  /** A nap GY/V jelölése a nyomtatott direktórium szerint (T-17): `gy` a
   *  gyászmise, `v` a rituális/votív/különféle alkalmakra szóló misék
   *  szintje, 0-3. A generátor (lib.gyv_processor) számolja, a frontend
   *  csak megjeleníti. */
  massRules: { gy: number; v: number } | null;
}

/** Egyetlen comunia-bejegyzés (lásd a terv "Ismert korlát" szakaszát). */
export interface ComuniaBejegyzes {
  "#text": string;
  "@Id": string;
  [key: string]: unknown;
}

/**
 * Egy olvasmányrész (short_title szerint: olvasmány, zsoltár, szentlecke,
 * alleluja, evangélium, kezdőének, könyörgés, egyetemes könyörgések, stb.)
 *
 * A `parts`/`parts2` olvasásának szabálya (lásd a tervet): az azonos
 * short_title-ű, egymás utáni elemek SOROZATOT alkotnak (pl. a húsvéti
 * vigília hét olvasmánya). Alternatívát az jelöl, hogy egy elem maga is
 * tömb (Part[]) - ott a `cause` mondja meg a különbséget, vagy ha nincs
 * `cause`, szabadon választható.
 */
export interface PartAdat {
  short_title?: string | null;
  title?: string | null;
  ref?: string | null;
  teaser?: string | null;
  text?: string | null;
  ending?: string | null;
  cause?: string | null;
  tone?: string | null;
  response?: string | null;
  responseRef?: string | null;
  verses?: string[] | null;
  alleluiaValasz?: boolean | string | null;
  /** Az egyetemes könyörgés szerkezetes mezői, ha a generátor átadja őket
   *  (6. fázis - amíg nincs meg, a `text`-re esünk vissza). */
  intro?: string | null;
  prayers?: string[] | null;
  outro?: string | null;
  /** A közös megjelölése, ha majd lesz (lásd "Ismert korlát a közös
   *  választása"); egyelőre szinte sosem jelenik meg. */
  comunia?: string | null;
  /** Emberi címke az átvett miseproprium forrására (6. fázis). */
  propria?: string | null;
  /** Prefáció (T-4): téma-sor, misekönyvi oldal (szövegként, pl. "440;
   *  ünnepélyes dallammal 1066") és "mikor mondjuk". A `title` a prefáció
   *  címe; a `text` a párbeszéddel kezdődik. A csak hivatkozás tételeknek
   *  nincs `text`-jük. */
  subtitle?: string | null;
  page?: string | null;
  usage?: string | null;
  [key: string]: unknown;
}

/** Egy part lehet egyszerű tétel, vagy alternatívák listája. */
export type Part = PartAdat | PartAdat[];

/** Helyi ünneplés leírása (egyházmegye, templom, szerzetesrend) - lásd API.md
 *  "Helyi ünneplések". Az általános ünneplésen a `local` null. */
export interface LocalAdat {
  scope: "terület" | "templom" | "közösség";
  id: string | null;
  who: string[];
  note: string | null;
}

/** Egy választható közös mise: a szentnél hiányzó tételek ebből vehetők
 *  (lásd API.md "Közös misék"). Az első szövege már a `parts`/`parts2`-ben van. */
export interface KozosMise {
  id: string;
  name: string;
  /** A mise sorszáma a csoportban; null, ha a csoportban csak egy van. */
  number: number | null;
  parts: Part[];
}

export interface Celebration {
  dateISO: string;
  yearLetter?: string;
  yearParity?: string;
  week?: string;
  dayofWeek?: number;
  weekOfPsalter?: string;
  season: string;
  seasonText: string;
  typeLocal?: string | null;
  level: string;
  required?: string;
  name: string;
  title: string;
  celebrationType?: string;
  readingsBreviarId?: string;
  readingsId?: string;
  ferialReadingsId?: string;
  volumeOfBreviary?: string;
  colorId?: string;
  colorText?: string;
  comunia?: ComuniaBejegyzes[] | null;
  /** A választható közös misék, ha a szentnek nincs meg minden saját tétele. */
  propria?: KozosMise[];
  celebrationKey: number;
  local?: LocalAdat | null;
  dayOfPenance?: number;
  gloria?: string;
  credo?: string;
  parts: Part[];
  parts2?: Part[];
  parts2cause?: string | null;
  teaser?: string | null;
  commentary?: unknown;
  image?: string | null;
  [key: string]: unknown;
}

/** A nap egy megjegyzése (readings/megjegyzesek.json, lásd
 *  lib/note_processor.py): világnap, gyűjtés, liturgikus megjegyzés. A
 *  `short` a direktórium-kártyára, a `text` a napi nézetbe való; a kettő
 *  közül legalább az egyik megvan. */
export interface Megjegyzes {
  id: string;
  title: string;
  short: string | null;
  text: string | null;
}

export interface NapAdat {
  date: Datum;
  /** Az ÁLTALÁNOS ünneplések (a betöltő választja le a helyieket, hogy a
   *  mai oldalak és linkek változatlanul az általánosakkal dolgozzanak). */
  celebration: Celebration[];
  /** A helyi ünneplések (egyházmegye, templom, rend), a generált lista végéről. */
  helyi: Celebration[];
  /** A nap megjegyzései - a generátor mindig kiírja, üresen is. */
  notes: Megjegyzes[];
}
