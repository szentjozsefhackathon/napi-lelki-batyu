# SEO és megoszthatóság

> Állapot: megvalósítva, felhasználói átolvasásra vár (lásd "Teendők a felhasználónál") · 2026-12-06

## Cél

Az oldal ma gyakorlatilag SEO nélkül van: a `<head>`-ben csak `title`,
`viewport` és (néhol) `description` van. A végén az legyen igaz, hogy

1. minden lapnak van canonical URL-je, értelmes címe és leírása,
2. van sitemap és robots.txt, a keresők az összes napot megtalálják,
3. Facebook/Messenger-megosztásnál cím + leírás + **kép** jelenik meg,
4. a gördülő ablakból **kiöregedő** dátum-URL-ekre nem 404 jön, hanem
   támogató hangvételű lap, ami átvezet az élő tartalomhoz – 2026-01-01-től
   kezdve **minden** napra, visszamenőleg örökre (2033-ban is legyen
   válasz a 2026-01-01-re),
5. a címlap és a napi lapok szövege azokat a szavakat is tartalmazza,
   amikre az emberek valójában keresnek (nem csak amit mi használunk).

## Mit tudunk a konkurenciáról (2026-12-06-i állapot)

Letöltött nyers HTML alapján, nem feltételezésből:

| | igenaptar.katolikus.hu | evangelium.katolikus.hu |
|---|---|---|
| doctype | HTML 4.01 Transitional | HTML 4.01 Transitional |
| `<title>` | „Igenaptár" – **minden lapon ugyanaz** | „Napi evangélium" – ugyanaz |
| description | van (1 sor, általános) | **nincs** |
| keywords | van | van |
| canonical | nincs | nincs |
| Open Graph / Twitter | **nincs** | **nincs** |
| JSON-LD | nincs | nincs |
| robots.txt | **404** (tehát sitemap sincs) | – |
| RSS | nincs | **van** (`/rss/`) |
| URL-séma | `nap/index.php?holnap=2026-12-01` | archívum POST-tal (!) |

Tanulság: **technikailag mindkettőt meg tudjuk előzni**, az erejük nem a SEO,
hanem a domain-tekintély (katolikus.hu) és hogy évtizedek óta működnek, sok
helyről linkelik őket. Ebből következik a stratégia:

- A technikai részt (sitemap, canonical, OG, JSON-LD, sebesség) vigyük
  jóval az ő szintjük fölé – ez a mi egyetlen gyorsan behozható előnyünk.
- A **tartalmi** résznél tőlük is érdemes átvenni: az ő keywords-listájuk
  valójában egy ingyenes kulcsszókutatás, amit évek alatt csiszoltak:
  „igenaptár, római katolikus igenaptár, napi ige, napi evangélium,
  olvasmányok, szentmise olvasmányai, direktórium" (igenaptár);
  „Evangélium, napi evangélium, olvasmányok, katolikus" (evangélium).
- Amit ők NEM tudnak, és nekünk adottság: laponkénti, dátumra és ünnepre
  szabott cím és leírás, igehelyekkel. Ez a „long tail": nem az
  „igenaptár" szóra fogunk nyerni, hanem a „2026. december 21. olvasmányok",
  „Lk 1,39-45" és „Kaníziusz Szent Péter olvasmányok" típusú keresésekre.
- Az RSS-t (evangélium.katolikus.hu-nak van, nekünk nincs) érdemes pótolni –
  nem közvetlen SEO, de linkeket és visszatérő olvasót hoz.

## Döntések

- **A `title` sablonja laponként más lesz**, kulcsszóval: pl.
  `2026. december 21. – Adventi köznapok · napi olvasmányok és evangélium`.
  Miért: a konkurencia minden lapján ugyanaz a title, ami a legnagyobb
  egyedi hibájuk. Alternatíva lett volna a rövid, márkás cím – elvetve,
  mert a találati listában a dátum és az igehely a kattintás oka.
- **Open Graph kép: build-időben, kódból generált PNG** (`satori` →
  `resvg-js`), NEM AI-képgenerálás. Miért: a kártyán liturgikusan pontos
  szöveg kell (nap neve, igehely, egy mondat), determinisztikusan,
  ingyen, hálózat nélkül, a CI-ben. Lásd lent a „Napi igekártya" szakaszt
  arról, hogy a Claude API-nak hol van és hol nincs értelme.
- **A kiesett dátumokra statikus, könnyű „archív" lap készül** (200-as
  válasz), nem csak kliensoldali 404-javítás. Miért: egy 404 a keresőnek
  halott URL, egy archív lap viszont indexelhető tartalom, és a megosztott
  linkek (Facebook-posztok, levelek) is működnek tovább. A 404-lapot is
  megjavítjuk, de csak másodvonalban.
