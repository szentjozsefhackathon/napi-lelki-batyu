#!/usr/bin/env node
/**
 * og-kartyak.mjs - napi "igekártya" PNG-k generálása megosztáshoz
 * (Facebook/Messenger/Twitter og:image - lásd a SEO-terv "Napi igekártya"
 * szakaszát).
 *
 * TUDATOSAN NEM hív AI-t és NEM tölt le semmit a hálózatból: a kártya
 * kódból (satori -> SVG -> resvg-js -> PNG) épül, a már committolt
 * napi_batyuk/*.json adatból, determinisztikusan - ugyanarra a napra
 * mindig ugyanaz a kép. A képek a web/public/og/ alá kerülnek, amit az
 * Astro build a dist/ gyökerébe másol (statikus fájlként) - a repóba
 * NEM kerülnek be (lásd .gitignore).
 *
 * Csak a generálási ablakra készül napi kép (kb. 300 nap) - a kiöregedő
 * (archív) lapoknak egy közös, állandó kép jut, hogy a képek száma ne
 * nőjön évente ~365-tel (lásd a terv "Döntések" szakaszát).
 *
 * Ez a script prebuild/predev hookként fut (lásd package.json), mint a
 * copy-data.mjs - minden `npm run dev`/`build` előtt újragenerál.
 */

import { existsSync, readdirSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import satori from "satori";
import { Resvg } from "@resvg/resvg-js";
import { felirat, kiemeles } from "./idezet.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..");
const napiBatyukDir = path.join(repoRoot, "napi_batyuk");
const kiemelesekUtvonal = path.join(repoRoot, "readings", "kiemelesek.json");
const kimenetDir = path.resolve(here, "..", "public", "og");

// Ugyanaz az ablak-szabály, mint a src/data/batyu.ts-ben (ABLAK_MULT_NAP/
// ABLAK_JOVO_HONAP) - szándékosan duplikálva, nem importálva onnan, mert
// ez a script sima Node-ban fut (.mjs), a batyu.ts pedig .ts (Astro/Vite
// transzpilálja) - lásd a projekt "kevesebb függőség" elvét: nem hozunk
// be egy ts-node-szerű futtatót egyetlen import miatt.
const ABLAK_MULT_NAP = 30;
const ABLAK_JOVO_HONAP = 9;

function maBuildkor() {
  const nyers = process.env.BATYU_MA;
  const d = nyers ? new Date(`${nyers}T00:00:00`) : new Date();
  d.setHours(0, 0, 0, 0);
  return d;
}

function datumIso(d) {
  return d.toISOString().slice(0, 10);
}

function addNap(d, n) {
  const uj = new Date(d);
  uj.setDate(uj.getDate() + n);
  return uj;
}

function addHonap(d, n) {
  const uj = new Date(d);
  uj.setMonth(uj.getMonth() + n);
  return uj;
}

const HONAPOK = [
  "január", "február", "március", "április", "május", "június",
  "július", "augusztus", "szeptember", "október", "november", "december",
];

/** Lásd lib/format.ts magyarDatum() - itt duplikálva ugyanazon okból,
 *  mint az ablak-konstansok fent. */
function magyarDatum(iso) {
  const [ev, honap, nap] = iso.split("-").map(Number);
  return `${ev}. ${HONAPOK[honap - 1]} ${nap}.`;
}

/** Lásd lib/parts.ts alternativa()/vezetoValtozat() - ugyanaz a szabály,
 *  itt duplikálva (lásd a fenti megjegyzést). */
function vezetoValtozat(p) {
  return Array.isArray(p) ? p[0] : p;
}

function reszKereses(parts, cim) {
  return (parts ?? []).find((p) => vezetoValtozat(p)?.short_title === cim);
}

