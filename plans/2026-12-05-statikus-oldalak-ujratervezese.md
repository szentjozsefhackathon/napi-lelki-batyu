# A statikus oldalak újratervezése

> Állapot: folyamatban · 2026-12-05

## Cél

A `static/` alatti öt kézzel írt, jQuery+Bootstrap-alapú HTML helyett egy
egységes, könyv-tipográfiájú, nyomtatható statikus oldal, amit az Astro épít a
CI-ban a már commitolt JSON-okból. A végén igaz lesz:

- Hat nézet él: **címlap**, **naptár**, **heti direktórium**, **napi címlap**,
  **Mise**, **Olvasmányok**.
- A generált ablak (−30 nap … +9 hónap) minden napjának minden nézete előre
  generált HTML, saját, könyvjelzőzhető címen — és **az ablakon kívülre soha nem
  mutat link**.
- A Mise és az Olvasmányok lap A4-re nyomtatva használható papírként.
- A `*.json` API-címek (`2026.json`, `2026-12-06.json`, `igenaptar.json`)
  változatlanul működnek — a KAPP nem törik el.
- A generált HTML **nem kerül a repóba**, csak a forrás.
- **Hamis adatot nem írunk ki**: amink nincs, arról azt írjuk, hogy nincs meg.

## Döntések

- **Astro SSG, a build a CI-ban fut** — nem Eleventy (komponens-szintű CSS és
  `getStaticPaths` kell), és nem kliensoldali renderelés. Mivel a build csak a
  már commitolt JSON-okat olvassa (a `breviar.sk`-t nem), futhat GitHub
  Actionsben — így az előre generált lapok sehol nem hízlalják a repót.
- **A munka külön ágon indul**, és csak néhány iteráció után kerül a `main`-be.
- **Generálási ablak: −30 nap … +9 hónap** (kb. 300 nap, ~2200 lap). A JSON
  API-ban továbbra is a teljes évek vannak — az ablak csak a HTML-lapokra
  vonatkozik. Ebből következik az ütemezett újraépítés és az ablakszél-szabály
  (lásd lent). Visszafelé a heti direktóriumban négy lapozás után elérjük az
  ablak szélét — ez tudatosan vállalt, a múlt nem a fő használati eset. Egyetlen
  konstans a `src/data/batyu.ts`-ben, ha mégis tágítani kell rajta.
- **Előre generált lapok + `?date=` átirányítók** — a tartalom szerveroldalon
  rendelődik (JS nélkül is olvasható, azonnal fest, keresőbe kerül), de a
  könyvjelzős `?date=ma` alakú címek is élnek, vékony átirányító lapokkal.
- **Saját CSS, nincs framework** — a Bootstrap nem ad misekönyv-tipográfiát, a
  nyomtatási stílusait pedig felül kellene írni. A jQuery és a Bootstrap kikerül.
- **Egységes könyv-tipográfia minden nézeten**, csak világos témában. A
  direktórium-nézetünk emiatt látványosan más lesz, mint a nyomtatott
  direktórium (`direktorium.jpg`) — ez tudatos: kevesebb adatunk van, és a
  nyomtatott lap túlzsúfolt.
- **Ünneplés az URL-ben névből képzett sluggal, egynél elhagyva.**
  Sorszámos tartalék cím nem kell: a linkek pár év alatt úgyis elavulnak.
- **Köznapi az alapértelmezés**, a saját változat külön címen. **Menet közben
  kiderült**, hogy a `parts2` nemcsak olvasmány-alternatívát hordozhat, hanem
  teljes miseproprium-alternatívát is (lásd fent a `parts2cause` megbízhatatlan
  szövegéről szóló pontot) - a köznapi/saját váltó ezért **mindkét** nézeten
  (Mise és Olvasmányok) megjelenik, ha az adott nézet tartalma ténylegesen
  különbözik a kettő között, nem csak az Olvasmányokon.
- **A nyomtatás azt viszi papírra, ami a képernyőn nyitva van** — nincs külön
  nyomtatási kapcsoló.
- **Miseproprium öröklése csak az évközi idő köznapjain** (`season: 5`), mert a
  misekönyv szerint ott „szabadon választható" a mise, tipikusan az előző
  vasárnapról. Advent, karácsonyi idő, nagyböjt és húsvéti idő köznapjainak
  **saját könyörgése van, ami nekünk nincs meg** — ott nem örökölünk, hanem
  kiírjuk, hogy saját szöveg jár, és hiányzik.
- **Az átvett szöveget `propria` mező jelöli** (nem `inheritedFrom`), emberi
  szöveggel: „évközi 3. vasárnap", „szentek könyörgéseiből". A forrásadatban
  csak hivatkozás áll, a generátor oldja fel és másolja be.
- **Nem új mező és nem új fájl: a forrás eredeti mezőit adjuk tovább.** A `text`
  HTML-tartalma teszi a frontendet HTML-foltozóvá — de a szerkezet a
  `readings/*.json`-ban **már megvan**, csak a `part_processor` lapítja össze és
  dobja el. Az egyetemes könyörgésnek a forrásban `intro`, `prayers[]`, `outro`
  mezője van; a zsoltárnál a `response`, `verses`, `tone` már most átmegy a
  kimenetbe. A teendő tehát: a lapos `text` mellett **minden part adja tovább
  azt, amiből készült**. A frontend ezeket használja, és csak ha nincsenek,
  esik vissza a `text`-re. Új `YYYY_full.json` nem készül: már most öt alakja
  van ugyanannak az adatnak. Méretkapu sem kell — az `intro`+`prayers`+`outro`
  a teljes forráskészletben 299 KB, a `2026.json` pedig 5,92 MB.
- **A nézetek neve „Mise" és „Olvasmányok"** — az „Oltárnál / Ambónál" pontosabb
  volna, de azt félre lehet érteni úgy, mintha innen akarnánk felolvastatni.