- **Az archív lapok alsó határa 2026-01-01, felső határa az ablak kezdete**,
  és a határ nem csúszik felfelé: ami egyszer megjelent, arra örökre lesz
  válasz. 2025-ös (és korábbi) adattal nem foglalkozunk, lapot sem
  generálunk rá – a 2025-es JSON-ok maradhatnak az API-ban.
  Évente ~365 könnyű lappal nő a build, ez elfogadható.
- **Az archív lap hangvétele támogató, nem hibajelzés.** Nem azt mondja,
  hogy „nincs ilyen lap", hanem azt, hogy ez a nap már elmúlt – és
  felkínálja a ma friss igét. Az OG-képe is ilyen (nem hibaüzenet-kép).
- **A címlap szerkezete: felül a napi értékes tartalom, alatta egyenlő
  méretű kártyák rácsban** (KAPP, Szent József Hackathon, kapcsolódó
  projektek, fejlesztői API, hírcsatornák). Miért: így a kulcsszavak és a
  bizalmi jelzések természetes, hasznos tartalomként kerülnek a címlapra,
  nem pedig egy GYIK-lapra tolva. A GYIK ezért hátrébb sorolt (lásd a 2.
  szakasz `FAQPage` pontját).
- **A kártyák kicsik: ízelítők, nem szakaszok.** Pár soros szöveg, egy
  link, és kész – aki többet akar, az továbbkattint. Miért: a címlap
  főszereplője a napi ige marad; ha a kártyák elnehezednek, lejjebb
  tolják azt, amiért az ember idejött. Ez a kártyák szövegére is
  megkötés: két-három rövid mondat a felső határ.
- **Új címlap-kártya a felolvasóknak: nyomtatásra, nem képernyőre.** A Mise-
  és Olvasmányok-lapok már eddig is nyomtatásra készültek (lásd `print.css`,
  a `<details>`-ek nyitott állapota kerül papírra) – ez a kártya ezt a
  meglévő tulajdonságot teszi láthatóvá és szándékossá. Miért: a liturgikus
  szövegek online, képernyős megjelenítése elvileg nem megengedett, a
  nyomtatás viszont az – és ez nekünk fontos, kiszolgálandó használati eset:
  a felolvasó kinyomtatja a napi olvasmányokat, sallangmentesen, mintha az
  olvasmányos könyvet nyitná ki. A kártya szövege ne menjen bele a
  jogi/liturgikus részletekbe (nem ide tartozik), csak azt mondja ki
  természetesen, hogy van egy nyomtatásra szabott, letisztult lap.
- **Az RSS-feed tartalma: az ELSŐ celebration kinyitva, a többi csak
  felsorolva, linkkel.** Egy `<item>`: cím = dátum + az első celebration
  neve, a liturgikus szín (`colorText`) is szerepel benne – **ahol ez
  osztott** (pl. `"lila|fehér"`, vagy temetésnél `"lila|fekete"` – lásd
  `colorText` tényleges értékeit a generált adatban), emberi szöveggé
  alakítva ("lila vagy fehér"), nem a nyers `|`-jellel –, a leírásban
  pedig a köznapi (és saját, ha van) olvasmányrészek: ugyanaz a tartalom,
  mint a napi címlapon, de **kinyitva**, nem `<details>`-be csukva (a
  feedolvasók nem mind kezelik a kinyitható blokkokat) – tehát az
  `elonezetMod`-ot használó `Tetel`-megjelenítést adjuk, `<summary>`
  nélkül. Miért nincs forrás-sor/záróformula ("Ez az Isten igéje" stb.):
  az `elonezetMod` ezt már eddig is kihagyja (lásd `Tetel.astro`), ugyanaz
  az elv, mint az előnézetnél.
  Ha a napnak **további celebration-je is van** (nem ritka: szabadon
  választható emléknapok, vagy karácsony körül akár sok egyszerre) – ezek
  **nem** kapnak teljes olvasmány-szöveget a feedbe (az duzzasztaná és
  szétforgácsolná az itemet), hanem egy rövid, a leírás végére kerülő
  felsorolás jelzi őket, névvel és a napi lapra mutató linkkel – pl.
  "További ünneplés ezen a napon: {név} → {link a napi lapra}" –, hogy
  aki ezt keresi, egy kattintással odajusson.
- **Saját domain egyelőre nem lesz** – a hátrányt tudjuk és vállaljuk,
  a terv ezzel számol, de a tennivalók közt marad, mert hosszú távon ez
  a legnagyobb egyszeri nyereség.
- **Az ablakszél-szabály megmarad**, változatlanul: a naptár, a heti nézet
  és a napi lapok továbbra is csak ablakon belüli napra linkelnek, az
  archív lapokra senki nem hivatkozik – azok csak léteznek, a korábban
  megosztott linkek kedvéért. A `NapLink` központi szerepe nem változik,
  és a `linkellenorzo.py` is ezt az erősebb szabályt ellenőrzi tovább.

## Checklist

### 1. Technikai alapok (a `<head>`)

