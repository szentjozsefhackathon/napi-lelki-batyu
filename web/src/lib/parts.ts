/**
 * parts.ts - a `parts`/`parts2` olvasásának közös szabálya (lásd a terv
 * 3. fázisát és a "parts olvasásának szabálya" dobozt).
 *
 * A lista SORRENDJE TARTALMI: az azonos short_title-ű, egymás utáni elemek
 * sorozatot alkotnak (pl. a húsvéti vigília hét olvasmánya, mindegyik a
 * saját zsoltárával) - nem alternatívák. Alternatívát az jelöl, hogy egy
 * elem maga is TÖMB; a benne lévő tételek `cause` mezője mondja meg a
 * különbséget ("rövidebb forma", "A évben"), vagy ha nincs `cause`, szabadon
 * választható (ez a mai állapota a több hívek könyörgésének is, lásd a terv
 * "Ismert korlát" szakaszát).
 *
 * Ismeretlen mezőt SOHA nem dobunk el (a `PartAdat` típus `[key: string]:
 * unknown`-t enged) - a jövőbeli `comunia` címke emiatt nem fog renderelő-
 * átírást igényelni.
 */
import { slugify } from "./slug";
import type { KozosMise, Part, PartAdat } from "../data/tipusok";

export function alternativa(p: Part): p is PartAdat[] {
  return Array.isArray(p);
}

/** Olvasmány/szentlecke/evangélium jellegű tételek - lásd Tetel.astro
 *  radiosValaszto: ezeknél a szabadon választható alternatívák nem egymás
 *  alá rendezett teljes szöveggel, hanem kattintható ref-választóval
 *  jelennek meg (lásd radiosValasztoKell/radioCsoportId lent). Közös
 *  helyen van, mert a napi lap előnézete (TetelElonezet.astro) is
 *  ugyanezt a döntést és ugyanazt a csoport-id-t kell hogy használja,
 *  amit a Tetel.astro belsejében lévő rádiógombok. */
export const OLVASMANY_JELLEGU = new Set([
  "olvasmány",
  "első olvasmány",
  "második olvasmány",
  "harmadik olvasmány",
  "negyedik olvasmány",
  "ötödik olvasmány",
  "hatodik olvasmány",
  "hetedik olvasmány",
  "szentlecke",
  "evangélium",
]);

/** Igaz, ha ennek a tételnek a kattintható ref-választót kell adni
 *  (lásd OLVASMANY_JELLEGU fent). */
export function radiosValasztoKell(p: Part): boolean {
  return alternativa(p) && OLVASMANY_JELLEGU.has(partCime(p) ?? "");
}

/** A rádiógombok közös `name`/id-előtagja - a változatok ref-jéből
 *  képzett, stabil azonosító, hogy a napi lap előnézete (ami a fejlécet
 *  a Tetel.astro-tól függetlenül, a <summary>-ben rajzolja ki) pontosan
 *  ugyanazt az id-t tudja használni a <label for>-ban. */
export function radioCsoportId(valtozatok: PartAdat[]): string {
  return `alt-${slugify(valtozatok.map((v) => v.ref ?? "").join("-"))}`;
}

/** Egy part "vezető" változata - alternatíva esetén az első elem. */
export function vezetoValtozat(p: Part): PartAdat {
  return alternativa(p) ? p[0] : p;
}

export function partCime(p: Part): string | null {
  return vezetoValtozat(p)?.short_title ?? null;
}

/** Az alternatíva egy változatának magyarázata ("rövidebb forma", stb.),
 *  vagy null, ha szabadon választható. */
export function valtozatOka(valtozat: PartAdat): string | null {
  return valtozat.cause ?? null;
}

/** A Mise nézeten megjelenő tételek short_title-jei, a könyvbeli sorrendben.
 *  A "szertartás" (hamvazás, lábmosás stb.) helyét mindig a `parts` adja. */
export const MISE_TETELEK = [
  "szertartás",
  "kezdőének",
  "könyörgés",
  "felajánló könyörgés",
  "prefáció",
  "áldozási ének",
  "áldozás utáni könyörgés",
  "könyörgés a népért",
] as const;

