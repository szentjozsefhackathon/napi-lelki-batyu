# Helyi ünneplések (RR-8)

> Állapot: terv, minden kérdés eldöntve, indításra vár · 2026-12-17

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
- **Olvasmányok és mise:** a helyi ünneplés először a saját fájljában keres
  (`readings/<id>.json`, a `szentek.json` formátumában), és ha ott nincs, az
  általánosban. A rangból adódik a többi: 4-es és 8-as szinten csak saját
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
  { "short_title": "info", "title": "Pécsi Egyházmegye",
    "teaser": "A Pécsi Egyházmegyében főünnep.",
    "text": "A Pécsi Egyházmegyében főünnep: az egyházmegye társvédőszentje." }
  ```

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

- [ ] `readings/helyi_unnepek.json` a 46 szöveggel → kész, ha a 2025-27-es
      generálás nem figyelmeztet, egy szándékosan kivett szövegre viszont igen.
- [ ] Helyi ünneplések létrehozása a generátorban, az olvasmánykeresés
      **előtt**; az `addLocalSolemnities` vasárnapi pótlása is ide tartozik →
      kész, ha T1 és T2 rendben.
- [ ] Saját fájl használata → kész, ha T3 rendben.
- [ ] `info` rész a helyi ünneplések elején → kész, ha T4 rendben.
- [ ] Séma, `API.md`, szabályok a `validate_igenaptar.py`-ban → kész, ha T4
      rendben.
- [ ] Az általános ünneplések változatlanok → kész, ha T5 rendben.

### 2. kör: megjelenítés

- [ ] Slug, kártya, naptár, napi/Olvasmányok/Mise lap → kész, ha T6, T7 és
      T8 rendben.
- [ ] „Mi ez?" lap: a „helyi ünnepeket egyelőre nem jelöljük külön" mondat
      átírása.
- [ ] Todolist: RR-8 a 4. szakaszba; a helyi előeste („Este a váci
      székesegyházban már a másnapról") és a rendi naptárak külön tételként.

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

## Nyitott kérdések

Nincs.

## Teendők a felhasználónál

- A 46 soros megfeleltetés átnézése.
- Szólni a KAPP-nak a `local` mezőről (nem sürgős, az `info` rész náluk is
  látszik).