- **A heti direktórium URL-je a hét vasárnapjának ISO-dátuma** (`/het/2026-12-06/`),
  nem a szezon nevéből képzett szöveg (`2026-advent-2`). Ugyanazt a célt
  szolgálja, de nem igényel átírási/transzliterációs logikát, és nem kell
  kitalálni, hogyan rövidüljön „adventi idő" → „advent". A human-readable
  címke („adventi idő 2. hete", a `seasonText` + `week` mezőből) a lap
  fejlécén jelenik meg, nem az URL-ben.
- **A `dev_server.py` megszűnik** — az Astro dev-szervere a `public/`-ból a
  JSON-okat is kiszolgálja, tehát egy `npm run dev` mindent mutat.

## A tipográfia forrása

A `misekonyv.jpg` és `misekonyv_2.jpg` a mérvadó; az `olvasmanyok_ff.jpg`,
`olvasmanyok_feketefeher.jpg` és `hivek_konyorgese.jpg` a tartalmi tagolásra ad
mintát; a `direktorium.jpg` / `direktorium2.jpg` csak impulzus.

| Elem | A könyvben | Nálunk |
|---|---|---|
| élőfej | piros kiskapitális + oldalszám | időszak + hónap, illetve az ünnep neve |
| nap címe | középre, fekete félkövér antikva | `title` |
| alcím | piros, középre („Reggeli misén") | `propria` címke, ha van |
| tételcím | **PIROS KAPITÁLIS**, a törzzsel azonos fokozatban | `short_title` |
| szentírási hely | piros, jobbra zárva, a címmel egy sorban | `ref` |
| Dicsőség / Hitvallás | **FEKETE** kapitális, önálló sor | `gloria` / `credo` |
| prefáció | egy piros sor + oldalszám | cím + kinyitható szöveg |
| törzsszöveg | fekete antikva, értelmi sorokra tördelve, nem sorkizárt | `text`, a sortörések mentén |
| olvasmányválasztó | *„Köznapi olv.:" / „Saját olv.:"* piros dőlt | ugyanígy, az el nem fogadott áthúzva |
| „vagy" | piros `v.` | ugyanígy |

Betű: **EB Garamond** (OFL, a képen látható régi stílusú számjegyekkel),
`@fontsource` npm-csomagból, önállóan kiszolgálva — nincs külső CDN-hívás.

## URL-séma

```
/                                    címlap (mai kártya)
/naptar/2026/                        a mostani tömör táblázat
/het/2026-12-06/                     heti direktórium (vasárnap–szombat, a vasárnap ISO-dátuma)
/2026-12-06/                         napi címlap
/2026-12-06/mise/                    Mise  (egy ünneplés: maga a lap), köznapi
/2026-12-29/mise/sajat/              Mise, saját (ha van érdemi különbség)
/2026-01-03/mise/                    Mise  (több ünneplés: választó)
/2026-01-03/mise/jezus-szent-neve/
/2026-12-06/olvasmanyok/             Olvasmányok, köznapi
/2026-01-03/olvasmanyok/jezus-szent-neve/
/2026-01-03/olvasmanyok/jezus-szent-neve/sajat/

könyvjelzős belépők (átirányítanak):
/nap?date=ma          /mise?date=2026-12-06      /olvasmanyok?date=holnap
megőrzött régi címek:
/nap.html?date=…      /naptar.html   /ma.html   /holnap.html
```

A GitHub Pages aldomain alatt szolgál ki (`/napi-lelki-batyu/`), ezért az Astro
`base` beállítása kötelező, és minden belső hivatkozásnak ezt kell használnia.

## A hét meghatározása

A heti nézet **vasárnaptól szombatig** tart, és a nevét a vasárnap
celebrationjéből kapja (`seasonText` + `week`). Nem `(season, week)` páronként
csoportosítunk, mert a szezonazonosító hét közben is változhat (pl. advent I →
advent II december 17-én), és az kettévágna egy hetet.

## A generálási ablak következményei

1. **Ütemezett újraépítés kell.** Az ablak a build napjához képest csúszik, tehát
   ha hónapokig nincs push, elfogynak a jövőbeli lapok. Heti `schedule` a
   workflowba bőven elég (az ablak 9 hónap). Vigyázni kell rá, hogy a GitHub 60
   nap inaktivitás után felfüggeszti az ütemezett workflow-kat.
2. **Ablakszél-szabály: ablakon kívüli napra soha nem mutat link.** Ez nem egy
   nézet szabálya, hanem az egész oldalé, mert napra négy helyen hivatkozunk:

   | Hol | Mi történik az ablak szélén |
   |---|---|
   | naptár | a sor megmarad a direktórium-információval, de nem kattintható |
   | heti direktórium | a kilógó napok kártyája megjelenik, nézet-gombok nélkül |
   | heti lapozó | ha a szomszéd héten egy nap sincs az ablakban, a gomb eltűnik |
   | napi lap navigációja | az előző/következő nap és vasárnap gombja eltűnik, ha kifutna |

   Egyetlen közös segédfüggvény dönt (`ablakban(datum)`), és minden
   nap-hivatkozás rajta megy keresztül — így nem fordulhat elő, hogy egy új
   nézetben megint kicsúszik egy link.

   Heti lap akkor készül, ha a hétnek **legalább egy** napja az ablakban van;
   a részben kilógó határhét tehát létezik, csak a kilógó napjai nem
   kattinthatók.
3. **404-es lap.** Ablakon kívüli napra kézzel beírt cím esetén a 404 elmagyarázza
   a helyzetet, és felkínálja a naptárat meg a nap nyers JSON-ját. Kliensoldali
   pótrenderelés nem lesz — az megduplázná a renderelő logikát.

## Checklist

### 1. fázis — váz és futószalag

- [x] Új ág létrehozása a munkának (`statikus-oldalak-ujratervezese`)
      → kész, ellenőrizve: `git branch --show-current` nem `main`-t ad
- [x] `web/` Astro-projekt felállítása (`npm create astro`), `astro.config.mjs`
      `site` + `base: '/napi-lelki-batyu'` beállítással
      → kész, ellenőrizve: `npm run build` hibátlanul lefut, `dist/index.html`
      létrejön
- [x] Prebuild lépés (`web/scripts/copy-data.mjs`, `predev`/`prebuild` npm-hook),
      ami a `static/*.json`-t és a `napi_batyuk/*.json`-t a `web/public/` alá
      másolja; a másolt JSON-ok gitignore-olva (`web/.gitignore`: `public/*.json`),
      a template által adott `favicon.*` viszont marad commitolva
      → kész, ellenőrizve: build után `dist/2026.json`, `dist/2026-12-06.json`
      és `dist/igenaptar.json` mind léteznek (1105 JSON-fájl összesen)
- [~] `static.yml` átírása: Python-validálás marad, utána Node-build
      (`npm ci` + `npm run build` a `web/`-ben), a feltöltött könyvtár
      `web/dist/`, és heti `schedule` (hétfő 03:17 UTC) a csúszó ablak miatt
      → a YAML szintaxisa ellenőrizve (`js-yaml` paraszolássál OK), de a
      **tényleges GitHub Actions-futás nincs ellenőrizve** - ehhez push kell,
      amit egyelőre nem kaptam jóváhagyásra. Ellenőrizendő a `main`-be
      olvasztás előtt (7. fázis), vagy ha korábban push-engedélyt kapok.
- [x] A `dev_server.py` törlése, miután az `npm run dev` kiváltotta
      → kész, ellenőrizve: `npm run dev` (háttérben) alatt a `/napi-lelki-batyu/`
      és a `/napi-lelki-batyu/2026-12-06.json` is 200-at ad

### 2. fázis — könyv-tipográfia alapréteg

- [x] `src/styles/konyv.css`: színtokenek (`--tinta`, `--rubrika`, papír),
      EB Garamond beállítása `@fontsource`-ból, alap sortáv és mértékvonal
      → kész, ellenőrizve: build után a `_astro/*.css`-ben a betűtípus és a
      színtokenek benne vannak; a **pixelpontos összevetés a
      `misekonyv.jpg`-vel a 4. fázisban**, a valódi Mise-lapon történik, ahol
      már van mit összehasonlítani
- [x] `src/styles/print.css`: A4 álló, egy hasáb, bő margó, navigáció elrejtve,
      élőfej/élőláb a nyomtatott lapon
      → az `@page`/`@media print` szabályok megírva; **a böngészős nyomtatási
      előnézet ellenőrzése a 4. fázisban**, konkrét Mise/Olvasmányok lapon
- [x] `src/layouts/Konyv.astro`: közös váz (fejléc, élőfej, lábléc, navigáció)
      → kész, ellenőrizve: `npm run build` a layoutot használó próba-oldallal
      hibátlanul lefut, a `base` prefix minden hivatkozáson (favicon, CSS)
      helyesen szerepel a kimenetben

### 3. fázis — adatréteg az Astro oldalán

- [x] `src/data/batyu.ts`: a napi JSON-ok beolvasása build-időben, és az ablak
      (−30 nap … +9 hónap) kiszámítása egyetlen hangolható konstansból
      → kész, ellenőrizve (ideiglenes próba-oldallal, build logba írva, majd
      törölve): ablak 2026-11-05 … 2027-09-05, 305 nap; `ablakban()` mindkét
      szélen helyesen dönt. **Közben talált és javított hiba**: az
      `import.meta.url`-ből számolt relatív út a Vite-bundling miatt build
      közben hibás könyvtárra mutatott (a modul a `dist/.prerender/chunks/`
      alá kerül) - áttértünk `process.cwd()`-re, ami mindenhol (dev, build,
      CI) a `web/`-ből indul. **Másik talált hiba**: a napi fájl NEM
      ISO-kulccsal becsomagolt (`{date, celebration}` közvetlenül a
      gyökéren) - az `API.md` egy mondata ezt tévesen állította, javítva.
- [x] `ablakban(datum)` segédfüggvény, és egy `NapLink.astro` komponens, ami
      ezen keresztül dönti el, hogy hivatkozást vagy sima szöveget ad
      → `src/components/NapLink.astro` elkészült; a tényleges "egyetlen
      helyen sem kerülve meg" ellenőrzés a 4. fázisban történik, amikor a
      nézetek ténylegesen hivatkoznak napokra
- [x] `src/lib/slug.ts`: magyar ékezetek kezelése, ütközésfeloldás
      → kész, ellenőrizve: „Jézus Szent Neve" → `jezus-szent-neve`,
      ütközésfeloldás `["szent-x","szent-x","szent-y"]` →
      `["szent-x","szent-x-2","szent-y"]`
- [x] `src/lib/hetek.ts`: vasárnap–szombat hetek és a heti címke képzése
      → kész, ellenőrizve: 2026-12-06 és 2026-12-07 azonos hétkulcsot ad,
      2026-12-13 mást; az ablak mind a 305 napja pontosan egy héthez tartozik
      (45 hét); `hetiCimke` → „adventi idő 2. hete". **Döntés menet közben**:
      a heti URL a vasárnap ISO-dátuma lett, nem szezonnévből képzett szöveg
      (lásd a terv "Döntések" szakaszának új pontját)
- [x] `src/lib/parts.ts`: a `parts`/`parts2` csoportosítása nézet szerint
      (`miseReszek`, `olvasmanyokReszek`, `hivekKonyorgeseReszek`, eredeti
      sorrendet megtartva), a tömb típusú részek kezelése (`alternativa`,
      `valtozatOka`), a `propria`/`comunia` címke kiolvasása (előkészítve a
      6. fázisra), az egyetemes könyörgés szerkezetes mezőinek használata ha
      vannak, különben `text`-re esés
      → kész, ellenőrizve: a húsvéti vigília (2026-04-05) mind a 16 elemét
      helyesen adja vissza: 7 "olvasmány" címke (2 alternatívaként,
      "rövidebb forma" oka), a köztes zsoltárokkal; 2026-12-06 Mise-részei
      pontosan a hat várt tételt adják, könyvbeli sorrendben

**A `parts` olvasásának szabálya** (a 2026-04-05-i vigíliából visszafejtve):
a lista **sorrendje tartalmi** — az azonos `short_title`-ű elemek egymás utáni
tételek, nem alternatívák (a vigílián hét olvasmány van, mindegyik a saját
zsoltárával). **Alternatívát az jelöl, hogy egy elem maga is lista**, és a
benne lévő tételek `cause` mezője mondja meg a különbséget („rövidebb forma",
„A évben"). Ha nincs `cause`, az azt jelenti, hogy szabadon választható.
A frontend ezt az egy szabályt ismeri, kivétel nélkül.

### 4. fázis — nézetek

- [x] `DirektoriumKartya.astro`: ünnep neve + rangja + liturgikus szín,
      olvasmányhelyek (köznapi/saját bontásban), Dicsőség/Hitvallás jelzés,
      zsolozsmás kötet + zsoltáros hét, bűnbánati jel
      → kész, ellenőrizve: a naptár és a heti nézet is ezt a komponenst
      használja, 2026-01-03-hoz hasonló több-ünneplésű és saját-olvasmányos
      napokon (lásd a naptár-ellenőrzésnél) helyesen jelenik meg a "VAGY" +
      köznapi/saját bontás
- [x] Címlap: mai kártya + a mai nap nézet-gombjai, alatta egyenrangú
      **Holnap** és **Heti liturgikus rend** gomb, majd naptár és leírás
      → kész, ellenőrizve: build + dev-szerver, a gyökér 200-at ad, a három
      gomb (Nap/Mise/Olvasmányok) és a Holnap/Heti rend gomb jó URL-t ad
- [x] Heti direktórium (`/het/…`): hét nap kártyája, lapozás előre-hátra
      → kész, ellenőrizve: 45 hét generálódott az ablakra, mindegyik 7 napos
      kártyasort ad, a vasárnap ISO-dátuma az URL (lásd a terv "Döntések"
      szakaszának menet közbeni pontját)
- [x] Ablakszél a heti nézetben: a határhéten a kilógó napok kártyája
      nézet-gombok nélkül jelenik meg, és a legrégebbi héten nincs
      „előző hét" gomb
      → kész, ellenőrizve: a build utáni linkellenőrző script (1653 HTML-fájl,
      5471 nap-hivatkozás) **egyetlen** ablakon kívülre mutató `<a href>`-et
      sem talált - minden nap-hivatkozás a `NapLink`-en megy keresztül
- [x] Naptár (`/naptar/2026/`): a mostani tömör táblázat átemelve a könyv-
      stílusba, horgonnyal a mai napra, az ablakon kívüli napok link nélkül
      → kész, ellenőrizve: 2025/2026/2027 évre generálódott, a 2026-01-03-as
      (két ünneplés) sor helyesen mutatja a "VAGY" + köznapi/saját bontást a
      valódi adatból kiolvasott refekkel. **Egyszerűsítés a régi
      naptar.html-hez képest**: a szezon-oszlop rowspan-nal összevonva, a
      zsolozsma-kötet/hét oszlop viszont nem (minden sor önmagában teljes,
      csak kevesebb vizuális összevonással) - lásd a fájl tetején a megjegyzést
- [x] Napi címlap (`/2026-12-06/`): fenn a direktórium-kártya, utána a
      nézet-linkek, majd ünneplésenként lenyíló olvasmányok
      → kész, ellenőrizve: 2026-12-09 (két ünneplés) mindkét ünneplésre külön
      Mise/Olvasmányok linket és lenyíló olvasmányt ad, a megfelelő slug-gal
- [x] A napi lap navigációja (előző/következő nap, heti nézet, ma)
      → kész, ellenőrizve a linkellenőrzővel (lásd fent); **egyszerűsítés**:
      külön "előző/következő vasárnap" gomb nem készült (a "Heti nézet" gomb
      ugyanoda vezet, kevesebb navigációs elem - ha hiányzik, pótolható)
- [x] Olvasmányok nézet: olvasmány, zsoltár (válasz-ismétléssel), szentlecke,
      alleluja, evangélium; a cím alatt az áthúzott/vastag köznapi–saját
      választó; az egyetemes könyörgések nyomtatásban új oldalon
      → kész, ellenőrizve: 2026-12-06 lapja helyesen adja vissza a zsoltárt
      (Válasz + Előénekes-sorok, válasz-ismétléssel) és az egyetemes
      könyörgést (a jelenlegi, még nem szerkezetes `text`-re esve vissza,
      ahogy várható a 6. fázis előtt); a `.uj-oldal` osztály nyomtatásban
      oldaltörést ad (print.css)
- [x] Több hívek könyörgése esetén a megjelenítés a `title` alapján (ha
      nincs `title`, a `text` első pár szava) - lásd `hivekKonyorgeseCimke`
      → **a jelenlegi (6. fázis előtti) adaton több egyetemes könyörgés
      mindig egymás utáni, külön tételként jön** (nem beágyazott listaként),
      így a Tetel.astro egyszerűen sorban mutatja mindkettőt, címkével, ha
      van `title` - nincs adatvesztés. Az ablakban jelenleg nincs élő példa
      a több hívek könyörgésére (2026-01-13 ablakon kívül esik), ezért ez a
      konkrét eset csak kóddal, nem éles lappal ellenőrzött; a mögöttes
      `hivekKonyorgeseReszek` szűrés viszont a 3. fázisban egységtesztelve lett
- [x] Mise nézet: kezdőének, könyörgés, Dicsőség, Hitvallás, felajánló
      könyörgés, prefáció (kinyitható), áldozási ének, áldozás utáni könyörgés
      → kész, ellenőrizve: 2026-12-06 lapja a `misekonyv_2.jpg` tételsorrendjét
      követi tartalmilag; **a pixelpontos tipográfiai finomhangolás (betűméret,
      térközök a referenciaképekhez képest) a felhasználó vizuális
      visszajelzésére vár** - a dev-szerver fut, lásd a chat üzeneteit
- [x] Miseproprium nélküli napon a lap megjelenik a meglévő tételekkel, a
      hiányzók helyén **nevesített hiányjelzéssel**, öröklés nélkül
      → kész, ellenőrizve: 2026-12-07 (Szent Ambrus, adventi köznap) lapja
      a hiányjelzés-szöveget mutatja, nem a vasárnapi könyörgést - **ez a
      3. fázisban tervezett automatikus öröklés (évközi köznapokon) még NEM
      készült el (az a 6. fázis Python-oldali feladata)**, egyelőre minden
      miseproprium nélküli nap (évközi is) hiányjelzést kap
- [x] 404-es lap
      → kész, ellenőrizve: `/2026-01-03/` (ablakon kívüli, valódi nap) 404-et
      ad, a 404-lap a naptárra és a JSON-okra mutat

### 5. fázis — címek és átmenet

- [x] `?date=` belépőlapok (`/nap`, `/mise`, `/olvasmanyok`), kezelve a
      `ma` / `today` / `holnap` / `tomorrow` kulcsszavakat
      → kész, ellenőrizve (dev-szerver + production build szkript-kimenete):
      `/mise/?date=2026-12-06` helyesen `/2026-12-06/mise/`-re irányít át.
      **Egyszerűsítés**: nem `<meta refresh>`, hanem kizárólag kliensoldali
      JS (`location.replace`) - a query-paraméter feloldása eleve csak
      JS-sel lehetséges (build-időben nem ismert az URL), a `<meta
      refresh>` itt nem adna hozzá semmit; `<noscript>` ad JS nélküli
      szöveges üzenetet
- [x] A régi címek megőrzése (`nap.html`, `naptar.html`, `ma.html`,
      `holnap.html`) átirányító lapként, `web/public/`-ba tett nyers HTML-lel
      (relatív útvonallal, hogy a base-tól függetlenek legyenek)
      → kész, ellenőrizve: mind a négy fájl a `dist/` gyökerébe kerül, nem
      ütközik az új `/nap/`, `/mise/`, stb. útvonalakkal (a `trailingSlash:
      'always'` miatt azok `.../index.html`-be épülnek). **Egyszerűsítés**:
      `index.html`-hez nem kell külön átirányító - az új valódi címlap már
      eleve ugyanazon az URL-en szolgál ki tartalmat, nincs mit "átirányítani"

### 6. fázis — adatréteg (Python, lokális futtatás + commit)

- [~] `part_processor`: a prefáció címének kibontása a `text` elejéről önálló
      `title` mezőbe - **kihagyva, emberi átnézést igényel.** A forrás
      (`readings/*.json`) prefáció-szövegei ellenőrizve (15 minta,
      `szentek`/`olvasmanyok`/`vasA-C`.json): **legalább hat különböző
      mintázat** keveredik - van, ahol a cím sima szöveg az első sorban; van,
      ahol a szöveg "Misekönyv NNN. oldal"-lal kezdődik, cím nélkül; van,
      ahol a TELJES "szöveg" csak egy hivatkozás ("I. vagy II. prefáció az
      apostolokról, Misekönyv 461-462. oldal"), nincs is kifejtve; van, ahol
      `<i>alcím</i>`-mel kezdődik, plain cím nélkül; van, ahol egyből "Az Úr
      legyen veletek."-tel indul, se cím, se alcím. Egy vakon írt regex ezek
      egy részén biztosan rosszul vágna (pl. a "Misekönyv 433. oldal" sort
      címnek nézné) - ez rosszabb, mint a jelenlegi, őszinte állapot (a
      `Tetel.astro` üres `title` esetén csak "prefáció"-t ír összecsukva, a
      teljes szöveg a kinyitott testben marad). **Emberi átnézés kell** a
      mintázatok teljes feltérképezéséhez, ideális esetben a misekönyvvel
      összevetve - ez önálló feladat, nem ennek az ágnak a része.
- [x] `propria` mező bevezetése a part-okon (emberi címke), kezdve az
      egyetemes könyörgések közös forrásának megjelölésével
      → kész, ellenőrizve: `python3 generate.py --previous-years 1
      --do-next-year` lefuttatva, 2026-01-20 mindkét egyetemes könyörgése
      `propria: "szentek könyörgéseiből"` címkét kap (a cím
      `^\d+\.\s` mintájából, 246/262 forrásbeli cím illeszkedik rá), az
      `API.md` leírja a mezőt, és a frontend (`Tetel.astro`) ki is írja
- [x] Miseproprium öröklése **kizárólag** az évközi idő (`season: 5`)
      köznapjain, az előző vasárnapról, `propria` címkével
      → kész, ellenőrizve: 2026-02-09 (évközi köznap) mind a hat
      mise-tétele `propria: "évközi 5. vasárnap"` címkét kap, 2026-12-07
      (adventi emléknap) nem örököl semmit; `validate_igenaptar.py`
      zölden fut ("EREDMÉNY: SIKERES", a figyelmeztetések száma és
      tartalma változatlan a generálás előtti állapothoz képest -
      `readings/errors.txt` diffje csak az időbélyegekben tér el). Az
      Astro build is ellenőrizve: a propria-címke ténylegesen megjelenik
      a renderelt Mise lapon
- [x] `flatten_prayer_of_the_faithful` (`part_processor.py`): a visszaalakított
      `text` MELLÉ megtartja az eredeti `intro`/`prayers[]`/`outro` mezőt is
      (korábban eldobta). **Fontos**: a függvény más fogyasztók (KAPP,
      API.md) miatt marad, a `text`-et továbbra is előállítja - csak a
      forrás-mezőket nem dobja el emellett
      → kész, ellenőrizve: 2026-12-06 egyetemes könyörgésén ott van mind a
      `text`, mind az `intro`/`prayers`/`outro`; `validate_igenaptar.py`
      zölden fut
- [~] A több hívek könyörgése alternatíva-szerkezete - **kihagyva, mert már
      eddig is helyes volt.** A 3. fázis ellenőrzésekor kiderült, hogy ez
      eredetileg téves megállapítás volt (lásd a terv "Ismert korlát: a közös
      választása" szakaszának javított bekezdését) - a saját feltáró
      scriptünk lapította ki a beágyazott listát, nem a tényleges adat volt
      hibás. 2026-01-13 (és mind a 3284 ellenőrzött `parts`/`parts2` lista,
      2025-2028) már most helyesen, beágyazott listaként adja vissza a több
      hívek könyörgést.

### 7. fázis — zárás

- [x] `README.md`, `DEVELOPMENT.md`, `API.md` frissítése: új mappastruktúra, a
      CI-ban futó Astro-build, a generálási ablak, a `propria` mező, az
      egyetemes könyörgés átadott `intro`/`prayers`/`outro` mezői, az
      alternatívák szerkezete, **és egy szakasz arról, milyen adat hiányzik
      még** (lásd lent)
      → kész, ellenőrizve: a `DEVELOPMENT.md` mappafája a `web/` projektet is
      leírja, a `static.yml`-ről szóló szakasz az Astro-buildet és a heti
      `schedule`-t dokumentálja; az `API.md`-ben megvan a `propria`, az
      `intro`/`prayers`/`outro`, és a "Még hiányzó / kiszámolandó adat"
      szakasz; a `README.md` "Az eredmény" linkjei az új URL-sémára mutatnak
- [~] A régi `static/*.html`, `igenaptar.css` eltávolítása - **egyelőre
      szándékosan megtartva.** A felhasználó jelezte, hogy a régi
      fájlokból még szeretne mutatni/tanulni, mielőtt törlünk - ez marad
      nyitott pont a `main`-be olvasztás előtt
      → kész lesz, ha: a felhasználó jóváhagyja a törlést, és utána a
      `static/` alatt már csak generált `*.json` és az `images.zip` marad
- [~] Build-idő mérése a CI-ban - **nincs ellenőrizve: push-jóváhagyásra vár**
      (lásd a static.yml 1. fázisbeli megjegyzését). Lokálisan a teljes
      `npm run build` 1656 oldalra ~2-6 másodperc (a `npm ci`
      függőségtelepítés ehhez képest lesz a CI-ban a domináns idő) - ez
      biztató jel, de a tényleges CI-futás nincs mérve
- [ ] Összefésülés a `main`-be, néhány iteráció és átnézés után
      → kész, ha: a `main`-re pusholt változat a Pages-en él, és a `2026.json`
      továbbra is kiszolgálódik

## Ismert korlát: a közös választása (nem most oldjuk meg)

Egy szent emléknapján gyakran **választható, melyik közösből merítünk** — Szent
Balázs „püspök és vértanú", tehát a könyörgés, a felajánló könyörgés, az
áldozás utáni könyörgés és a hívek könyörgése jöhet a vértanúk vagy a
lelkipásztorok közöséből. A lényeg, hogy ezeknek **együtt** kell váltaniuk.

Ma ezt semmi nem köti össze: a generátor mindent egyetlen `parts` listába tesz,
nincs külön „propria" és „readings" fogalom, és a `parts`/`parts2` bináris csak
a köznapi–saját olvasmány tengelyt fedi le, a közös választását nem.

**A nyersanyag viszont megvan.** A celebration `comunia` mezője (2026-ban 61
ünneplésnél kitöltött) felsorolja a szóba jöhető közösöket, azonosítóval:

```json
"comunia": [
  {"#text": "vértanú férfi", "@Id": "6"},
  {"#text": "lelkipásztorok – püspökök", "@Id": "2"}
]
```

**A megoldás iránya:** ahogy az ünnep megkapja a közösei listáját, úgy kapjon
**minden érintett part is egy `comunia` címkét** arról, melyikből való. Ha két
hívek könyörgése van, az egyiken „vértanú férfi", a másikon „lelkipásztorok –
püspökök" áll — és a frontend ez alapján szűr. A címkézetlen tételek
(olvasmány, zsoltár, evangélium) mindig látszanak. Egy kapcsoló a lap tetején
így az összes azonos közöshöz tartozó tételt együtt váltja.

**Amiért ez nem megy most, magától:** a part-okon ma nincs ilyen címke, és
automatikusan nem lehet megbízhatóan kitalálni. A hívek könyörgései *gyakran*
párhuzamosak a `comunia` listával, sorrendben is (Szent Balázs → „31. A
VÉRTANÚKRÓL" + „32. A PÁPÁKRÓL VAGY LELKIPÁSZTOROKRÓL") — **de nem mindig:**
Boldog Özsébnél a `comunia` *lelkipásztorok – papok*, a könyörgés viszont „36.
A SZENT FÉRFIAKRÓL"; Szent Anszgárnál egy közös szerepel, de két könyörgés
tartozik hozzá. Jó heurisztika tehát, nem azonosság. A címkét a `readings/`
forrásadatban kell kézzel felvinni, és a generátornak csak továbbadnia.

**Amit most kell megtennünk, hogy később ne fájjon:** a `src/lib/parts.ts` ne
dobja el a part ismeretlen mezőit — így a `comunia` címke megjelenésekor elég
lesz a szűrést és a kapcsolót hozzátenni, a renderelőt nem kell bántani.

**Javítva egy korábbi téves megállapítás** (a 3. fázis ellenőrzésekor derült
ki): eredetileg azt hittük, a több hívek könyörgése hibásan, a `parts`
legfelső szintjén, egymás mellett szerepel (nem beágyazott listaként) - ez
**téves volt**: a saját feltáró Python-scriptünk lapította ki a beágyazott
listát kiíratáskor, nem a tényleges adat volt hibás. A valódi generált
JSON-ban (ellenőrizve mind a 3284 `parts`/`parts2` listán, 2025-2028)
**mindig** helyesen, beágyazott listaként szerepel, ha egy ünneplésnek több
hívek könyörgése van (pl. 2026-01-13, Szent Hiláriusz: `parts2[4]` egy 2 elemű
lista, `cause` nélkül - ez azt jelenti, szabadon választható). A
`Tetel.astro` meglévő alternatíva-kezelése ezt a mai adaton is helyesen
jeleníti meg, Python-oldali javítás nélkül. Ha majd lesz `comunia` címke, az
ugyanerre a meglévő szerkezetre kerül rá.

## Még hiányzó / kiszámolandó adat

Ez a lista az `API.md`-be is bekerül, hogy ne csak a tervben éljen:

- **Advent, karácsonyi idő, nagyböjt és húsvéti idő köznapjainak saját
  miséje** (kezdőének, könyörgés, felajánló és áldozás utáni könyörgés,
  áldozási ének). Amíg nincs meg, ezeken a napokon hiányjelzés áll.
- **Prefáció-hivatkozás** a saját prefáció nélküli napokon (melyik időszaki
  prefáció jár).
- **Prefáció-cím kibontása önálló mezőbe.** A forrásban a cím a `text` elején
  él, de legalább hat eltérő mintázatban (van, ahol nincs is cím, csak egy
  "Misekönyv NNN. oldal" hivatkozás) - emberi átnézést igényel, lásd a 6.
  fázis checklistjének idevágó, szándékosan kihagyott pontját.
- **Zsoltár strukturált alakja**: az akcentusjelek, a `*` és a `†` adatként, nem
  `<u>`/`<sup>` HTML-ként — ez kell a hiteles zsoltár-tördeléshez.
- **`comunia` címke a part-okon**: melyik közösből való az adott könyörgés,
  felajánló könyörgés, áldozás utáni könyörgés és hívek könyörgése. Kézi
  adatmunka a `readings/` alatt (lásd a „Ismert korlát" szakaszt).
- **`parts2cause` szövege nem megbízható típusjelzés.** Pl. 2026-12-29
  (Becket Szent Tamás, karácsony nyolcadában) `parts2cause: "(Vagy) saját
  olvasmányok"`, miközben a `parts2` **teljes miseproprium** (kezdőének,
  könyörgés, felajánló könyörgés, prefáció, áldozási ének, áldozás utáni
  könyörgés), nem csak olvasmány. A frontend ezért a köznapi/saját váltó
  feliratát **nem** a `parts2cause`-ból, hanem rögzített, nézetenkénti
  szövegből állítja elő ("köznapi olvasmányok"/"saját olvasmányok" az
  Olvasmányok lapon, "köznapi mise"/"saját mise" a Mise lapon), és csak
  akkor mutatja a váltót, ha az adott nézet szűrt tartalma ténylegesen
  különbözik a kettő között (lásd `vanErdemiKulonbseg` a `parts.ts`-ben).
  A `parts2cause` szöveg változatlanul megjelenhet kiegészítő
  magyarázatként a napi címlap ünneplés-választóján.
- A nyomtatott direktórium további mezői, ha egyszer közelíteni akarjuk:
  zsolozsma-részletek (Oi., Ed., Bi.), az eucharisztikus ima megkötései, búcsúk,
  „idén elmarad" megjegyzések, parancsolt ünnep jelzése, gyertya- és
  virágszámok (GY/V).

## Finomítások a felhasználói visszajelzés alapján (a 7. fázis után)

A hat nézet elkészülte után kapott, konkrét visszajelzések:

- **Naptár - zsolozsma oszlop**: a kötet és a hét mostantól csak akkor
  jelenik meg, ha változik (vagy ez az első nap) - nem rowspan-nal, hanem
  üresen hagyva a cellát, mint a régi `naptar.html`-ben (a kettő
  egymástól függetlenül vált).
- **Naptár - "ugrás a mai naphoz"** és **évlapozás** (`← 2025` / `2027 →`),
  csak akkor jelenik meg, ha a szomszédos évre tényleg van generált adat
  (`mindenEv.has(...)` - mindkét irányban, nem csak előre).
- **Naptár - liturgikus szín**: önálló, keskeny színcsík oszlop lett (nem
  rowspan-nal a szezon-cellához kötve, mert a szín napi szinten is
  változhat a szezonon belül, pl. egy fehér ünnep a zöld évközi időben).
- **Bűnbánati/vasárnapi kereszt-jelek mindenhol**: `BunbanatJel.astro`
  (és a vasárnap-jel inline) mostantól `title` attribútummal (desktop
  hover) ÉS egy közös, mindig jelenlévő lábjegyzet-horgonnyal
  (`#jelmagyarazat` a `Konyv.astro`-ban) - mobilon a jelre koppintva oda
  ugrik az oldal. Ez az egyetlen hely, ahol a jelek jelentése áll, nem kell
  duplikálni nézetenként.
- **Papír-háttér halványítva** a fehérhez közelebb (`--papir`/
  `--papir-sotetebb` a `konyv.css`-ben) a visszajelzés alapján.

Ellenőrizve: `npm run build` (1656 oldal, hiba nélkül), `npm run check`
(0 hiba), a linkellenőrző script újra lefuttatva (5471 nap-hivatkozás,
egy sem mutat ablakon kívülre), és kézzel ellenőrizve a 2026-os naptár
néhány konkrét napja (2026-01-01 első nap mindkettőt mutatja, 2026-01-02/03
egyiket sem, 2026-01-04 csak a hetet; 2025 évnél nincs "előző év" gomb,
2027-nél nincs "következő év" gomb).

### További kör: a keresztjelek pontosítása, `proPopulo` a generátorba

- **Naptár - Idő/Zsolozsma oszlop keskenyítve**: a fejléc szövege
  ("Időszak"/"Zsolozsma") szabta meg az oszlopszélességet auto
  table-layout mellett - rövidített fejlécre ("Idő"/"Zsol.", teljes szó
  `title`-ben) és `width: 1%` trükkre váltva, hogy az Ünnep oszlop kapja
  a felszabaduló helyet.
- **A vasárnapi kereszt valójában NEM a bűnbánati jellel azonos
  jelentésű** - a felhasználó pontosította: a † a napi mise előtt a
  „pro populo"/„ad intentionem Ordinarii" mise-kötelezettséget jelzi a
  plébánosokra nézve (CIC 534.), mindig **piros**. A bűnbánati szintek
  pontos neve is javítva a felhasználó idézete szerint: † bűnbánati nap,
  †† hústilalmi nap, ††† szigorú böjti nap (nem "nagyböjti péntek", ahogy
  korábban írtam).
- **A jel a NAPÉ, nem az ünneplésé** - a `DirektoriumKartya.astro`-ban
  korábban az ünneplések listáján belül ismétlődött (egy többünneplésű
  napon többször jelent volna meg); most a dátumsorhoz kötve, egyszer.
- **`required` mező NEM alkalmas a "parancsolt ünnep" jelzésére** -
  ellenőrizve: a nagy főünnepeken (Karácsony, Nagyboldogasszony,
  Mindenszentek, Újév, Vízkereszt, Pünkösd) mindenhol `required: 0`,
  miközben egy sima hétfői köznapon `required: 1` - tehát ellentétes
  azzal, amit sejtettünk, valami más (zsolozsmás) jelentése van. Nem
  használtuk fel.
- **Parancsolt ünnepek fix listája a felhasználótól**: jan. 1., jan. 6.,
  aug. 15., nov. 1., dec. 25. (áldozócsütörtök és Vízkereszt Magyarországon
  NEM külön ünnep a felhasználó eredeti feltételezésével szemben - ez
  menet közben derült ki, a végleges lista az övé).
- **`proPopulo` áthelyezve a generátorba** (a felhasználó kérésére: "a
  frontend minél kevesebbet gondolkozzon") - `lib.data_transformer.
  isProPopuloDay()` számolja (vasárnap VAGY a fenti lista), a
  `date.proPopulo` mezőbe kerül (napi, nem ünneplésenkénti tulajdonság),
  dokumentálva az `API.md`-ben és az `igenaptar-schema.json`-ben is. A
  frontend (`ProPopuloJel.astro`) ezentúl csak ezt a logikai értéket
  jeleníti meg, nem számol semmit.
- **A bűnbánati nap kivétel-listája már eddig is helyes volt** - a
  felhasználó egy második, külön idézetet hozott (febr. 2., márc. 25.,
  máj. 1., aug. 20., szept. 8., dec. 24., dec. 31., okt. 23. mentesség a
  pénteki bűnbánat alól) - ellenőrizve: ez **szó szerint megegyezik** a
  `dayOfPenance()` már meglévő `exceptions` listájával, élesben helyesen
  működik (pl. 2026-05-01 péntek, mégis `dayOfPenance: 0`). Nem kellett
  változtatni rajta.

A generátort újra kellett futtatni a `proPopulo` mező miatt - a
breviár-cache időközben elavulttá vált az 1 napos frissességi határ
szerint, de a nyers XML-ek (a felhasználó szerint) még jók voltak, ezért
`data_loader.convertBreviarXml()`-lel, hálózat nélkül frissítettük a
cache-t a böngészős letöltés helyett. `validate_igenaptar.py` zölden fut,
a figyelmeztetések tartalma változatlan.

### Hiányzó osztott liturgikus színek (colorId 7, 8)

A színtérkép csak `colorId` 1-6-ot ismerte (+ a 9-es osztott színt
háromszor, külön-külön inline kódolva) - a 7 (lila|fekete, Halottak
napja) és 8 (lila|fehér, Nagycsütörtök) teljesen hiányzott, ezért azokon
a napokon sem a gömb, sem a színcsík nem kapott színt. `szinHatter()`
egységesen CSS `background` értéket ad (sima szín vagy fele-fele
`linear-gradient`, a felhasználó eredeti CSS-ötlete alapján), `szinSzegelyKell()`
dönti el, kell-e szegély. Az `API.md` "Liturgikus szín" táblázata
kiegészítve, a 6-os sor javítva (nem Halottak napja - az a 7-es).

### Bűnbánati nap: emléknapon (level 9) is megmaradó jel

A felhasználó megfigyelte, hogy a hivatalos direktórium az adventi
"kiemelt" péntekeken (pl. "adventi idő 3. hét, péntek" december 17-24.
között, amikor a nap `level` 9-re emelkedik) is megtartja a bűnbánati
keresztet. A `dayOfPenance()` korábbi `level < 10` határa ezt tévesen
nullázta (level 9 = emléknap is feloldott a bűnbánat alól, holott csak
főünnep/ünnep, level 1-8, oldhat fel) - javítva `level < 9`-re, a
docstringben és egy inline kommentben is megindokolva. Ellenőrizve:
2026-12-18 és 2027-12-17 mostantól helyesen `dayOfPenance: 1`.

### API.md kiegészítve a `dayOfPenance`/`proPopulo` részletes magyarázatával

Mindkét mezőről eddig csak egy rövid inline komment volt - most egy
önálló "Bűnbánati nap és pro populo nap" szakasz írja le a pontos
szabályokat (szintenkénti jelentés, a kivétel-lista, a level-alapú
felmentés, a parancsolt ünnepek listája), a forrás-hivatkozásokkal
együtt, hogy ne csak a kódban (és ebben a tervben) éljen.

## Teendők a felhasználónál

- A 6. fázis minden lépése után **lokálisan kell futtatni a `generate.py`-t**, és
  a frissült `static/` + `napi_batyuk/` kimenetet commitolni — a CI ezt nem
  tudja megtenni (a `breviar.sk` Cloudflare mögött van).
- Az ág átnézése és a `main`-be olvasztás jóváhagyása.
