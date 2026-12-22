# A címlap „mai” blokkja a böngésző napja szerint

> Állapot: folyamatban (build-szinten kész, böngésző-teszt hátravan) · 2026-12-22

## Cél
A címlap (`/`) a **látogató böngészőjének helyi napját** mutatja „ma”-ként (cím,
menü, direktórium-kártya, olvasmány-előnézetek, Holnap-kártya), tartalék nélkül:
mindig betölti a napi darabot. A build napja nem számít a címlapnak; a heti build
bőven elég, mert a darabok 9 hónapra előre készülnek.

## Háttér (mért tények)
- Utolsó telepítés: 2026-12-21 10:39 UTC, ütemezett. A cron 03:17 UTC-re van
  beállítva, a GitHub **7 órát késett**. Az éjféli cron sem megbízható.
- A címlap `<head>`-je (title, description, OG-kép, JSON-LD) nem függ a dátumtól.
- A `?date=ma` belépő ([nap.astro](../web/src/pages/nap.astro),
  [datumParam.ts](../web/src/lib-client/datumParam.ts)) már a böngésző napját használja.

## Döntések
- **Előre legyártott napi darabok + kliensoldali betöltés.** Nem JS-ben újrarenderelt
  kártya (kétszer karbantartott sablon), nem átirányítás (a Google soft redirectként
  kezelné a mindig máshová mutató címlapot).
- **Nincs tartalék tartalom** (felhasználói döntés): a címlap HTML-je csak az állandó
  részt tartalmazza, a mai felületet a script tölti be. Nincs villanás, mert nincs
  alapértelmezett tartalom; a betöltés alatt fix magasságú helykitöltő áll.
  Ára: JS nélkül a mai blokk nem látszik (`<noscript>` link a naptárra).
- **Hiba esetén** (nincs darab, nincs hálózat, ablakon kívüli nap): hibaüzenet és link a
  `/naptar/` oldalra.
- **A darab `.json` fájl** (`{ "html": "…" }`), nem HTML: a Google nem indexeli JSON-t
  oldalként, ezért nincs `robots.txt` tiltás és nincs `noindex` rájuk.
- **Egy darab = az egész „mai” felület**: cím, menüsor, mai kártya olvasmányokkal,
  Holnap-kártya. Ugyanazt a `CimlapMa` komponenst rendereli a build, mint amit a
  címlap korábban használt.
- **Időzóna: a böngésző helyi napja** (mint a `?date=ma`).
- **A darabok halmaza = a napi lapok ablaka** (−30 nap … +9 hónap, 305 fájl), hogy a
  linkek ne mutassanak ablakon kívüli napra.
- **Heti cron marad**, `TZ` nem kell. **Éjfélen nyitva hagyott lap marad, ahogy van.**
- **Lábléc és `/naptar/`**: a lábléc `naptar/`-ra mutat (build-év nélkül), az átirányító
  lap a böngésző évére ugrik. Nojs esetén három évre mutató link.
- **Stílusok globálisan** ([kartya-blokk.css](../web/src/styles/kartya-blokk.css)): a
  direktórium-kártya, a megjegyzés és az info-rész scoped stílusát egy közös fájlba
  emeltük, mert a darab HTML-je nem hozza magával a CSS-t, és a címlap CSS-ének
  nem szabad a komponens kirenderelésétől függnie. A három komponensből a
  scoped blokk törölve.
- **Belső „mai” linkek** (`data-ma-utvonal`, `data-ma-horgony`): a [Konyv.astro](../web/src/layouts/Konyv.astro)
  szkriptje a böngésző napjára állítja őket. Érintett: „Mai olvasmányok” (kártyák),
  „Mai nap igéje” (archív lap), „Ugrás a mai naphoz” (naptár, alapból rejtett).
- **Belépő- és átirányító lapok `noindex`-ek** (`nap`, `mise`, `olvasmanyok`,
  `naptar/`), és a sitemapből kimaradnak ([astro.config.mjs](../web/astro.config.mjs)).

## Checklist
- [x] A címlap „mai” felülete külön komponensbe ([CimlapMa.astro](../web/src/components/CimlapMa.astro),
      paraméter: `iso`) → kész, ellenőrizve: `BATYU_MA=2026-12-22` build előtte/utána,
      a `diff` csak a scoped CSS sorrendjét mutatta, a `<body>` azonos.
- [x] Darab-végpont ([cimlap-darabok/[datum].json.ts](../web/src/pages/cimlap-darabok/[datum].json.ts))
      → kész, ellenőrizve: 305 fájl (2026-11-22 … 2027-09-22), a 2026-12-22 darab tartalmazza
      a „Ma, december 22.” címet.
