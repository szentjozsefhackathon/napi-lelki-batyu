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

import { readdirSync, readFileSync, writeFileSync, mkdirSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import satori from "satori";
import { Resvg } from "@resvg/resvg-js";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..");
const napiBatyukDir = path.join(repoRoot, "napi_batyuk");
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
 * Ma: az első celebration evangéliumának teaser-e, az evangélium
 * igehelyével. Ha egy napnak nincs evangéliuma (nem fordul elő a valódi
 * adatban, de védekezünk), null-t ad vissza, és a kártya a teaser-sor
 * nélkül készül.
 */
function kartyaSzoveg(nap) {
  const cel = nap.celebration[0];
  const evangelium = reszKereses(cel.parts, "evangélium");
  const v = evangelium ? vezetoValtozat(evangelium) : null;
  return {
    cim: cel.title,
    datum: `${magyarDatum(nap.date.ISO)}, ${nap.date.dayofWeekText}`,
    teaser: v?.teaser?.trim() || null,
    ref: v?.ref ?? null,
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
function kartyaFa({ datum, cim, teaser, ref, labSzoveg }) {
  return el(
    "div",
    {
      style: {
        width: "1200px",
        height: "630px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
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
          color: SZIN.rubrika,
          fontSize: 28,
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
          color: SZIN.rubrika,
          fontSize: 34,
          textTransform: "uppercase",
          letterSpacing: 1,
          marginTop: 14,
        },
      },
      cim,
    ),
    teaser
      ? el(
          "div",
          {
            style: {
              color: SZIN.tinta,
              fontSize: 46,
              lineHeight: 1.35,
              marginTop: 46,
              display: "flex",
            },
          },
          `„${teaser}”`,
        )
      : null,
    el(
      "div",
      {
        style: {
          color: SZIN.tintaHalvany,
          fontSize: 26,
          marginTop: 46,
          display: "flex",
        },
      },
      [ref, labSzoveg].filter(Boolean).join(" · "),
    ),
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

    const { datum, cim, teaser, ref } = kartyaSzoveg(nap);
    const png = await pngKeszitese(kartyaFa({ datum, cim, teaser, ref, labSzoveg: "Napi Lelki Batyú" }));
    writeFileSync(path.join(kimenetDir, `${iso}.png`), png);
    szamlalo++;
  }

  // Alap kártya (lapspecifikus kép nélküli oldalakhoz, pl. naptár, heti
  // nézet, "Mi ez?" lap).
  const alapPng = await pngKeszitese(
    kartyaFa({
      datum: "Minden napra",
      cim: "Napi evangélium és szentmise-olvasmányok",
      teaser: "Add nekem, Uram, a te igédet mindennapi kenyérül.",
      ref: null,
      labSzoveg: "Napi Lelki Batyú",
    }),
  );
  writeFileSync(path.join(kimenetDir, "alap.png"), alapPng);

  // Archív-kártya (a gördülő ablakból kiöregedett napi lapokhoz - lásd a
  // SEO-terv 6. szakaszát): egyetlen közös, támogató hangvételű kép.
  const archivPng = await pngKeszitese(
    kartyaFa({
      datum: "Ez a nap már elmúlt",
      cim: "De a mai napnak is megvan a maga igéje",
      teaser: "Táplálkozz a mai nap igéjével.",
      ref: null,
      labSzoveg: "Napi Lelki Batyú",
    }),
  );
  writeFileSync(path.join(kimenetDir, "archiv.png"), archivPng);

  console.log(`Igekártyák kész: ${szamlalo} napi kép (${ablakEleje}..${ablakVege}) + alap + archív.`);
}

main().catch((err) => {
  console.error("Hiba az igekártyák generálása közben:", err);
  process.exit(1);
});