/** Az Olvasmányok nézeten megjelenő tételek short_title-jei. */
export const OLVASMANYOK_TETELEK = [
  "olvasmány",
  "első olvasmány",
  "második olvasmány",
  "harmadik olvasmány",
  "negyedik olvasmány",
  "ötödik olvasmány",
  "hatodik olvasmány",
  "hetedik olvasmány",
  "zsoltár",
  "szentlecke",
  "evangélium előtti vers",
  "alleluja",
  "szekvencia",
  "passió",
  "evangélium",
] as const;

export const HIVEK_KONYORGESE_CIM = "egyetemes könyörgések";

function szures(parts: Part[] | undefined, cimek: readonly string[]): Part[] {
  return (parts ?? []).filter((p) => {
    const cim = partCime(p);
    return cim !== null && cimek.includes(cim);
  });
}

/** Nagypéntek egyetemes könyörgései: a misekönyv saját szövege, rubrikákkal
 *  (nincs `intro`/`prayers`), ezért szertartásként jelenik meg. */
export function szertartasosKonyorgesek(p: Part): boolean {
  const v = vezetoValtozat(p);
  return partCime(p) === HIVEK_KONYORGESE_CIM && Boolean(v.text) && !v.intro && !v.prayers?.length;
}

/** A Mise nézethez tartozó részek, eredeti sorrendben megtartva. */
export function miseReszek(parts: Part[] | undefined): Part[] {
  return (parts ?? []).filter(
    (p) => szures([p], MISE_TETELEK).length > 0 || szertartasosKonyorgesek(p),
  );
}

/** A Mise nézet egy tétele: a szent sajátja (`misek: null`), vagy egy közös
 *  mise tétele, amely csak a felsorolt sorszámú misék választásakor látszik. */
export interface MiseTetel {
  part: Part;
  misek: number[] | null;
}

/** A Mise nézet tételei a választható közös misékkel. Az azonos szövegű
 *  közös tételek (pl. ugyanaz a prefáció) egyszer szerepelnek. */
export function miseTetelek(reszek: Part[], kozosMisek: KozosMise[]): MiseTetel[] {
  if (kozosMisek.length === 0) return reszek.map((part) => ({ part, misek: null }));
  const kozosCimek = new Set(kozosMisek.flatMap((m) => m.parts.map(partCime)));
  const tetelek: MiseTetel[] = reszek
    .filter((p) => !kozosCimek.has(partCime(p)))
    .map((part) => ({ part, misek: null }));
  const lattuk = new Map<string, MiseTetel>();
  kozosMisek.forEach((mise, i) => {
    for (const part of mise.parts) {
      const kulcs = JSON.stringify(part, (k, v) => (k === "propria" ? undefined : v));
      const volt = lattuk.get(kulcs);
      if (volt) {
        volt.misek!.push(i);
        // Több misében is szerepel: egyetlen mise neve félrevezető címke volna
        volt.part = alternativa(volt.part)
          ? volt.part.map((v) => ({ ...v, propria: null }))
          : { ...volt.part, propria: null };
      } else {
        const uj = { part, misek: [i] };
        lattuk.set(kulcs, uj);
        tetelek.push(uj);
      }
    }
  });
  const sorrend = (t: MiseTetel) => (MISE_TETELEK as readonly string[]).indexOf(partCime(t.part) ?? "");
  return tetelek.sort((a, b) => sorrend(a) - sorrend(b));
}

/** Az Olvasmányok nézethez tartozó részek, eredeti sorrendben megtartva. */
export function olvasmanyokReszek(parts: Part[] | undefined): Part[] {
  return szures(parts, OLVASMANYOK_TETELEK);
}

/** A hívek könyörgése tétel(ek) - több is lehet, ilyenkor már a forrásban
 *  is helyesen egyetlen beágyazott listaként szerepelnek. */
export function hivekKonyorgeseReszek(parts: Part[] | undefined): Part[] {
  return szures(parts, [HIVEK_KONYORGESE_CIM]);
}

/** Az "info" tétel(ek) - rövid, szabad szöveges megjegyzés (pl. "ennek az
 *  emléknapnak saját olvasmányai vannak") - lásd a felhasználó kérését:
 *  csak a napi címlapon jelenik meg, a Mise/Olvasmányok lapon nem
 *  (kivétel: csakInfoReszek). */
export function infoReszek(parts: Part[] | undefined): Part[] {
  return szures(parts, ["info"]);
}