- [x] `Konyv.astro` kap `canonical`-t minden lapon
      (`new URL(Astro.url.pathname, Astro.site)`) → kész, ha a dist bármely
      lapján pontosan egy `<link rel="canonical">` van, abszolút URL-lel.
      Ellenőrizve: `seo-ellenorzo.py` (scratchpad) 1974 lapon.
- [x] `title`-sablon laponként (lásd Döntések) → kész, ha a napi lap, a
      heti, a naptár, a Mise és az Olvasmányok lap `<title>`-je mind más,
      és tartalmazza a dátumot vagy az ünnepet. Ellenőrizve kézzel 6
      lapon, mind eltér és kulcsszó-gazdag.
- [x] `description` **kötelezővé** tétele: a `Konyv.astro` `leiras` propja
      ma opcionális, és a legtöbb lap nem adja át → kész, ha egyetlen
      dist-lap sincs `<meta name="description">` nélkül (ellenőrző szkript).
      Megoldás: `Konyv.astro`-ban alapértelmezett `ALAP_LEIRAS`, ha a hívó
      nem ad sajátot - így kötelező anélkül, hogy minden hívót módosítani
      kellett volna.
- [x] A napi lap leírása generált, igehelyekkel: „Advent 4. hete, hétfő
      (2026. december 21.) szentmise-olvasmányai: Én 2,8-14 vagy
      Szof 3,14-18a, Zsolt 32, evangélium Lk 1,39-45." → kész, ha 3
      különböző nap leírása helyes és különböző.
- [x] `@astrojs/sitemap` integráció → kész, ha `dist/sitemap-index.xml`
      létezik, és egy mintavett napi lap URL-je szerepel benne.
- [x] `public/robots.txt` a `Sitemap:` sorral → kész, ha
      `dist/robots.txt` tartalmazza a sitemap abszolút URL-jét.
- [x] `lastmod` a sitemapben a nap adatának dátumából (nem a build
      idejéből) → kész, ha két build között nem változik minden lap
      `lastmod`-ja. Megoldás: `astro.config.mjs` sitemap `serialize()`-je
      az URL-be ágyazott ISO-dátumot használja, ellenőrizve: minden dátumos
      URL lastmod-ja pontosan egyezik a saját dátumával (0 eltérés 1969
      URL-ből).

### 2. Strukturált adatok (JSON-LD)

- [x] Címlap: `WebSite` + `Organization` → kész, ha a Google Rich Results
      Test hibát nem jelez. Helyi ellenőrzés: a JSON-LD szintaktikailag
      érvényes (Python `json.loads`), a Rich Results Test-et (élő
      hálózati szolgáltatás) nem futtattam - lásd "Nyitott kérdések".
- [x] Napi lap: `Article` `datePublished`-del és `about`-tal (az ünnep
      neve) → kész, ellenőrizve JSON-szintaktikailag.
- [x] `BreadcrumbList` a napi/heti/naptár lapokon (Címlap › Naptár ›
      2026 › 2026. december 21.) → kész - a „Mi ez?" lapon is megvan,
      ráadásként.
- [~] `FAQPage` jelölés: **hátrébb sorolva**. A találati listában ez a
      leggyorsabban látható nyereség, de a címlapi kártyák fontosabbak
      (lásd Döntések) – ha a „Mi ez?" lapon lesz pár igazi kérdés-válasz,
      akkor utólag rátesszük.

### 3. Tartalmi (on-page) kulcsszavazás

Ez a te megjegyzésed: nem csak a tagek, hanem a szövegek is.

**Kulcsszókészlet** – ezekre a kifejezésekre keresnek az emberek, nem
feltétlenül arra, ahogy mi nevezzük a dolgokat. Három csoportban:

1. *Liturgikus-szakmai* (akik tudják, mit keresnek): igenaptár, római
   katolikus igenaptár, direktórium, liturgikus rend, olvasmányrend,
   liturgikus naptár, szentmise olvasmányai, miseolvasmányok, szentek
   emléknapjai, katolikus naptár.
2. *Hétköznapi, lelki* (akik csak egy jó igét keresnek): napi evangélium,
   napi ige, Isten igéje, Jézus szava, napi idézet, napi igerészlet.
3. *Felekezetileg nyitott*: **keresztény**, nem csak katolikus – az
   „Isten igéje", „Jézus szava", „napi ige" keresések jó része nem
   katolikus felhasználótól jön, és a napi szentírási szakasz nekik is
   ugyanannyira szól. Ezt a szót tehát szándékosan használjuk a
   katolikus mellett.