/**
 * A kártyára kerülő szöveg egyetlen helye (lásd a SEO-terv döntését:
 * "kartyaSzoveg(nap) függvény... később commentaries.json-ból merít").
 *
 * Elsődleges forrás: readings/kiemelesek.json, az első celebration
 * `readingsId`-je alapján kikeresett bejegyzés "szoveg"/"ref" mezője -
 * ez egy kézzel (a napi-lelki-batyu-kep skill-lel) írt, kiemelésre szánt
 * rövid idézet, nem a nyers teaser. A fájl még nincs minden napra kész
 * (lásd a felhasználó visszajelzését), ezért ha nincs találat, az első
 * celebration evangéliumának teaser-ére esünk vissza - így MINDIG van
 * kártyaszöveg, akkor is, ha a kiemelesek.json még nem fedi azt a napot.
 */
function kartyaSzoveg(nap, kiemelesek) {
  const cel = nap.celebration[0];
  const kiemelt = kiemeles(cel, kiemelesek);
  let teaser = null;
  let ref = null;
  if (kiemelt) {
    teaser = kiemelt.szoveg?.trim() || null;
    ref = kiemelt.ref ?? null;
  } else {
    const evangelium = reszKereses(cel.parts, "evangélium");
    const v = evangelium ? vezetoValtozat(evangelium) : null;
    teaser = v?.teaser?.trim() || null;
    ref = v?.ref ?? null;
  }
  // A dátum után kötőjellel az időszak is (lásd a felhasználó kérését) -
  // csak az időszak neve ("évközi idő", "karácsonyi idő"), hét-szám
  // nélkül: az a cím-sorban úgyis szerepel, itt felesleges lenne.
  // A többi (nem első) celebration neve - lásd a felhasználó kérését:
  // ha egy napnak több ünneplése is van (pl. 2027-01-20: három tetszés
  // szerinti emléknap), ezek a neve (NEM a title, ami a rangot is
  // hozzáfűzné zárójelben - itt a tömör névlista a cél) egymás alatt
  // jelenik meg, idézet nélkül.
  const tovabbiNevek = nap.celebration.slice(1).map((c) => c.name).filter(Boolean);
  return {
    cim: cel.title,
    datum: `${magyarDatum(nap.date.ISO)}, ${nap.date.dayofWeekText} - ${cel.seasonText}`,
    teaser: teaser ? felirat(teaser, nap) : null,
    ref,
    tovabbiNevek,
  };
}

// --- Satori/resvg render ---

const fontData = readFileSync(path.join(here, "fonts", "EBGaramond-Regular.ttf"));

const SZIN = {
  papir: "#fdfcfa",
  papirSotetebb: "#f6f3ec",
  tinta: "#1c1a17",
  tintaHalvany: "#5a564e",
  rubrika: "#a3281e",
  szegely: "#ddd5c0",
};

const el = (type, props, ...children) => ({
  type,
  props: { ...props, children: children.filter((c) => c !== null && c !== undefined) },
});

/**
 * A kártya elrendezése - lásd a SEO-terv "A kártya elrendezése a könyv-
 * tipográfiát kövesse" pontját: piros rubrika a dátumnak/címnek/lábnak,
 * fekete tinta a fő szövegnek (idézetnek), papír háttér, vékony keret.
 */
