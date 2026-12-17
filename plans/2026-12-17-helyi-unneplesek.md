# Helyi ünneplések (RR-8)

> Állapot: 1. és 2. kör kész, átnézésre vár (nincs commitolva) · 2026-12-17

## Cél

Ami valahol másképp van, az **saját ünneplés** (`celebration`): saját ranggal,
saját Dicsőséggel és Hitvallással, saját olvasmányokkal és misével. Mindegyik
pontosan egy `local` részt kap, ami megmondja, kié. Ugyanígy működik az
egyházmegye, a székesegyház és később a szerzetesrend.

**Nem része:** a rendi naptárak letöltése, összehasonlítása, és a
`readings/ofm.json`, `readings/sj.json` feltöltése. Csak a helyüket készítjük elő.

## Mi van ma (2025-2027)

211 ünneplésen van `typeLocal`, 46 különböző, szabad szöveggel. Egy
szövegben több hely is állhat (Szent László, 2026-06-27: két
egyházmegye-csoport, két rang). Kettő nem is helyi (Kiskarácsony, Isteni
Irgalmasság).

**A breviar.sk kódjai**, a nyers adatból:

| `level` | Típus (`@Id`) | |
|---|---|---|
| 1-3 | főünnep (1) | általános |
| **4** | főünnep (1) | **helyi**, mind a 9 (ezeket mi pótoljuk vasárnapra) |
| 5, 7 | ünnep (2) | általános |
| **8** | ünnep (2) | **helyi**, mind a 62 |
| 10 | emléknap (3) | általános |
| **11** | emléknap (3) | **helyi**, 21-ből 19-nek szövege is van |
| 12 | tetszés szerinti emléknap (4) | általános és helyi is |
| 13 | féria (0) | köznap |

Vagyis a helyi rangnak már van száma, nem kell új típust kitalálni.

## Döntések (javaslat)

- **Egy helyi eltérés = egy ünneplés.** A rang a meglévő `level` és
  `celebrationType` mezőben van, a breviar skálája szerint: helyi főünnep 4,
  helyi ünnep 8, helyi emléknap 11. A `local`-ban ezért **nincs külön
  `type`**, különben kétszer tárolnánk, és eltérhetne.

  ```json
  { "name": "Szent Mór püspök", "level": "4", "celebrationType": "főünnep",
    "gloria": "Dicsőség", "credo": "Hitvallás", "parts": [ … ],
    "local": { "scope": "terület", "id": null, "who": "Pécsi Egyházmegye",
               "note": "az egyházmegye társvédőszentje" } }
  ```

  `scope`: `terület` | `templom` | `közösség`. Az általános ünneplésen
  `"local": null`. Az `id` csak rendnél kell (`ofm`, `sj`), ez a fájlnév is.
- **„Elmarad" = helyi köznap.** Ha a ferenceseknél elmarad egy ünnep, az ő
  ünneplésük aznap a köznap (`level` 13), annak olvasmányaival. Nem kell
  külön eset, és rögtön megvan, mit kell helyette venni.
