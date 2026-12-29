#!/usr/bin/env node
/**
 * lelkipakk-kartyak.mjs - daily 16:9 quote cards for the KAPP "Lelkipakk" tile.
 *
 * Usage: node scripts/lelkipakk-kartyak.mjs [dates or whole years...]
 * Without arguments: the same window as the daily pages (runs in prebuild).
 * Output: public/lelkipakk/YYYY-MM-DD.png
 *
 * The KAPP draws its own badge over the bottom-left corner, so that area
 * (BADGE) never gets any text.
 */

import { mkdirSync, readdirSync, readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import satori from "satori";
import { Resvg } from "@resvg/resvg-js";
import { felirat, kartyaIdezet } from "./idezet.mjs";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..");
const outDir = path.resolve(here, "..", "public", "lelkipakk");

// Design size and exported size (small image for phones)
const W = 1280;
const H = 720;
const OUT_W = 960;
const BADGE = { w: 270, h: 230 };

// Liturgical colorId -> frame (two shades) and reference text color.
// White days get gold, as white would be invisible on the app's white page.
const COLORS = {
  1: ["#b3171d", "#6d0a10", "#9c1218"], // red
  2: ["#dcb84a", "#a57c1b", "#855f0c"], // white -> gold
  3: ["#2f7d3a", "#14471d", "#1d5e28"], // green
  4: ["#73348c", "#3f1452", "#5c2373"], // violet
  5: ["#e58bb4", "#b4527f", "#98355f"], // rose
  6: ["#3a3a3a", "#0d0d0d", "#222222"], // black
};
// Split colors (7, 8, 9) use their first half
const SPLIT = { 7: 4, 8: 4, 9: 5 };

const fontFile = (subset) =>
  readFileSync(path.join(here, "..", "node_modules", "@fontsource", "eb-garamond", "files",
    `eb-garamond-${subset}-600-normal.woff`));
const fonts = [
  { name: "Latin", data: fontFile("latin"), weight: 600, style: "normal" },
  { name: "LatinExt", data: fontFile("latin-ext"), weight: 600, style: "normal" },
];

const kiemelesek = JSON.parse(readFileSync(path.join(repoRoot, "readings", "kiemelesek.json"), "utf-8"));

/** Deterministic pseudo-random numbers, so a date always gives the same frame. */
function randomFrom(seed) {
  let a = [...seed].reduce((h, c) => Math.imul(h ^ c.charCodeAt(0), 16777619), 2166136261);
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

/** Torn-paper outline of the panel. */
function panelPath(rnd, inset, jitter) {
  const l = inset, t = inset, r = W - inset, b = H - inset;
  const corners = [[l, t], [r, t], [r, b], [l, b]];
  const points = [];
  corners.forEach(([x1, y1], i) => {
    const [x2, y2] = corners[(i + 1) % corners.length];
    const length = Math.hypot(x2 - x1, y2 - y1);
    const steps = Math.ceil(length / 16);
    for (let s = 0; s < steps; s++) {
      const d = (rnd() - 0.5) * jitter;
      points.push([
        x1 + ((x2 - x1) * s) / steps - ((y2 - y1) / length) * d,
        y1 + ((y2 - y1) * s) / steps + ((x2 - x1) / length) * d,
      ]);
    }
  });
  return "M" + points.map((p) => p.map((v) => v.toFixed(1)).join(",")).join("L") + "Z";
}

function background(iso, [light, dark]) {
  const rnd = randomFrom(iso);
  // Soft light rays from the upper right corner, visible on the frame
  const rays = Array.from({ length: 14 }, (_, i) => {
    const a = (Math.PI / 2) * (i / 14) + Math.PI / 2;
    const p = (angle) => `${W + Math.cos(angle) * 1700},${Math.sin(angle) * 1700}`;
    return `<path d="M${W},0L${p(a)}L${p(a + 0.045)}Z" fill="#fff" opacity="0.09"/>`;
  }).join("");
  return `<defs><linearGradient id="g" x1="1" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="${light}"/><stop offset="1" stop-color="${dark}"/></linearGradient></defs>
    <rect width="${W}" height="${H}" fill="url(#g)"/>${rays}
    <path d="${panelPath(rnd, 34, 11)}" fill="#fdfaf2"/>
    <path d="${panelPath(rnd, 52, 3)}" fill="none" stroke="${light}" stroke-width="3"/>`;
}

const el = (style, ...children) => ({ type: "div", props: { style: { display: "flex", ...style }, children } });

const root = (child) =>
  el({ width: W, height: H, position: "relative", fontFamily: "Latin, LatinExt", fontWeight: 600 }, child);

const render = (child) => satori(root(child), { width: W, height: H, fonts });

/** The quote, centered above the badge; shrinks until it really stays there. */
async function quoteSvg(text) {
  const bottom = H - BADGE.h;
  for (let size = 112; size >= 32; size -= 4) {
    const svg = await render(el(
      { position: "absolute", left: 90, top: 70, width: 1100, height: bottom - 70,
        alignItems: "center", justifyContent: "center" },
      el(
        { width: 1100, justifyContent: "center", textAlign: "center", fontSize: size, lineHeight: 1.16, color: "#1c1a17" },
        text,
      ),
    ));
    const box = new Resvg(svg).getBBox();
    if (box && box.y >= 56 && box.y + box.height <= bottom) return svg;
  }
  throw new Error(`Quote does not fit: ${text}`);
}

/** The reference, bottom right, starting well to the right of the badge. */
const refSvg = (ref, color) => render(el(
  { position: "absolute", left: BADGE.w + 40, top: 540, width: W - BADGE.w - 130, height: 90,
    alignItems: "center", justifyContent: "flex-end", fontSize: ref.length > 22 ? 50 : 62, color },
  ref,
));

async function card(iso) {
  const day = JSON.parse(readFileSync(path.join(repoRoot, "napi_batyuk", `${iso}.json`), "utf-8"));
  const celebration = day.celebration[0];
  const quote = kartyaIdezet(celebration, kiemelesek);
  if (!quote) {
    console.warn(`${iso}: no quote found, skipped`);
    return;
  }
  const colors = COLORS[SPLIT[celebration.colorId] ?? celebration.colorId] ?? COLORS[2];
  const textSvg = (await quoteSvg(felirat(quote.text, day))) + (await refSvg(quote.ref ?? "", colors[2]));
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">${background(iso, colors)}${textSvg}</svg>`;
  const png = new Resvg(svg, { fitTo: { mode: "width", value: OUT_W } }).render().asPng();
  writeFileSync(path.join(outDir, `${iso}.png`), png);
  console.log(`${iso}: ${colors === COLORS[2] ? "gold" : celebration.colorText}, ${quote.text.length} chars, ${quote.ref}`);
}

const allDays = readdirSync(path.join(repoRoot, "napi_batyuk")).map((f) => f.replace(/\.json$/, "")).sort();
// Same window as src/data/batyu.ts and og-kartyak.mjs: -30 days .. +9 months
function windowDays() {
  const today = process.env.BATYU_MA ? new Date(`${process.env.BATYU_MA}T00:00:00`) : new Date();
  today.setHours(0, 0, 0, 0);
  const from = new Date(today);
  from.setDate(from.getDate() - 30);
  const to = new Date(today);
  to.setMonth(to.getMonth() + 9);
  const [a, b] = [from, to].map((d) => d.toISOString().slice(0, 10));
  return allDays.filter((d) => d >= a && d <= b);
}

// A four digit argument means every day of that year
const args = process.argv.slice(2);
const dates = args.length === 0
  ? windowDays()
  : args.flatMap((a) => (/^\d{4}$/.test(a) ? allDays.filter((d) => d.startsWith(a)) : [a]));
mkdirSync(outDir, { recursive: true });
for (const iso of dates) {
  // One bad day must not stop the build
  await card(iso).catch((err) => console.error(`${iso}: ${err.message}`));
}