/** Az "info" tétel(ek), de csak ha az ünneplésnek SEMMI más része nincs
 *  (pl. Nagyszombat: nincs szentmise) - ilyenkor a Mise/Olvasmányok lap is
 *  ezt írja ki a "nincs nálunk" üzenet helyett. Különben üres lista. */
export function csakInfoReszek(parts: Part[] | undefined): Part[] {
  const infok = infoReszek(parts);
  return infok.length === parts?.length ? infok : [];
}

/**
 * Egy hívek könyörgése változat választó-címkéje: a `title`, vagy ha
 * nincs, a `text` első néhány szava (HTML-jelölés nélkül).
 */
export function hivekKonyorgeseCimke(valtozat: PartAdat): string {
  if (valtozat.title) return valtozat.title;
  const nyersSzoveg = valtozat.text ?? valtozat.intro ?? "";
  const tisztaSzoveg = nyersSzoveg.replace(/<[^>]*>/g, " ").trim();
  const szavak = tisztaSzoveg.split(/\s+/).filter(Boolean).slice(0, 6);
  if (szavak.length === 0) return "";
  return szavak.join(" ") + (tisztaSzoveg.split(/\s+/).length > 6 ? "…" : "");
}

/**
 * Az egyetemes könyörgés megjelenítendő mezői: a szerkezetes
 * intro/prayers/outro élvez elsőbbséget, ha megvan (6. fázis - a
 * generátor egyelőre nem adja át, tehát ma mindig a `text`-re esünk
 * vissza).
 */
export function egyetemesKonyorgesTartalma(p: PartAdat): {
  szerkezetes: boolean;
  intro: string | null;
  prayers: string[] | null;
  outro: string | null;
  text: string | null;
} {
  const szerkezetes = Boolean(p.intro || p.prayers?.length || p.outro);
  return {
    szerkezetes,
    intro: p.intro ?? null,
    prayers: p.prayers ?? null,
    outro: p.outro ?? null,
    text: p.text ?? null,
  };
}

/** Az átvett (örökölt) szöveg emberi címkéje, ha van (6. fázis). */
export function propriaCimke(p: PartAdat): string | null {
  return p.propria ?? null;
}

/** A közös-címke, ha van (lásd "Ismert korlát: a közös választása"). */
export function comuniaCimke(p: PartAdat): string | null {
  return p.comunia ?? null;
}

/**
 * Igaz, ha két (azonos nézethez szűrt) rész-lista ténylegesen különbözik.
 *
 * A `parts2cause` szövege nem megbízható típusjelzés (lásd a terv "Még
 * hiányzó / kiszámolandó adat" szakaszát: egy "(Vagy) saját olvasmányok"
 * feliratú `parts2` ténylegesen teljes miseproприumot is hordozhat) - ezért
 * a köznapi/saját váltót nem a cause-szöveg, hanem a tényleges tartalmi
 * eltérés dönti el: ha egy adott nézeten (Mise vagy Olvasmányok) a `parts`
 * és a `parts2` szűrt tartalma megegyezik, nincs értelme váltót mutatni.
 */
export function vanErdemiKulonbseg(aLista: Part[], bLista: Part[]): boolean {
  return JSON.stringify(aLista) !== JSON.stringify(bLista);
}

/**
 * Tömör olvasmányhely-felsorolás (pl. "Iz 40,1-5; 2Pét 3,8-14; Mk 1,1-8") -
 * a direktórium-kártyán és a naptár-táblázatban egyaránt használt forma.
 * Olvasmány/szentlecke/evangélium (+ passió, pl. Nagypéntek) hely - a
 * zsoltár/alleluja kimarad, mert ott nincs önálló "hely" amire itt szükség
 * volna.
 */
export function olvasmanyHelyekTomoren(parts: Part[] | undefined): string {
  return olvasmanyokReszek(parts)
    .filter((p) => {
      const cim = partCime(p);
      return cim !== null && (OLVASMANY_JELLEGU.has(cim) || cim === "passió");
    })
    .map((p) =>
      alternativa(p)
        ? p.map((v) => v.ref).filter(Boolean).join(" v. ")
        : p.ref ?? "",
    )
    .filter(Boolean)
    .join("; ");
}