function kartyaFa({ datum, cim, teaser, ref, tovabbiNevek = [], labSzoveg }) {
  return el(
    "div",
    {
      style: {
        width: "1200px",
        height: "630px",
        display: "flex",
        flexDirection: "column",
        // FONTOS: "center" helyett "flex-start" - mért adat szerint a
        // satori ennyi (változó magasságú) gyermekkel NEM egyenletesen
        // középre igazított (fent 190px, lent 6px szabad hely maradt egy
        // sűrű napon, pedig a tartalom összesen befért volna) - lásd a
        // felhasználó visszajelzését. Felülről rögzített, kiszámítható
        // pozíció helyette: a padding adja a fix felső távolságot, a
        // tartalom lefelé nő, a lenti margó mindig ugyanannyi (a padding),
        // amíg a tartalom a 450px-es (630 - 2*90) belmagasságba fér.
        justifyContent: "flex-start",
        padding: "90px",
        background: SZIN.papir,
        fontFamily: "EB Garamond",
        border: `2px solid ${SZIN.szegely}`,
      },
    },
    el(
      "div",
      {
        style: {
          width: "1020px",
          color: SZIN.rubrika,
          fontSize: 32,
          textTransform: "uppercase",
          letterSpacing: 2,
        },
      },
      datum,
    ),
    el(
      "div",
      {
        style: {
          width: "1020px",
          color: SZIN.rubrika,
          fontSize: 38,
          textTransform: "uppercase",
          letterSpacing: 1,
          marginTop: 16,
        },
      },
      cim,
    ),
    // width:"100%" MINDEN szöveges elemen kötelező - enélkül satori nem
    // mindig ismeri fel a szülő flex-oszlop tényleges, 1020px-es
    // tartalomszélességét (padding levonva a 1200px-ből), és a hosszabb
    // sorokat (pl. a ref jobbra igazításakor, vagy egy adott idézetnél)
    // a keret SZÉLÉN TÚL, levágva rendereli, nem tördeli be - lásd a
    // felhasználó által mutatott hibás 2027-01-20-i kártyát.
    teaser
      ? el(
          "div",
          {
            style: {
              width: "1020px",
              color: SZIN.tinta,
              fontSize: 50,
              lineHeight: 1.3,
              marginTop: 30,
              display: "flex",
            },
          },
          teaser,
        )
      : null,
    // A ref ugyanakkora és dőlés nélküli, mint az idézet, csak piros és
    // jobbra rendezett - lásd a felhasználó kérését ("a ref az legyen a
    // szöveg mérete és jobbra rendezve pirossal de nem kapitális").
    ref
      ? el(
          "div",
          {
            style: {
              width: "1020px",
              color: SZIN.rubrika,
              fontSize: 50,
              marginTop: 14,
              display: "flex",
              justifyContent: "flex-end",
              textAlign: "right",
            },
          },
          ref,
        )
      : null,
    // A további ünneplések neve és a forrásmegjelölés EGYBEN, tördelődő
    // sorban, kis piros ponttal elválasztva - lásd a felhasználó
    // kérését: így sok ünneplésű napon (pl. 2027-01-20, három tetszés
    // szerinti emléknap) is két sorba fér, nem lóg le a kártya aljáról
    // (ahogy egymás alatti, külön soros nevekkel történt).
    el(
      "div",
      {
        style: {
          width: "1020px",
          display: "flex",
          flexWrap: "wrap",
          alignItems: "baseline",
          marginTop: 26,
          fontSize: 28,
        },
      },
      ...[...tovabbiNevek, labSzoveg].flatMap((szoveg, i) => [
        i > 0 ? el("div", { style: { color: SZIN.rubrika, marginRight: 10 } }, "•") : null,
        el("div", { style: { color: SZIN.tintaHalvany, marginRight: 10 } }, szoveg),
      ]),
    ),
  );
}

// --- T-19: állandó, kulcsszavas kártyák (alap = címlap és "Mi ez?", naptár,
// heti nézet) ---

const MARKA = "Napi Lelki Batyu";

// Lásd web/src/lib/liturgikus.ts (EGYSZINU/OSZTOTT_SZIN) - szándékosan
// duplikálva, ugyanazon okból, mint az ablak-konstansok fent.
const EGYSZINU = { 1: "#d80707", 2: "#ffffff", 3: "#186420", 4: "#800080", 5: "#f485ba", 6: "#000000" };
// Osztott színeknél (7, 8, 9) a sávban és a pontban az első fele látszik.
const OSZTOTT_ELSO_FELE = { 7: 4, 8: 4, 9: 5 };

function szinKod(colorId) {
  const id = OSZTOTT_ELSO_FELE[colorId] ?? Number(colorId);
  return EGYSZINU[id] ?? SZIN.szegely;
}

// Lásd web/src/lib/liturgikus.ts rangRovid() - a "tetszés szerinti emléknap"
// kisbetűs "e", a többi nagybetűs.
const RANG_ROVID = { "főünnep": "FÜ", "ünnep": "Ü", "emléknap": "E", "tetszés szerinti emléknap": "e" };

const NAP_ROVID = ["V", "H", "K", "Sze", "Cs", "P", "Szo"];