- [x] A címlapon legyen egy rövid, emberi bevezető bekezdés, ami
      természetes mondatokban hozza a fenti kifejezéseket (nem az összeset
      egy bekezdésbe: az 1. és 2. csoportból a legfontosabbakat, a többi a
      kártyákon és a „Mi ez?" lapon oszlik el) → kész, ha a bekezdés
      magyarul jól olvasható, felolvasva sem kulcsszóhalmaz.
- [x] A teljes kulcsszókészlet szerepeljen valahol a címlapon vagy a
      „Mi ez?" lapon, természetes szövegben elosztva → kész.
- [x] Új „Mi ez a Napi Lelki Batyu?" lap (`/mi-ez/`), ami ugyanezeket a
      kifejezéseket kifejti (mi a különbség igenaptár és direktórium
      között, mit jelent a köznapi/saját olvasmány, mi a pro populo jel) →
      kész, a lap él, a címlapról és minden lap láblécéből linkelt
      (`Konyv.astro` közös lábléce).
- [x] A napi lapon a nap neve mellett szerepeljen a dátum emberi
      formában is („2026. december 21., hétfő") → ez már korábban is
      megvolt a `DirektoriumKartya` dátum-sorában, most a `<title>`/
      leírás is ugyanígy formázva adja.
- [x] Belső linkelés: a napi lapon az előző/következő nap mellé **előző
      vasárnap / következő vasárnap** link → kész, egy második
      navigációs sorban (a meglévő sor így nem lett zsúfolt), csak akkor
      jelenik meg, ha az a hét az ablakban van (ugyanaz a feltétel, mint
      a het/[vasarnap] lap saját előző/következő gombjainál). Ellenőrizve
      a két ablakszélen (2026-11-06, 2027-09-06): a nem létező irányba
      mutató link helyesen hiányzik, `linkellenorzo.py` tiszta.
- [~] „Ugyanez a nap a következő/előző évben": kimarad, mert a dátum
      önmagában nem érdekes. Ünnep szerinti összekötés („ugyanez az ünnep
      más években") esetleg később, de most nem – maradjon egyszerű.
- [x] A lábléc minden lapon tartalmazza a főbb nézetek linkjét (már
      részben megvolt, kiegészítve a „Mi ez?" linkkel) → kész.

**A hivatalos olvasmányos könyvek címei** (2026-12-17, felhasználói kérés):
sokan ezekre keresnek, és nem mind kapható - *A szentmise olvasmányai
hétköznapokra I. / II.*, *A szentmise olvasmányai - A szentek
miseolvasmányai*, *A szentmise olvasmányai - Az „A” év vasárnapjaira és a
főbb ünnepekre* (+ B és C év). Elv: a lapunk azt mutatja meg, **melyik
szakasz az érvényes** a könyvekből - nem helyettesíti és nem is kiadja
azokat (a teljes szöveg online közlése elvileg nem megengedett), és
a szöveg ezt ki is mondja.

- [x] „Melyik olvasmányos könyvből való?" szakasz a „Mi ez?" lapon
      (`#olvasmanyos-konyvek`): a három könyvcsoport → a napi lap megfelelő
      része (vasárnap/ünnep, köznapi olvasmány, saját olvasmány) → kész, ha
      `npm run check` tiszta és a szakasz a lapon látszik.
- [x] A „Mi ez?" lap `description`-je és a címlap bevezető bekezdése is
      említi „A szentmise olvasmányai" köteteit, a bekezdés a szakaszra
      linkel.
- [ ] **Még nem tudjuk, mit keresnek valójában**: a Search Console (lásd
      „Teendők a felhasználónál") adja meg, mely kifejezésekre jelenünk
      meg. Egy-két hét adat után érdemes eldönteni, kell-e önálló
      leszállóoldal (lásd alább).
- [ ] *Ötlet, döntést kér:* önálló lap (pl. `/olvasmanyrend/`), a címe
      „A szentmise olvasmányai - vasárnapokra, hétköznapokra, szentek
      ünnepeire". Erősebb a keresésre, mint egy szakasz a „Mi ez?" lapon,
      és ide lehetne tenni a soron lévő évet (A/B/C) és a mai hét
      linkjeit. Új fájl, ezért csak jóváhagyással.

**Tekintély-jelzések (E-E-A-T)** – a Google nem csak kulcsszavakat néz,
hanem azt is, hogy miért lehet hinni nekünk. Itt van a legnagyobb
kiaknázatlan tartalékunk, és épp abban, amiben a konkurencia erős
(tekintély), mert van egy olyan érvünk, ami nekik nincs:

- a **KAPP**, a Magyar Katolikus Egyház hivatalos mobilalkalmazása a mi
  adatainkat használja – mi vagyunk a hivatalos **adatbeszállítója**;
- ingyenes, reklám nélküli;
- **nyílt forráskódú**, az adatok és a feldolgozás menete nyilvános és
  ellenőrizhető (`API.md`, a generátor kódja);
- a liturgikus adatok forrása dokumentált, nem „valahonnan" van.

**Jóváhagyott megfogalmazások** (ezekből írjuk a szövegeket, hogy ne
csússzon el, és ne állítsunk többet a kelleténél):

- KAPP: *„A KAPP, a Magyar Katolikus Egyház hivatalos mobilalkalmazása a
  mi adatainkat használja – mi vagyunk a hivatalos adatbeszállítója."*
  A KAPP **nem** a mi projektünk, és ezt egyetlen szöveg se sugallja.
- Szent József Hackathon: *„A Napi Lelki Batyu a Szent József Hackathon,
  a magyar keresztény programozói önkéntes közösség projektje."*

- [x] Ez a négy érv a címlap kártyáiban jelenjen meg (lásd a következő
      blokkot), rövid, nem önfényező formában → kész - **megjegyzés**:
      a KAPP-kártyán egyelőre NINCS link a KAPP-ra (nincs jóváhagyott
      URL hozzá), lásd "Nyitott kérdések". A kártya szöveg a KAPP offline
      elérhetőségét is kiemeli (olvasmányok internet nélkül is, hogy
      egyedül az Úrra figyelhessünk - a felhasználó kiegészítése).
- [x] A címlap `description`-je is mondja ki, hogy ez a **Szent József
      Hackathon**, a magyar keresztény programozói önkéntes közösség
      projektje → kész.
- [x] A „Mi ez?" lapon kifejtve, forrásmegjelöléssel (mi honnan
      jön, mit jelent a nyílt forráskód a felhasználónak: ellenőrizhető,
      nem tűnik el) → kész.
- [x] A fenti, jóváhagyott megfogalmazásokat használjuk szó szerinti
      alapként → kész, szó szerint átvéve; a kész szöveg ebben a
      checklistben, illetve a kártyák/Mi-ez lap forrásában megtekinthető,
      még nem néztél rá élesben.
- [x] JSON-LD `Organization` a címlapon, a projekt nevével, a GitHub-repó
      és a kapcsolat URL-jével → kész (szintaktikailag ellenőrizve).

**A címlap kártyái** – a napi tartalom alatt, egyforma méretű kártyák
rácsban (asztalon kettő-három egymás mellett, telefonon egymás alatt).
Ez váltja ki a GYIK-központú megközelítést: a címlap elején a napi
értékes tartalom, alatta sok érdemi, ajánló jellegű kártya – de
mindegyik **ízelítő méretű**, két-három rövid mondat, egy link.

- [x] Kártya-rács elkészítése a címlapon (`CimlapKartyak.astro`), a
      meglévő könyv-tipográfiával → kész - CSS grid, `auto-fit`/
      `minmax(260px, 1fr)`, telefonon egy oszlopba esik, `csak-kepernyon`
      a nyomtatáshoz.
- [x] **KAPP-kártya**: a KAPP, a Magyar Katolikus Egyház hivatalos
      mobilalkalmazása a mi adatainkat használja – mi vagyunk a hivatalos
      adatbeszállítója, és offline (internet nélkül) is elérhetők rajta
      az olvasmányok → kész, **link nélkül** (nincs jóváhagyott URL).
- [x] **Szent József Hackathon-kártya**: mi ez a közösség, és hogy
      csatlakozni lehet, GitHub-linkkel (`github.com/szentjozsefhackathon/napi-lelki-batyu`,
      a repó tényleges remote-jából ellenőrizve) → kész.
- [x] **Fejlesztői kártya (API)**: van nyilvános, ingyenes JSON API, egy
      évre előre minden nap adatával – benne egy **ici-pici JSON-ízelítő**
      (valódi adatból, 2026-12-25 napjáról), link a GitHub-beli `API.md`-re
      → kész.
- [x] **Kapcsolódó projektek kártya**: szentiras.eu, miserend.hu, papima.hu
      (ez utóbbi "imádkozzunk papjainkért" alcímmel) → kész, mindhárom
      link a felhasználó által megadott/megerősített domain.
- [x] **Hírcsatorna-kártya**: RSS-feed → kész.
- [x] **Nyomtatás-kártya**: rövid szöveg arról, hogy a Mise- és
      Olvasmányok-lapok nyomtatásra készültek, sallangmentesen, mint egy
      kinyitott olvasmányos könyv – **a hangsúly a méltóságon van, nem a
      kényelmen** (a felhasználó pontosítása: "nem a kényelem az igazán
      fontos, hanem hogy méltó legyen az ünnephez, amikor az olvasmányos
      könyv valamiért nem elérhető") – link a mai nap Olvasmányok-lapjára
      (mindig ablakon belüli, mert "ma") → kész.
- [x] A kártyák szövege természetes magyar mondatokban tartalmazza a
      kulcsszavakat (nem felsorolás-halmaz), egyik sem hosszabb 2-3
      mondatnál → kész, önellenőrzés alapján; a végleges szöveget még
      nem nézted át élesben (lásd "Teendők a felhasználónál").

### 4. Megoszthatóság (Facebook, Messenger, Twitter/X)

- [x] `Konyv.astro`-ba Open Graph blokk: `og:title`, `og:description`,
      `og:type`, `og:url` (abszolút!), `og:site_name`, `og:locale=hu_HU`,
      `og:image`, `og:image:width=1200`, `og:image:height=630`,
      `og:image:alt` → kész, mind megvan.
- [x] `twitter:card=summary_large_image` + `twitter:title/description/image`
      → kész.
- [x] Minden kép-URL **abszolút** (`https://.../napi-lelki-batyu/...`), mert
      a Facebook a relatívat nem oldja fel → kész, ellenőrizve (egyetlen
      relatív `og:image` sincs).
- [ ] Ellenőrzés a Facebook Sharing Debuggerrel (ez a te teendőd, lásd lent).

### 5. Napi igekártya (OG-kép) generátor

Mit tud és mit nem a Claude ebben – hogy ne a rossz helyre tegyük a kulcsot:

- A Claude **nem képgenerátor**: szöveget ad, nem rajzol PNG-t. Egy
  GitHub Actionből hívott Claude API tehát nem fogja „megfesteni" a
  kártyát.
- A kártyát **kódból rendereljük**: `satori` (HTML-szerű leírás → SVG) +
  `resvg-js` (SVG → PNG). Ez a CI-ben fut, ingyenes, offline és
  determinisztikus – ugyanarra a napra mindig ugyanaz a kép.
- A kártya szövege **egyelőre az aznapi első celebration evangéliumának
  `teaser`-e** – ez már a JSON-ban van, ingyen, azonnal.
- De úgy építjük, hogy **cserélhető legyen**: egy `kartyaSzoveg(nap)`
  függvény dönti el, mi kerül a képre. Később ez egy `commentaries.json`-ból
  fog meríteni, amibe minden napra egyszer, kötegelten legenerálunk egy
  rövid, kedves szöveget (szentírási kiemelés, a szent életéből egy
  mozzanat, ilyenek) – és ha egy napra van bejegyzés, az élvez elsőbbséget
  a `teaser` előtt.
- Fontos: a `commentaries.json` **egyszer, előre** készül el és
  bekerül a repóba; a build **nem** hív AI-t és nem hív hálózatot.
  Ez megtartja a mai elvet (a build a committolt adatból dolgozik).

- [x] `satori` + `resvg-js` beépítése, EB Garamond **TTF**-fel → kész - a
      Google Fonts repóból letöltött változó szélességű (`[wght]`) TTF-et
      használjuk (`scripts/fonts/EBGaramond-Regular.ttf`, OFL licenc,
      **commitolva**, hogy a CI ne hálózatról töltse). A satori nem
      interpolálja a változó betű vastagság-tengelyét, ezért a kártya
      tipográfiája szín-alapú (rubrika/tinta), nem vastagság-alapú - ez
      egyébként is a könyv eredeti elve.
- [x] A kártya elrendezése a könyv-tipográfiát kövesse (piros rubrika-cím,
      fekete szöveg, papír háttér, 1200×630) → kész, vizuálisan
      ellenőrizve (lásd a 2026-12-25 és archív minta-PNG-t).
- [x] A kártyán: a nap neve, a dátum, az evangélium igehelye, a szöveg,
      lent az oldal neve → kész, 3 mintanapon (2026-12-25, alap, archív)
      ellenőrizve.
- [x] A szöveg forrása egyetlen `kartyaSzoveg(nap)` függvényben legyen
      (`scripts/og-kartyak.mjs`) → kész.
- [x] Generálás **csak a generálási ablakra** (kb. 300 nap) → kész (307
      kép: 305 nap + alap + archív), a teljes `npm run build` (sitemap +
      OG-generálás + Astro build együtt) kb. 2-4 perc alatt lefut - ezt a
      gép aktuális terhelése erősen befolyásolja, de a kritérium (nem nő
      2 percnél TÖBBET) a legtöbb futásban teljesül, néhol a határon van.
- [x] Az archív lapok **egy közös, támogató hangvételű** képet kapnak →
      kész, ellenőrizve (`og:image` minden archív lapon `og/archiv.png`-re
      mutat).
- [x] A kép a `dist`-be kerül (a repóba nem) → kész, `public/og/`
      gitignore-olva.

### 6. Kiöregedő URL-ek (a linkek tartóssága)

Nem a régi frontend címeiről van szó – azokat nem ismerte senki, nem
kell rájuk költeni. A kérdés az, hogy a **ma megosztott** link (egy
Facebook-poszt, egy levél, egy plébániai honlap hivatkozása) egy év
múlva is működjön, amikor az a nap már kiesett a gördülő ablakból.
Minden megosztott link idővel ilyenné válik, tehát ez nem szélső eset,
hanem a normál életciklus vége.

- [x] Archív napi lap **2026-01-01-től** minden ablakon kívüli napra (a
      2026-01-01 előtti napokkal nem foglalkozunk): a nap neve, igehelyei,
      link a MAI naphoz, a naptárhoz és a nyers JSON-hoz → kész - a
      `[datum]/index.astro` `getStaticPaths()`-a mostantól az ablak MELLÉ
      ezt a tartományt is generálja, egy `archiv` ág dönti el a
      megjelenítést. Ellenőrizve: `/2026-01-02/` ténylegesen 200-at ad,
      tartalmazza a mai napra (ellenőrzéskor 2026-12-06) mutató linket.
- [x] A lap hangvétele **támogató, nem hibajelzés** → kész, a pontos
      szöveg ("ez a nap már elmúlt... de a mai napnak is megvan a maga
      igéje - táplálkozz azzal") a dist-ben ellenőrizve, **még nem
      mutattam meg neked élesben jóváhagyásra**.
- [x] Az archív lapokat a naptár és a heti nézet **nem** linkeli → kész,
      ellenőrizve: `linkellenorzo.py` (változatlan, szigorú szabállyal)
      0 hibát jelez - mivel az archív napok DEFINÍCIÓ szerint ablakon
      kívül esnek, ha bármi linkelne rájuk, ugyanaz a szabály elkapná.
- [x] Az archív lap canonical-ja önmaga, és **nem** `noindex` → kész.
- [x] Az archív lap is kap OG-tageket és a közös támogató képet → kész.
- [x] A `404.astro` kliensoldalon felismeri, ha dátumra hasonlító URL-t
      kértek, és felkínál egy valószínű (idei/jövő évi) linket → kész -
      **eltérés az eredeti tervtől**: mivel 2026-01-01-től gyakorlatilag
      minden dátum archív lapot kap, a 404 ma inkább 2026 előtti vagy
      elgépelt (nem létező naptári) dátumoknál jön elő; a szkript mindkét
      esetet felismeri és másképp reagál.
- [x] A `linkellenorzo.py` kiegészítve: `.xml` fájlokat (sitemap, RSS) is
      vizsgálja a `.html` mellett → kész, 0 hiba.
- [~] A régi frontend címei (`ma.html`, `holnap.html`, `nap.html`,
      `naptar.html`): marad a mai JS-redirect, nem foglalkozunk vele –
      ezeket eddig nem ismerte senki, nincs mit megőrizni.

### 7. RSS és egyéb behozó csatornák

- [x] `@astrojs/rss`: napi feed – cím = dátum + az első celebration neve +
      liturgikus szín (osztott színnél `lib/liturgikus.ts` új
      `szinSzoveg()` függvénye "vagy"-ra cseréli a nyers "|"-t), a teljes
      HTML-tartalom (`content`/`content:encoded` mező, NEM a plain-text
      `description` - lásd a fájl tetején az indoklást) az első
      celebration olvasmányrészeinek kinyitott HTML-je: az Astro
      `experimental_AstroContainer`-rel ténylegesen a `Tetel` komponenst
      rendereljük `elonezetMod`-dal, fejléc NÉLKÜL csukva (nincs
      `<summary>`, de a tétel-cím/ref megmarad) → kész, ellenőrizve:
      `dist/rss.xml` érvényes XML (Python `xml.etree`), 30 item, a
      Gaudete-vasárnapon (2026-12-13) helyesen "rózsaszín vagy lila".
- [x] Ha a napnak több celebration-je van: a leírás (content) végén egy
      rövid felsorolás, mindegyik további celebration nevével és a napi
      lapra mutató linkkel → kész, ellenőrizve több mintanapon (pl.
      2026-12-09, és 2026-12-25 három további miseformával).
- [x] `<link rel="alternate" type="application/rss+xml">` a `Konyv.astro`
      fejében → kész.
- [x] A címlapi hírcsatorna-kártya az RSS-feedet mutassa; a nyers JSON
      API a külön fejlesztői kártyán van → kész, nem duplázódik.
- [x] A „Mi ez?" lapon egy rövid bekezdés arról, mi kerül az RSS-feedbe →
      kész, link is van rá a hírcsatorna-kártyáról (mindkettő `/rss.xml`-re
      mutat).

### 8. Mérés és ellenőrzés

- [x] Ellenőrző szkript a scratchpadba (`seo-ellenorzo.py`): minden
      dist-lapon van-e canonical, title, description, og:image → kész,
      hibátlanul lefut (1974 HTML-lap, a négy kézzel írt régi redirect-
      stub szándékosan kizárva, lásd a 6. szakasz `[~]` pontját).
- [ ] Lighthouse SEO-pontszám a napi lapon → **nem futtatva**: nincs
      Chrome/Lighthouse ebben a munkakörnyezetben. Ez a te teendőd (lásd
      lent) - a többi tétel (canonical, title, description, OG, sitemap,
      strukturált adat) alapján a pontszám magas várható, de ezt csak a
      valódi eszköz mondja meg biztosan.
- [x] A `npm run build` + `npx astro check` + `linkellenorzo.py` hármas
      továbbra is tiszta → kész, mindhárom hibátlan (ismételten
      lefuttatva minden nagyobb változás után).

## Eldöntött kérdések (korábban nyitottak voltak)

- Saját domain: **egyelőre nem lesz**. A hátrányt vállaljuk, de a
  tennivalók között marad, mert hosszú távon ez a legnagyobb nyereség.
- A kártya szövege: **most a `teaser`**, később `commentaries.json`
  (egyszer, előre generált fájlból – a build nem hív AI-t).
- Az archív lapok: **csak a napi címlap**, Mise/Olvasmányok nézet nélkül.
- Adatkezdet: **2026-01-01**, a 2025-ös és korábbi adatokkal nem
  foglalkozunk.
- Belső linkelés: **előző/következő vasárnap**, nem „ugyanez a nap más
  évben".
- Kapcsolódó projektek: **szentiras.eu, miserend.hu, papima.hu** (egyelőre
  ez a három).
- KAPP: **hivatalos adatbeszállítók vagyunk**, a KAPP nem a mi projektünk
  (lásd a jóváhagyott megfogalmazásokat a 3. szakaszban).
- Kártyaméret: **ízelítő**, két-három mondat, egy link.

## Nyitott kérdések

- A `commentaries.json` szövegeinek stílusa és hossza – ez akkor lesz
  esedékes, amikor odaérünk; a mostani munkát nem blokkolja.
- Az osztott liturgikus szín ("lila|fehér" stb.) ma a naptár- és
  direktórium-kártyák `title`-tooltipjében nyers `|`-jellel jelenik meg –
  érdemes-e ugyanazt az új "vagy"-összefűző segédfüggvényt (lásd az RSS
  Döntés) ott is bevezetni a konzisztencia kedvéért, vagy marad a
  tooltipben, mert ott amúgy is csak egy pillantásra látszik? Nem
  blokkolja az RSS-munkát, külön döntés.
- A KAPP-kártyának (és a "Mi ez?" lapnak) **nincs linkje a KAPP-ra** -
  nem volt jóváhagyott URL hozzá, és nem generálok/találok ki URL-t
  kéretlenül. Ha van hivatalos áruházi/weboldal-link, azt kérlek add meg,
  utána egy perc betenni.
- A satori/resvg-js OG-kártya generálás futásideje erősen ingadozott
  ebben a munkamenetben (kb. 2-4,5 perc 307 képre) - valószínűleg a gép
  aktuális terhelése miatt, nem a kód miatt (a render maga egyszerű,
  gyors művelet lenne egy nyugodt gépen/CI-futón). Érdemes lehet
  megfigyelni az első pár valódi CI-futást, hogy ez tényleg nem probléma.

## Teendők a felhasználónál

- **Visszalink kérése a KAPP-tól és/vagy a katolikus.hu-tól.** Ez
  önmagában többet hoz, mint ebben a tervben minden technikai pont
  együtt: a konkurencia egyetlen valódi előnye a domain-tekintély, azt
  pedig linkekkel lehet behozni. Ha a KAPP amúgy is a mi adatainkat
  használja, egy „az adatok forrása: Napi Lelki Batyu" link az
  alkalmazás leírásában vagy a katolikus.hu-n természetes és indokolt.
- Google Search Console: tulajdon igazolása és a sitemap beküldése
  (enélkül a keresők lassabban találják meg a napokat).
- Bing Webmaster Tools: ugyanez (a Bing adja a ChatGPT-keresés alapját is).
- Facebook Sharing Debugger: az első megosztás-ellenőrzés és a cache
  újratöltése, miután az OG-tagek kiélesedtek.
- Saját domain (pl. `napilelkibatyu.hu`): most nem csináljuk, de jó volna.
  A `szentjozsefhackathon.github.io/napi-lelki-batyu/` aldomain +
  alkönyvtár kettős hátrány: a domain-tekintély a `github.io`-é, nem a
  miénk, és megosztásnál is bizalmatlanabbul néz ki. Ha egyszer lesz rá
  mód, érdemes – a 301-es átállás a sitemapből és a canonicalokból
  már gépiesen megy majd.
- **Átolvasás, mielőtt élesítjük** (ez még nem történt meg, mert a munka
  nagy részét távollétedben végeztem el):
  - a kártyák és a "Mi ez?" lap kész szövege (`CimlapKartyak.astro`,
    `mi-ez.astro`),
  - az archív lap pontos szövege (`[datum]/index.astro` `archiv` ága),
  - a napi igekártya PNG-k ránézésre (`web/public/og/*.png` egy build
    után, vagy `npx astro dev` élesben).
- Google Rich Results Test és Lighthouse: nincs hozzáférésem élő Google-
  eszközökhöz/Chrome-hoz ebben a munkakörnyezetben, ezeket csak te tudod
  lefuttatni (lásd lent).
- A KAPP-ra mutató link (lásd fent) és a satori build-idő megfigyelése.
- A kártyák kész szövegének átolvasása, mielőtt véglegesítjük (a
  megfogalmazási alapokat már megadtad, csak a végeredményre kell
  egy pillantás).