- **Olvasmányok és mise:** a helyi ünneplés olvasmány-kulcsa az ünneplés
  saját `readingsId`-je (a breviar `LiturgicalReadingsId`-ja. A raw adatban
  `25.10.` alakú, nálunk `10-25`; az átalakítás a `reading_processor.py`-ban
  történik. **Nem minden helyinek van saját kulcsa:** Szent Mór, Szent László,
  Szent Márton helyi szövege az általános ünneplés elemében van, a kulcs a napé.
  Vác székesegyházi felszentelése is a nap kulcsát kapta (`18.8.`), ahogy Eudes
  Szent János és Szent Ilona is. Lásd Nyitott kérdések. Ezt először a rendi fájlban keressük (`readings/ofm.json`),
  és ha ott nincs, a meglévő fájlokban. A rangból adódik a többi: 4-es és 8-as szinten csak saját
  olvasmány, 11-12-esen a köznapi is választható.
- **Több egyházmegye, azonos tartalom = egy közös ünneplés**, közös `who`-val
  és egy linkkel (Szent Márton: öt hely), hogy ugyanaz az olvasmánysor ne
  kerüljön be ötször. A rendeknél mindig külön.
- **A csak szlovákiai bejegyzések is látszanak.**
- **A székesegyház felszentelése két ünneplés**: az egyházmegyében ünnep (8),
  a székesegyházban főünnep (4).
- **Ha a helyi változat semmiben nem tér el**, nem készül (pl.
  Nagyboldogasszony Győrben: úgyis főünnep).
- **A helyiek a lista végén állnak**, a `celebration[0]` mindig általános.
  Ettől függ a GY/V, az előeste, az RSS és a megosztási kép.
- **A forrásszövegek megfeleltetése: `readings/helyi_unnepek.json`**, kézzel
  (szöveg → helyi ünneplések). Szövegelemzés helyett azért, mert csak 46 van,
  következetlenek, és van köztük hibás is (Cirill és Metód zárójele; a
  2027-05-17-i „Szatmári" rossz ünnepen). Ismeretlen szövegnél a generátor
  figyelmeztet.
- **A `typeLocal` megmarad** változatlanul az általános ünneplésen.
- **A helyi ünneplés `parts` listája egy `info` résszel kezdődik**, hogy
  az is megtudja, kié az ünneplés, aki a `local` mezőt nem ismeri (KAPP):

  ```json
  { "short_title": "info", "title": "Helyi ünneplés",
    "text": "Pécsi Egyházmegye: Szent Mór püspök, az egyházmegye társvédőszentje; főünnep." }
  ```

  A szöveg képlete: `{hely}: {ünneplés neve}, {rubrika}; {rang}.` A
  **szent neve** az ünneplés nevéből jön (a generátor ismeri), a
  `readings/helyi_unnepek.json` `note` mezője csak a rubrikát tartalmazza. Így
  a név egy helyen van, és nem kell kétszer karbantartani.

  Az `info` típus már létezik, új nem kell. A generátor írja a `local`-ból és
  a rangból, kézzel sehol nem tároljuk. A feldolgozás **végén** kerül be, hogy
  az olvasmánykeresést ne zavarja; ha van `parts2`, annak az elejére is. A
  `local` mező marad, a mi lapunk abból dolgozik (név, slug, sorrend).

### Amire vigyázni kell

- **KAPP:** több elem lesz a `celebration` listában, gyakran ugyanazzal a
  névvel. Aki minden elemet kilistáz, annál kétszer látszik Szent Mór, de
  megnyitva az `info` rész elmondja, miért. A KAPP az `info` részt kiírja
  (a felhasználó ellenőrizte, 2026-12-17).
- **Csak `info` rész:** ha egy helyi ünnepléshez nincs olvasmányunk, a
  `csakInfoReszek` miatt a „nincs nálunk" üzenet helyett csak a hely neve
  jelenne meg. A helyi `info`-t ott nem szabad beleszámolni.
- **Megosztott linkek:** ahol ma egy ünneplés van, ott a cím
  `/2026-11-11/olvasmanyok/`. Ha a helyi is számítana, ebből választólap
  lenne. Ezért a slug csak az általános ünnepléseket számolja, a helyi külön
  nevet kap: név + rang, pl.
  `…/olvasmanyok/tours-i-szent-marton-puspok-helyi-founnep/`. A hely neve
  **nem** kerül bele, mert egy ünneplés több helyé is lehet (Szent Márton:
  öt), és a link a felsorolás bővülésekor is élő marad. Rendnél az `id` a
  végződés: `…-ofm`. Ha két helyi ünneplés neve és rangja is egyezik, de a
  tartalma nem, az első hely neve is bekerül.
- **Hitvallás:** a `credo_processor` a 4-es szintet ma nem ismeri, csak a
  `typeLocal` szövegéből következtet („a székesegyházban van, azon kívül
  nincs"). Az önálló helyi főünnepnél egyszerűen „Hitvallás" lesz.

### Megjelenés

- **Kártya:** az általánosak után, „vagy" nélkül, mert nem szabadon
  választható: „Pécsi Egyházmegye: Szent Mór püspök – FŐÜNNEP", alatta
  az olvasmányok és a Dicsőség/Hitvallás, ahogy a többinél.
- **Naptár:** egy rövid sor: „Pécsi Egyházmegye: Szent Mór püspök · FÜ".
- **Napi lap, Olvasmányok, Mise:** a helyi a többi után, a hely nevével a
  címben. A napi lapon csak akkor ismétlődik az olvasmány, ha eltér.

## Checklist

### 1. kör: adat

- [x] `readings/helyi_unnepek.json` a 46 szöveggel (+ `rang` mező) → a
      2025-27-es generálás csak a 2 várt figyelmeztetést adja (2027-05-17,
      Szatmár). Nem próbáltam ki külön egy kivett szövegre, de az ismeretlen
      szövegre figyelmeztetést a doctest fedi.
- [x] Helyi ünneplések létrehozása a generátorban (`applyLocalCelebrations`,
      `localVariants`, `makeLocalCelebration`), az olvasmánykeresés **előtt**
      → T1 (doctest) és T2 (hét mintanap) rendben.
- [ ] „Elmarad" eset (helyi köznap, `level` 13): nincs még mit tesztelni, mert
      nincs rendi fájl; a rendi naptárak letöltésével együtt készül.
- [~] Saját rendi fájl használata (T3) — kimaradt: az (a) döntés szerint a
      helyi ünneplés a nap olvasmány-kulcsát használja, a rendi fájl akkor
      kell, ha egy rendnek saját olvasmány kell.
- [x] `info` rész a helyi ünneplések elején → T4 rendben (68 helyi ünneplés).
- [x] Séma, `API.md`, szabályok a `validate_igenaptar.py`-ban → T4 rendben.
- [x] Az általános ünneplések változatlanok → T5 rendben (1095 nap), egyetlen
      szándékos eltéréssel: 6 nyers helyi főünnep Hitvallása „Hitvallás van"
      lett.

### 2. kör: megjelenítés

- [x] Slug, kártya, naptár, napi/Olvasmányok/Mise lap → T6 (1424 régi cím
      mind él), T7 (`check` 0 hiba, build 1968 oldal) rendben.
- [~] T8 szemre: a kártya és a helyi Olvasmányok lap telefonos szélességben
      megnézve; **hiányzik:** asztali szélesség, nyomtatás, a Mise lap és a
      naptár képernyőképe (a naptár sora csak a legenerált HTML-ben ellenőrizve).
- [x] „Mi ez?" lap: a mondat átírva.
- [ ] Todolist: RR-8 a 4. szakaszba; a helyi előeste („Este a váci
      székesegyházban már a másnapról") és a rendi naptárak külön tételként.

## Menet közbeni döntések (átnézésre)

- **A rang a mapping fájlban van** (`rang`: 4/8/11/12 vagy null), nem a
  nyers adatból: a szövegből nem olvasható ki biztosan (Vác: főünnep a
  szövegben, 8-as szint).
- **Két eset:** ha a nyers elem szintje már 4/8/11 (vagy 12 és `rang` null), az
  elem maga a helyi ünneplés, csak a `local` kerül rá. Különben másolat készül
  a mapping rangjával, de **csak ha a típusa eltér** az általánosétól
  (Péter-Pál Pécsben nem kap külön elemet).
- **Rang nélküli szöveg általános elemen = figyelmeztetés**, nem készül
  semmi (ez a 2027-05-17-i Szatmár-eset).
- **A másolat `typeLocal`-ja üres**, a leírás a `local` mezőben van; így a
  Hitvallás nem a breviar szabad szövegéből következik. A helyi főünnep
  (4-es szint) Hitvallása „Hitvallás van" (`credo_processor.py`).
- **A `note` kimarad, ha csak a rangot ismételné** (pl. „emléknap").
- **Az `info` rész címe „Helyi ünneplés"**, a szövege: `{hely}: {név}, {rubrika};
  {rang}.` Nincs ragozás („-ben"), mert a helynevek ragozását nem lehet
  megbízhatóan gépileg megoldani.
- **Székesegyházi bejegyzéseknél a hely az ünneplés nevének elejéről jön**
  (`@nev_elotag`), a `note` ott üres.
- **A csak „felszentelt templomokban" érvényes szöveg** a „felszentelt
  templomok" nevet kapta.
- **Weblap:** a betöltő kettéosztja a napot (`celebration` = általános,
  `helyi`), így minden mai oldal változatlan. A helyi ünneplés slugja a név,
  de ha egy általánossal azonos nevű (másolat), `-helyi-{rang}` kerül
  mögé. A hely neve nincs a linkben. Ahol korábban két ünneplés volt (az
  általános és egy nyers helyi elem), ott az általánosnak a régi, névvel
  képzett címe is megmarad (alias).
- **Ahol két helyi ünneplés neve és rangja is azonos, de a tartalma nem**
  (a tervben a hely nevét kért volna), egyelőre `-2` sorszám kerül a végére.

## Tesztterv

Új eszköz nincs: doctest, a validátor, egyszeri szkriptek a scratchpadben,
build és képernyőkép. **Kiindulás:** a munka előtt elmentjük a mostani
`napi_batyuk/` másolatát és a mostani build oldallistáját; T5 és T6 ehhez mér.

### 1. kör

**T1. Egységtesztek** (doctest, mint a `note_processor.py`-ban). Elvárt:

| Bemenet | Eredmény |
|---|---|
| egy hely, egy rang | 1 helyi ünneplés |
| öt hely, azonos rang (Szent Márton) | 1 ünneplés, a `who` mind az ötöt felsorolja |
| két rang egy szövegben (Szent László) | 2 ünneplés |
| rend | `scope: közösség`, kitöltött `id` |
| „elmarad" | köznap, `level` 13 |
| nem helyi szöveg (Kiskarácsony) | semmi |
| ismeretlen szöveg | semmi, és figyelmeztetés |

**T2. Mintanapok** a generált adatban:

| Nap | Elvárt |
|---|---|
| 2025-10-25 Szent Mór | általános 10-es Dicsőség nélkül; pécsi 4-es Dicsőséggel és Hitvallással |
| 2026-06-27 Szent László | általános + helyi 4-es és 12-es |
| 2026-08-18 Vác | egyházmegye 8-as, székesegyház 4-es |
| 2026-10-04 Assisi Szent Ferenc | vasárnap az első; a ferences `közösség`, `ofm` |
| 2026-11-11 Szent Márton | általános 10-es + egyetlen helyi 4-es |
| 2027-05-17 | nincs helyi |

**T3. Rendi fájl:** doctest, kitalált renddel (`proba`) és a tesztben megadott
adattal. **A `readings/` mappába nem ír és onnan nem töröl**, így az igazi
`ofm.json` és `sj.json` mellett is ugyanígy fut. Ehhez a kereső függvény a
betöltött adatot és a mappát paraméterként kapja. Elvárt:

| Helyzet | Honnan olvas |
|---|---|
| a rend fájljában megvan az ünnep | a rend fájljából |
| a fájl megvan, de ez az ünnep nincs benne | az általánosból |
| nincs ilyen fájl (üres ideiglenes mappa) | az általánosból, hiba nélkül |
| általános ünneplés, miközben a rendnek is van ilyen napja | az általánosból |

**T4. Validátor:** új, állandó szabályok minden napra: az első ünneplés
`local`-ja null; helyi után nincs általános; a helyinél a `scope` a három
érték egyike, a `who` nem üres, a `parts[0]` `info`. Elvárt: a teljes adaton
sikeres; szabályonként egy elrontott másolaton hibát ad.

**T5. Nem romlott el semmi:** a helyiek elhagyása után mind az 1095 nap azonos
a kiindulással, leszámítva az új `"local": null` mezőt. Ismert kivétel: a ma
is külön elemként pótolt vasárnapi helyi főünnepek (level 4), ezek `local`-t
kapnak.

### 2. kör

**T6. Linkek:** minden mai cím él a build után is. Figyelni: a vasárnapi helyi
főünnepek napjain **ma két ünneplés van**, ezért ott az általánosnak is nevesített
a linkje. Ha utána csak egy általános számít, ez megszűnne; ezeken a napokon a
régi címről átirányítás kell.

**T7. Build:** `npm run check` 0 hiba, a teljes build lefut.

**T8. Szemre**, számítógépes és telefonos szélességben, plusz nyomtatva:
T2 ablakba eső napjai a kártyán, a naptárban, a napi, Olvasmányok és Mise lapon.
Nézendő: látszik-e, kié; nincs „vagy" a helyi előtt; öt helynél is elfér; egy
helyi nélküli nap ugyanolyan, mint eddig. Az ablakon kívüli napokhoz
`BATYU_MA`.

### Kézzel, a felhasználónál

A 46 soros megfeleltetés átolvasása: ezt a fenti tesztek nem fogják meg.

## Döntések (olvasmány-kulcs)

- **A helyi ünneplés a nap olvasmány-kulcsát használja** (a `readingsId`-t
  a nap általános ünneplésétől örökli). Ha egy helyinek később saját
  olvasmány kell, arra külön megoldást csinálunk (pl. `readings/helyi.json`).
  Vácnál a székesegyházi felszentelésre a `reading_processor.py`
  `SzekesegyhazFelszentelése` kulcsát kell követni; ez a meglévő kód.

## Nyitott kérdések

- **Muraszombati szöveg:** a nyers szöveg zárójele hibás, és a „szlovákiai
  egyházmegyékben" rész rangot nem mond, ezért csak a Muraszombati rész
  szerepel a mappingben. Kell-e a szlovákiai rész is, és milyen rangon?

## Átnézendő (a felhasználónak)

- [ ] A 9 menet közbeni döntés (lásd fent), különösen: a rang a mappingben van;
      a Hitvallás szövegváltozása 6 nyers helyi főünnepnél (pl. 2025-01-25,
      Szabadka); az `info` szöveg ragozás nélküli alakja.
- [ ] A `readings/helyi_unnepek.json` egyházmegye-nevei. Ezeket nem a
      szövegek adták, hanem a kiegészítésem: Kismartoni, Munkácsi, Pozsonyi,
      Temesvári, Nagybecskereki, Váci, Gyulafehérvári, Székesfehérvári,
      Egri, Besztercebányai, Kalocsa-Kecskeméti Egyházmegye/Főegyházmegye.
- [ ] A Szatmár (2027-05-17) eset: az „Egyház Anyja" és a votív mise rossz
      napon áll a nyers adatban; a generátor figyelmeztet és kihagyja.
- [ ] A 6 nyers helyi főünnep új Hitvallás-szövege.
- [ ] A két különleges szöveg: „csak a felszentelt templomokban" (nincs
      konkrét név) és a Muraszombati (lásd Nyitott kérdések).

## Még megcsinálandó

- [ ] **T8 befejezése:** asztali szélesség, nyomtatás, Mise lap és naptár
      képernyőképe; helyi nap 5 hellyel (2026-11-11 Szent Márton) és két
      helyivel (2027-06-27 Szent László).
- [ ] **Todolist:** RR-8 a 4. szakaszba; külön tételként a helyi előeste
      („Este a váci székesegyházban már a másnapról") és a rendi naptárak.
- [ ] **„Elmarad" eset** (helyi köznap, `level` 13): a rendi naptárak
      letöltésekor, a rendi fájlokkal együtt.
- [ ] **Rendi fájlok** (`readings/ofm.json`, `readings/sj.json`): ha egy
      rendnek saját olvasmány kell (T3 a doctestben, ahogy a tervben áll).
- [ ] **Azonos nevű és rangú, de eltérő helyi ünneplés:** a hely neve a
      sorszám helyett (ma `-2` a link végén).
- [ ] **Hiányzó helyi `info` esetek a weblapon:** ha egy helyi ünnepléshez
      nincs olvasmány, a `csakInfoReszek` miatt csak az `info` jelenne meg;
      ma nincs ilyen nap, de a validátor nem figyeli.
- [ ] **Doctesten kívüli hibák:** a `data_transformer.py` korábbi hat hibás
      doctestje (`dayOfPenance`, `transformCelebration`, `yearIorII`) nem ennek
      a tervnek a része, de érdemes külön javítani.
- [ ] **Commit:** két részben (adat és generátor, weblap), ha jóváhagytad.

## Teendők a felhasználónál

- A 46 soros megfeleltetés átnézése, különösen a `rang` mezőké.
- Szólni a KAPP-nak a `local` mezőről (nem sürgős, az `info` rész náluk is
  látszik).