// A színsáv alatti időszak-feliratok (rövid alak, hogy a keskeny szakaszokra is
// kiférjen); amelyiknek nincs (nagyhét, szent három nap), az címke nélkül marad.
const IDOSZAK_CIMKE = {
  "adventi idő": "advent",
  "karácsonyi idő": "karácsony",
  "karácsony nyolcada": "karácsony",
  "évközi idő": "évközi",
  "nagyböjti idő": "nagyböjt",
  "húsvéti idő": "húsvét",
  "húsvét nyolcada": "húsvét",
};

const napGyorsitotar = new Map();
function napOlvasas(iso) {
  if (!napGyorsitotar.has(iso)) {
    const utvonal = path.join(napiBatyukDir, `${iso}.json`);
    napGyorsitotar.set(iso, existsSync(utvonal) ? JSON.parse(readFileSync(utvonal, "utf-8")) : null);
  }
  return napGyorsitotar.get(iso);
}

function addNapUtc(iso, n) {
  const d = new Date(`${iso}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + n);
  return d.toISOString().slice(0, 10);
}

function hetVasarnapja(iso) {
  return addNapUtc(iso, -new Date(`${iso}T00:00:00Z`).getUTCDay());
}

/** Egymás utáni, azonos kulcsú elemek összevonva: [{ kulcs, nap }]. */
function csoportosit(lista, kulcsFn) {
  const eredmeny = [];
  for (const elem of lista) {
    const kulcs = kulcsFn(elem);
    const utolso = eredmeny[eredmeny.length - 1];
    if (utolso && utolso.kulcs === kulcs) utolso.nap++;
    else eredmeny.push({ kulcs, nap: 1 });
  }
  return eredmeny;
}

function datumTartomany(elsoIso, utolsoIso) {
  const [e1, h1, n1] = elsoIso.split("-").map(Number);
  const [, h2, n2] = utolsoIso.split("-").map(Number);
  return h1 === h2
    ? `${e1}. ${HONAPOK[h1 - 1]} ${n1}–${n2}.`
    : `${e1}. ${HONAPOK[h1 - 1]} ${n1} – ${HONAPOK[h2 - 1]} ${n2}.`;
}

const nagyKezdobetu = (szoveg) => szoveg.charAt(0).toUpperCase() + szoveg.slice(1);

/** Lásd web/src/lib/hetek.ts hetiCimkek(): a hét első napjának időszaka és
 *  hete, majd minden időszakváltás neve. */
function hetiCimke(napok) {
  const cimkek = [];
  let elozo = null;
  napok.forEach((nap, i) => {
    const cel = nap.celebration[0];
    if (cel.seasonText === elozo) return;
    elozo = cel.seasonText;
    cimkek.push(
      i === 0 ? nagyKezdobetu(`${cel.seasonText} ${cel.week ? `${cel.week}. ` : ""}hete`) : nagyKezdobetu(cel.seasonText),
    );
  });
  return cimkek.join(" · ");
}

const szoveg = (tartalom, stilus) =>
  el("div", { style: { display: "flex", width: "1020px", ...stilus } }, tartalom);

/** Az új kártyák közös kerete: ugyanaz a papír és szegély, de kisebb felső-alsó
 *  margó, hogy a több szöveg is elférjen. A kártyák a láblécük (kulcsszavak)
 *  előtt egy `flexGrow: 1` elemet tesznek, ami az aljára tolja. */
function keret(...gyerekek) {
  return el(
    "div",
    {
      style: {
        width: "1200px",
        height: "630px",
        boxSizing: "border-box",
        display: "flex",
        flexDirection: "column",
        justifyContent: "flex-start",
        padding: "64px 90px",
        background: SZIN.papir,
        fontFamily: "EB Garamond",
        border: `2px solid ${SZIN.szegely}`,
      },
    },
    ...gyerekek,
  );
}

/** Kulcsszó-sor: piros pontokkal elválasztva, tördelődik. */
function kulcsszoSor(szavak) {
  return el(
    "div",
    {
      style: { display: "flex", flexWrap: "wrap", alignItems: "baseline", width: "1020px", fontSize: 28, marginTop: 20 },
    },
    ...szavak.flatMap((szo, i) => [
      i > 0 ? el("div", { style: { color: SZIN.rubrika, marginRight: 10 } }, "•") : null,
      el("div", { style: { color: SZIN.tintaHalvany, marginRight: 10 } }, szo),
    ]),
  );
}

const lab = (szavak) => kulcsszoSor([...szavak, MARKA]);

/** Szöveges kártya: a címlap és minden olyan oldal, aminek nincs saját képe. */
function alapKartyaFa() {
  return keret(
    szoveg("Katolikus igenaptár", { color: SZIN.rubrika, fontSize: 32, textTransform: "uppercase", letterSpacing: 2 }),
    szoveg("Napi evangélium és szentmise-olvasmányok", {
      color: SZIN.rubrika,
      fontSize: 52,
      lineHeight: 1.2,
      textTransform: "uppercase",
      letterSpacing: 1,
      marginTop: 18,
    }),
    szoveg(
      "Minden napra az evangélium, a szentírási olvasmányok és a szentmise szövegei egy helyen. Ingyenes, nyílt forráskódú.",
      { color: SZIN.tinta, fontSize: 44, lineHeight: 1.3, marginTop: 34 },
    ),
    el("div", { style: { display: "flex", flexGrow: 1 } }),
    lab(["evangélium", "olvasmányok", "szentmise", "liturgikus színek", "igenaptár"]),
  );
}

/** Naptár-kártya: az év napjai az első ünneplés liturgikus színében, alatta az időszakok. */
function naptarKartyaFa({ ev, napok }) {
  // Az emléknapok piros csíkjai zajossá tennék a sávot: a napot az első nem
  // emléknapi ünneplés színe jelöli (ha nincs ilyen, az első).
  const napSzine = (nap) => {
    const fo = nap.celebration.find((c) => !/emléknap/i.test(c.celebrationType ?? "")) ?? nap.celebration[0];
    return szinKod(fo.colorId);
  };
  const sav = csoportosit(napok, napSzine);
  const cimkek = csoportosit(napok, (nap) => IDOSZAK_CIMKE[nap.celebration[0].seasonText] ?? "");
  const napSzelesseg = 1020 / napok.length;
  return keret(
    szoveg("Liturgikus naptár", { color: SZIN.rubrika, fontSize: 32, textTransform: "uppercase", letterSpacing: 2 }),
    szoveg(`${ev}. évi liturgikus naptár`, { color: SZIN.tinta, fontSize: 56, lineHeight: 1.2, marginTop: 14 }),
    szoveg("Minden nap ünnepe, liturgikus színe és olvasmányhelyei egy helyen.", {
      color: SZIN.tintaHalvany,
      fontSize: 32,
      lineHeight: 1.35,
      marginTop: 16,
    }),
    el(
      "div",
      { style: { display: "flex", width: "1020px", height: "64px", marginTop: 28, border: `1px solid ${SZIN.szegely}` } },
      ...sav.map((szakasz) =>
        el("div", { style: { display: "flex", flexGrow: szakasz.nap, flexBasis: 0, background: szakasz.kulcs } }),
      ),
    ),
    el(
      "div",
      { style: { display: "flex", width: "1020px", marginTop: 8 } },
      ...cimkek.map((szakasz) =>
        el(
          "div",
          {
            style: {
              display: "flex",
              justifyContent: "center",
              flexGrow: szakasz.nap,
              flexBasis: 0,
              overflow: "hidden",
              whiteSpace: "nowrap",
              fontSize: 24,
              color: SZIN.tintaHalvany,
            },
          },
          // Csak akkor írjuk ki, ha a felirat kifér a szakaszba
          szakasz.kulcs && szakasz.nap * napSzelesseg >= szakasz.kulcs.length * 12 + 10 ? szakasz.kulcs : null,
        ),
      ),
    ),
    el("div", { style: { display: "flex", flexGrow: 1 } }),
    lab(["ünnepek", "liturgikus színek", "olvasmányhelyek"]),
  );
}

/** Heti kártya: a hét napjai egy kis direktóriumként (szín-pont, név, rang). */
function hetiKartyaFa({ napok }) {
  const sorok = napok.map((nap) => {
    const cel = nap.celebration[0];
    return {
      nap: NAP_ROVID[Number(nap.date.dayofWeek)],
      szin: szinKod(cel.colorId),
      nev: Number(cel.level) < 7 ? cel.name.toUpperCase() : cel.name,
      rang: RANG_ROVID[cel.celebrationType] ?? "",
    };
  });
  return keret(
    szoveg(datumTartomany(napok[0].date.ISO, napok[napok.length - 1].date.ISO), {
      color: SZIN.rubrika,
      fontSize: 32,
      textTransform: "uppercase",
      letterSpacing: 2,
    }),
    szoveg(hetiCimke(napok), { color: SZIN.rubrika, fontSize: 42, textTransform: "uppercase", letterSpacing: 1, marginTop: 8 }),
    ...sorok.map((sor) =>
      el(
        "div",
        { style: { display: "flex", alignItems: "center", width: "1020px", fontSize: 29, marginTop: 8 } },
        el("div", {
          style: {
            width: "22px",
            height: "22px",
            borderRadius: "11px",
            background: sor.szin,
            border: `1px solid ${SZIN.tintaHalvany}`,
            marginRight: "16px",
          },
        }),
        el("div", { style: { display: "flex", width: "64px", color: SZIN.tintaHalvany } }, sor.nap),
        el(
          "div",
          {
            style: {
              display: "block",
              width: "800px",
              overflow: "hidden",
              whiteSpace: "nowrap",
              textOverflow: "ellipsis",
              color: SZIN.tinta,
            },
          },
          sor.nev,
        ),
        el(
          "div",
          { style: { display: "flex", width: "92px", justifyContent: "flex-end", color: SZIN.rubrika } },
          sor.rang,
        ),
      ),
    ),
    el("div", { style: { display: "flex", flexGrow: 1 } }),
    lab(["direktórium", "olvasmányrend"]),
  );
}

async function pngKeszitese(tree) {
  const svg = await satori(tree, {
    width: 1200,
    height: 630,
    fonts: [{ name: "EB Garamond", data: fontData, weight: 400, style: "normal" }],
  });
  const resvg = new Resvg(svg, { fitTo: { mode: "width", value: 1200 } });
  return resvg.render().asPng();
}

async function main() {
  mkdirSync(kimenetDir, { recursive: true });

  const kiemelesek = JSON.parse(readFileSync(kiemelesekUtvonal, "utf-8"));

  // Opcionális egyetlen-dátum mód (pl. `node scripts/og-kartyak.mjs
  // 2027-01-12`) - gyors kártya-ellenőrzéshez, nem kell végigvárni a
  // teljes ablakot. Csak ezt az egy napot írja ki, az alap/archív
  // kártyát nem érinti.
  const csakEzAzIso = process.argv[2];
  // Gyors ellenőrzés az új kártyákra: `alap`, `naptar-2027`, `het-2026-12-13`
  if (csakEzAzIso === "alap") {
    await alapKiirasa();
    console.log("Kész: alap.png");
    return;
  }
  if (/^naptar-\d{4}$/.test(csakEzAzIso ?? "")) {
    await naptarKiirasa(csakEzAzIso.slice(7));
    console.log(`Kész: ${csakEzAzIso}.png`);
    return;
  }
  if (/^het-\d{4}-\d{2}-\d{2}$/.test(csakEzAzIso ?? "")) {
    await hetiKiirasa(csakEzAzIso.slice(4));
    console.log(`Kész: ${csakEzAzIso}.png`);
    return;
  }
  if (csakEzAzIso) {
    const nap = JSON.parse(readFileSync(path.join(napiBatyukDir, `${csakEzAzIso}.json`), "utf-8"));
    const { datum, cim, teaser, ref, tovabbiNevek } = kartyaSzoveg(nap, kiemelesek);
    const png = await pngKeszitese(kartyaFa({ datum, cim, teaser, ref, tovabbiNevek, labSzoveg: "Napi Lelki Batyu" }));
    writeFileSync(path.join(kimenetDir, `${csakEzAzIso}.png`), png);
    console.log(`Kész: ${csakEzAzIso}.png`);
    return;
  }

  const ma = maBuildkor();
  const ablakEleje = datumIso(addNap(ma, -ABLAK_MULT_NAP));
  const ablakVege = datumIso(addHonap(ma, ABLAK_JOVO_HONAP));

  const fajlok = readdirSync(napiBatyukDir).filter((f) => f.endsWith(".json"));
  let szamlalo = 0;

  for (const fajlnev of fajlok) {
    const iso = fajlnev.replace(/\.json$/, "");
    if (iso < ablakEleje || iso > ablakVege) continue;

    const nap = JSON.parse(readFileSync(path.join(napiBatyukDir, fajlnev), "utf-8"));
    if (!nap?.date?.ISO) continue;

    const { datum, cim, teaser, ref, tovabbiNevek } = kartyaSzoveg(nap, kiemelesek);
    const png = await pngKeszitese(kartyaFa({ datum, cim, teaser, ref, tovabbiNevek, labSzoveg: "Napi Lelki Batyu" }));
    writeFileSync(path.join(kimenetDir, `${iso}.png`), png);
    szamlalo++;
  }

  // Alap kártya (T-19): a címlap és minden lapspecifikus kép nélküli oldal
  // ("Mi ez?" stb.) - szöveges, kulcsszavas.
  await alapKiirasa();

  // Naptár-kártya évenként, heti kártya hetenként (T-19)
  const evek = [...new Set(fajlok.map((f) => f.slice(0, 4)))].filter((e) => /^\d{4}$/.test(e));
  for (const ev of evek) await naptarKiirasa(ev);

  const hetek = new Set();
  // Minden héthez, aminek van oldala (nem csak az ablakhoz): a képek kicsik
  // és gyorsan készülnek, a hiányzó kép viszont 404-es og:image lenne.
  for (const fajlnev of fajlok) {
    const iso = fajlnev.replace(/\.json$/, "");
    if (/^\d{4}-\d{2}-\d{2}$/.test(iso)) hetek.add(hetVasarnapja(iso));
  }
  for (const vasarnap of hetek) await hetiKiirasa(vasarnap);

  // Archív-kártya (a gördülő ablakból kiöregedett napi lapokhoz - lásd a
  // SEO-terv 6. szakaszát): egyetlen közös, támogató hangvételű kép.
  const archivPng = await pngKeszitese(
    kartyaFa({
      datum: "Ez a nap már elmúlt",
      cim: "De a mai napnak is megvan a maga igéje",
      teaser: "Táplálkozz a mai nap igéjével.",
      ref: null,
      labSzoveg: "Napi Lelki Batyu",
    }),
  );
  writeFileSync(path.join(kimenetDir, "archiv.png"), archivPng);

  console.log(
    `Igekártyák kész: ${szamlalo} napi kép (${ablakEleje}..${ablakVege}) + alap + archív + ` +
      `${evek.length} naptár + ${hetek.size} heti kép.`,
  );
}

async function alapKiirasa() {
  writeFileSync(path.join(kimenetDir, "alap.png"), await pngKeszitese(alapKartyaFa()));
}

async function naptarKiirasa(ev) {
  const napok = [];
  for (let iso = `${ev}-01-01`; iso.startsWith(`${ev}-`); iso = addNapUtc(iso, 1)) {
    const nap = napOlvasas(iso);
    if (nap) napok.push(nap);
  }
  if (napok.length === 0) return;
  writeFileSync(path.join(kimenetDir, `naptar-${ev}.png`), await pngKeszitese(naptarKartyaFa({ ev, napok })));
}

async function hetiKiirasa(vasarnap) {
  const napok = [0, 1, 2, 3, 4, 5, 6].map((n) => napOlvasas(addNapUtc(vasarnap, n))).filter(Boolean);
  if (napok.length === 0) return;
  writeFileSync(path.join(kimenetDir, `het-${vasarnap}.png`), await pngKeszitese(hetiKartyaFa({ napok })));
}

main().catch((err) => {
  console.error("Hiba az igekártyák generálása közben:", err);
  process.exit(1);
});