- [x] `index.astro`: helykitöltő, `<noscript>`, betöltő szkript → kész, ellenőrizve
      build-szinten: a `dist/index.html`-ben nincs napi tartalom, a szkript a JS-bundle-ben
      van, a `cimlap-darabok` URL-t hívja. **Böngészőben még nincs kipróbálva.**
- [x] Hibaág (404 / hálózat / ablakon kívüli nap) → kész, ellenőrizve kódban (`catch`
      ág, `/naptar/` link). **Böngészőben nincs kipróbálva.**
- [x] `<noscript>` üzenet → kész, ellenőrizve: a `dist/index.html`-ben van.
- [x] `/naptar/` átirányító lap ([naptar/index.astro](../web/src/pages/naptar/index.astro)),
      lábléc (`Konyv.astro`) ide mutat → kész, ellenőrizve: a `dist/index.html`
      lábléc-linkje `naptar/`, év nélkül. A böngészős átirányítás nincs kipróbálva.
- [x] Átirányító lapok `noindex` (`Konyv` `noindex` prop: `naptar/`, `nap/`, `mise/`,
      `olvasmanyok/`) és sitemap-szűrés → kész, ellenőrizve: `robots` meta a `dist`-ben,
      a sitemapben 0 találat.
- [ ] SEO-ellenőrzés a telepítés után (Search Console „lefedettség” és a darab nem
      indexelődik) → nem ellenőrizhető helyben; lásd Teendők.
- [ ] Időzónás böngésző-teszt (DevTools időzóna-felülírás, pl. Pacific/Auckland) → nincs
      helyben kipróbálva: nincs böngésző-futtatás ebben a munkamenetben.
- [x] Apróságok ugyanazzal a mechanizmussal: „Mai olvasmányok” (kártya), „Mai nap igéje”
      (archív lap), „Ugrás a mai naphoz” (naptár) → kész, ellenőrizve build-szinten:
      `data-ma-*` attribútumok a `dist`-ben. A böngészős futás nincs kipróbálva.
- [~] Dokumentáció: a `static.yml` cron-megjegyzése (heti marad, a GitHub-késés
      magyarázatával) és a [2026-12-05 terv](2026-12-05-statikus-oldalak-ujratervezese.md)
      átnézése → nincs módosítva. A `static.yml` megjegyzése a heti cronról már
      pontos; a 2026-12-05 tervben a „ma” build-napi szerepe a címlapra már nem áll,
      frissítendő.
- [x] `npm run build` hibátlanul lefut (többször, `BATYU_MA=2026-12-22`).
- [x] `npm run check` → kész, ellenőrizve: 0 hiba, 0 figyelmeztetés (egy megmaradt,
      már nem használt `datumIso` import került ki a naptár oldalról).
- [x] Build-napi függések megszüntetése: 404 (`/naptar/` link, év nélkül), mi-ez
      példa-linkjei (`data-ma-utvonal`, `data-ma-ev`), direktórium évkijelzése
      (mindkét változat a HTML-ben, [evKulon.ts](../web/src/lib-client/evKulon.ts) dönt) →
      kész, ellenőrizve: `dist`-ben nincs build-év a 404-en és a mi-ez oldalon; a
      2027-es darab tartalmazza a `data-ev-kulon` jelölőt; `npm run check` 0 hiba.
      Böngészőben nincs kipróbálva.
- [x] RSS megszüntetése (a feed a build napjától függ, a heti cron nem elég a
      friss tartáshoz): törölve a `rss.xml.ts`, az `@astrojs/rss` függőség
      (`npm uninstall`), a `Konyv.astro` `alternate` linkje, a címlap „Kövesd RSS-en”
      kártyája és a mi-ez szakasz → kész, ellenőrizve: `npm run check` 0 hiba, a
      `dist/rss.xml` nincs, és a `dist/index.html`, `dist/mi-ez/index.html` nem
      hivatkozik rá.

## Nyitott kérdések
- Nincs döntésre váró kérdés. A böngésző-teszt és a Search Console-ellenőrzés a
  telepítés után következik.

## Teendők a felhasználónál
- A kész változat pusholásának jóváhagyása (nem pusholok magamtól).
- Telepítés után böngészős próba: a címlap mai napot mutat, időzóna-váltással is,
  a `/naptar/` a böngésző évére ugrik, és a hibaág működik (pl. egy ablakon kívüli napra
  a `cimlap-darabok` hívás 404-et ad).
- Telepítés után a Search Console-ban a lefedettség-jelentés (a `noindex` lapok és a
  darabok ne jelenjenek meg indexelt oldalként).
