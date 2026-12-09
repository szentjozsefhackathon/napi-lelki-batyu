# Ismétlődő szövegek hivatkozássá alakítása (T-5) - először az egyetemes könyörgések

> Állapot: az egyetemes könyörgések része KÉSZ · 2026-12-10 (a
> prefáció-kiterjesztés külön, nyitva maradt)

## Cél

A `readings/*.json`-ban az egyetemes könyörgések **szó szerint ismétlődnek**:
519 tételből mindössze 46 különböző. A közös (katalógusbeli) szövegek egyetlen
helyre, egy új `readings/egyetemes_konyorgesek.json`-ba kerülnek, az eredeti
helyeken pedig csak egy **hivatkozás** marad. A generátor a betöltéskor
feloldja a hivatkozásokat, így a kimenet (és vele az API, a KAPP) változatlan.

A megoldás úgy épül fel, hogy **ugyanazzal a mechanizmussal a prefációkra is
rá lehessen húzni** (162 tétel, 56 különböző szöveg) - lásd a "Kiterjesztés
prefációra" szakaszt, ami egy fontos különbséget is rögzít.

Kész, ha: a `generate.py` újrafuttatása után a `napi_batyuk/` és a `static/`
kimenet **csak a külön jóváhagyott napokon** változik (ahol a bővebb szöveg
lett a kanonikus, illetve ahol többes számú megfogalmazás kellett) - minden
más napon bitre azonos, miközben a `readings/` forrásban a közös
könyörgés-szövegek egy helyen állnak.

## Amit a felmérés mutat

| | |
|---|---|
| egyetemes könyörgés objektum összesen | **519** |
| ebből `title`-lel (közös katalógusból való) | **316** |
| ebből `title` nélkül (ünnepre írt, egyedi) | **203** |
| különböző `title` | **45** (+ az üres) |
| mezők (mindegyiken) | `short_title`, `title`, `intro`, `prayers`, `outro` |

Fájlonként: `szentek.json` 333, `vasB/vasC.json` 61-61, `vasA.json` 57,
`olvasmanyok.json` 7.

A legnagyobb nyertesek: `32. A PÁPÁKRÓL VAGY LELKIPÁSZTOROKRÓL` **85×**,
`31. A VÉRTANÚKRÓL` **56×**, `33. AZ EGYHÁZTANÍTÓKRÓL` **34×**,
`36. A SZENT FÉRFIAKRÓL` 27×, `35. A SZÜZEKRŐL` 23×.

### A 9 cím, ahol a tartalom nem egységes

36 címnél minden előfordulás **bitre azonos**. 9 címnél viszont több változat
van - a különbségek három csoportba esnek:

1. **Elírás-szintű zaj** (a legtöbb): vessző helyett pont, hiányzó ékezet
   (`a`→`á`), beszúrt lágy kötőjel (`\xad`), egy plusz `z` betű. Ezek nem
   valódi változatok, hanem a forrás hibái.
2. **Behelyettesített név**: `Szent N.` → `Szent Bernadett`,
   `(N.)` → `Márk evangélista`, egy helyen `N. páp` törölve.
3. **Valódi tartalmi eltérés**: néhány változatban eggyel **több fohász** van
   (pl. „6. Add, hogy imádsággal és jótékonysággal...").

Becsült arány: a címmel rendelkező 316 tételből kb. **287 pontosan egyezik** a
saját címe többségi változatával, kb. **29 tér el** valamelyik fenti okból.

### Az „N." NÉGY különböző dolgot jelöl - vigyázni kell vele

A felhasználó figyelmeztetése jogos; a kontextusok megszámolva:

| jelentés | előfordulás | példa |
|---|---|---|
| **az elhunyt** neve | 85 + 56 + 34 + 27 + 23 | „öleld szent Szívedre **N.**-t", „fogadd be (**N.** testvérünket)" |
| **a pápa** neve | 84 + 13 + 3 + 2 + 2 | „**N.** pápánk az apostoli…", „Szentatyánk, **N.** pápa" |
| **a megyéspüspök** neve | 13 | „**N.** főpásztorunkat" |
| **az ünnepelt szent** neve | 16 + 12 + 10 + 7 + 3 | „Szent **N.** szüzet", „**N.** híved", „(Szent **N.** érdemeiért" |

Ezért **tilos** egyetlen `nev` mezővel az összes `N.`-t lecserélni: az
behelyettesítené a pápa és az elhunyt helyét is a szent nevével.

**A megoldás (a felhasználó ötlete): tipizált helyőrzők.** A katalógusban
minden `N.` a jelentése szerinti, szögletes zárójeles helyőrzővé válik -
`[pápa]`, `[püspök]`, `[elhunyt]`, `[szent]` -, és a generálás tölti ki őket
azzal, amit tudunk; amit nem tudunk, az **piros `N.`**-ként jelenik meg (a
liturgikus könyvek rubrika-logikája szerint: amit a celebráns mond ki).

Ez azért működik jól, mert a dedup UTÁN már csak **46 szöveget** kell
osztályozni, nem 519-et - tehát a besorolás tételesen, kézzel átnézhető, nem
vak regex-munka. A fenti táblázat 25 leggyakoribb kontextusa mellett további
~26 ritkább is van, ezeket a migrációkor egyenként kell eldönteni.

## Döntések

- **A hivatkozás mezőneve: `sharedRef`** (a felhasználó döntése), értéke a
  katalógusbeli cím (pl. `"33. AZ EGYHÁZTANÍTÓKRÓL"`). - Nem `ref`, mert az
  bibliai hely; precedens a `responseRef` (`<dolog>Ref` minta). Kulcs
  angolul, érték magyarul - ez a ház szokása (`celebrationType: "főünnep"`).

- **A hivatkozó tételben `short_title` + `sharedRef` marad, más semmi** - a
  felhasználó kérése szerint. Kivétel: ha egy napon a közös szöveget mégis
  kiegészíti/felülírja valami (pl. `cause`), az ott marad - lásd az
  ütközés-szabályt lent.

- **A feloldás BETÖLTÉSKOR történik** (`lib/data_loader.py`), nem a parts-
  feldolgozó láncban. - Így a pipeline többi lépése (`clearYearIorII`,
  `flatten_prayer_of_the_faithful`, a szépítő formázás) **változatlan marad**,
  és nem kell a beágyazott `parts`/listák rekurzióját újra megírni. A
  `flatten_prayer_of_the_faithful` (ez a „széppé formázó" lépés) így mindig
  kész, feloldott blokkot kap - pontosan a kért sorrendben.

- **Az új fájl NEM kerül a `katolikus_data` kulcsterébe.** - A
  `data_loader.loadKatolikusData()` forrás-listája kézzel felsorolt
  (`["vasA", "vasB", "vasC", "olvasmanyok", "szentek", "custom"]`), tehát az
  `egyetemes_konyorgesek.json` nem szivárog be véletlenül a dátum/kód szerinti
  kulcsok közé - külön töltjük be, és csak a feloldáshoz használjuk.

- **A fájl szerkezete: egy nagy lista** (a felhasználó kérése szerint), elemei
  `{title, intro, prayers, outro}`. - A lista megőrzi a katalógus 1-37-es
  sorrendjét, ami embernek olvasva sokat számít; a betöltő ebből épít
  `cím → blokk` szótárat a kereséshez.

- **Kanonikus változat = a legtöbbször előforduló** - kivéve, ha a különbség
  csak az, hogy az egyik változatban **több fohász** van: ekkor a felhasználó
  döntése szerint a **bővebb** változat a kanonikus, és a rövidebbek is azt
  kapják meg (vagyis a hiányzó fohász bekerül hozzájuk is). Ahol csak elírás
  a különbség (vessző/ékezet/lágy kötőjel), ott a többségi alak a helyes
  (81 : 1, 53 : 1, 26 : 1 arányok).

- **A ~29 eltérő tétel nem automatikusan dől el**: a migrációs szkript előbb
  **riportot ad** róluk (mi az eltérés), a besorolás (elírás / bővebb /
  valódi külön szöveg) emberi szemmel megy, és csak utána fut a csere. -
  Mivel a „bővebb lesz a kanonikus" szabály szándékosan MEGVÁLTOZTATJA pár
  nap kimenetét, ezeket külön kell látni és jóváhagyni (lásd a kétfázisú
  ellenőrzést a Checklistben).

- **Az `N.` helyén tipizált helyőrző áll a katalógusban, KAPCSOS
  zárójellel**: `{pápa}`, `{püspök}`, `{elhunyt}`, `{szent}` (a felhasználó
  döntése). - A kapcsos zárójel azért jobb a szögletesnél, mert a szövegekben
  **már most is van szögletes zárójeles betoldás** (pl. „N. testvérünkkel
  [nővérünkkel]"), amit érintetlenül kell hagyni. A feloldó ettől
  függetlenül **csak a négy elfogadott nevet** ismeri fel; bármilyen más
  kapcsos zárójeles tartalom változatlanul marad, és hibát jelez az
  `error_handler`-be (elgépelt helyőrző ne tűnjön el némán).

- **A kitöltés kétfázisú, hogy a migráció ellenőrizhető maradjon:**
  - **1. fázis (ez a terv)**: a feloldó minden helyőrzőt sima `N.`-re ír
    vissza → a generált kimenet **bitre azonos** marad, tehát a dedup
    helyessége egy `git diff`-fel bizonyítható.
  - **2. fázis (külön)**: a helyőrzők tényleges kitöltése, illetve ahol nem
    tudjuk, **piros `N.`** megjelenítése. Ez szándékosan MEGVÁLTOZTATJA a
    kimenetet (és a KAPP-ot is érinti), ezért nem keveredhet a migrációval.

- **Mit tudunk majd egyáltalán kitölteni (2. fázis, előzetes becslés):**
  `[elhunyt]` és `[püspök]` sosem - az elhunyt neve ismeretlen, a
  főpásztor pedig egyházmegye-függő (vö. `RR-8`). `[pápa]` elvileg
  kitölthető, de dátumfüggő (a régebbi napokra a korábbi pápa a helyes),
  ezért külön döntést kér. `[szent]` a legígéretesebb: az ünnepelt szent
  neve a `celebration.name`-ből jön, de a ragozás („Szent Angélát" /
  „Szent Angéla érdemeiért") magyarul nem triviális - ezt a 2. fázis
  tervében kell kibontani.

- **Munkamód: a generátor MINDIG a meglévő breviar-cache-sel fusson**, azaz
  `--allow-stale-breviar-raw` flaggel. - Enélkül, ha a `breviarData_*.json`
  24 óránál régebbi (és a `breviarRaw_*.xml` is az - most épp dec. 4-i), a
  `generate.py` leáll és kézi letöltést kér a breviar.sk-ról. Ehhez a
  munkához viszont a liturgikus naptár **változatlan** adata kell, nem friss:
  csak a `readings/` forrásformátumot alakítjuk át. *(Következmény: ez a
  parancs nem illeszkedik a jelenlegi allowlist-mintára, érdemes felvenni.)*

- **A `propria` címke változatlanul a címből származik**
  (`_egyetemes_konyorges_propria`) - a feloldás után a blokkban ott a `title`,
  tehát ez a lépés érintetlen marad.

## Többes számú ünnepeltek - „b" változatok kellenek

A felhasználó kérésére megnéztem: a közös katalógusra hivatkozó **307**
tételből **33** olyan nap, amelyik ténylegesen **több szentet** ünnepel
(„és társai", „vértanúk", „püspökök", „hét szent"). A közös szövegek viszont
egyes számban szólnak: „Szent {szent} szüzet", „Szent {szent} érdemeiért".

Ebből **5 közös szöveg szorul többes számú átfogalmazásra**, 28 napot érintve:

| közös szöveg | többes számú nap |
|---|---|
| `31. A VÉRTANÚKRÓL` | **17** (pl. Miki Szent Pál és társai, Szent Kozma és Damján) |
| `32. A PÁPÁKRÓL VAGY LELKIPÁSZTOROKRÓL` | **6** (pl. Szent Cirill és Metód, Szent Timóteus és Titusz) |
| `36. A SZENT FÉRFIAKRÓL` | **2** (Szervita rend hét alapítója, Szent Zoerárd-András és Benedek) |
| `30. AZ APOSTOLOKRÓL` | **2** (Szent Fülöp és Jakab, Szent Simon és Júdás) |
| `33. AZ EGYHÁZTANÍTÓKRÓL` | **1** |

A maradék 5 többes számú nap (`8. SZENT PÉTER ÉS SZENT PÁL`,
`29. AZ ANGYALOKRÓL`, `20. MINDENSZENTEK` ×2, `26. AZ APRÓSZENTEKRŐL`) már
**eleve többes számra írt saját szöveget** használ - ott nincs teendő.

**Döntés**: a többes számú átfogalmazás a katalógusban önálló tételként, a
sorszám `b` utótagjával jelenik meg - pl. `31b. A VÉRTANÚKRÓL` -, és az
érintett napok `sharedRef`-je erre mutat. - Így a kétféle megfogalmazás
egymás mellett, láthatóan áll, nem kell futásidőben magyar nyelvtant
ragozni (ami a `{szent}` kitöltésnél amúgy is a 2. fázis nehéz kérdése).

**Figyelem**: a `30. AZ APOSTOLOKRÓL` szövege már ma is tartalmaz egy ad-hoc
kettős alakot: „Szent N. (és N.) és a többi apostol" - a zárójeles második
`N.` pont ezt a hiányt pótolta eddig. A `b`-változat elkészítésekor ezt
érdemes rendesen megfogalmazni, és a zárójeles toldalékot elhagyni.

**Utólagos eredmény** (a felhasználó döntése a kivitelezés közben): a fenti
5 jelöltből végül csak a `32.`-nél (A PÁPÁKRÓL VAGY LELKIPÁSZTOROKRÓL) volt
valódi, a szövegben ténylegesen megjelenő eltérés (a „{pápa} pápánk...
kövesse" sor egyes/többes száma) - ez lett `32b.`. A `31.`/`33.`/`36.`
szövegében a felhasználó átnézve nem talált olyat, ami több szent esetén
másként kellene, ezek maradtak. A `30.`-nál a fenti ad-hoc zárójeles alakot
nem egy `b`-változat, hanem magának a `30.`-nak az egyszerűsítése oldotta
meg (lásd a Checklistet) - a zárójeles „(és N.)" rész törölve, egyetlen
`{szent}` helyőrző maradt, ami a 2. fázisban egy vagy több nevet is
hordozhat majd.

A felmérés egy fontos különbséget mutat: a **prefáció-tételeknek nincs
`title` mezőjük**, csak `short_title` + `text` (162 tétel, 56 különböző
szöveg; a leggyakoribb 27×: „Évközi I-VIII. prefáció, Misekönyv 447-454.
oldal"). Tehát ott **nincs kész természetes kulcs**, azt kézzel kell majd
kitalálni (pl. `"Évközi I-VIII."`).

Ezért a mechanizmus nem feltételezheti, hogy a kulcs a `title`:

- **Nyilvántartás**: `short_title` → fájlnév, pl.
  `{"egyetemes könyörgések": "egyetemes_konyorgesek.json", "prefáció": "prefaciok.json"}`.
- **A betöltő** ebből épít egy `{short_title: {kulcs: blokk}}` szótárat.
- **A feloldó** egyetlen szabályt ismer: ha egy part-ban van `sharedRef`, keresd
  ki a saját `short_title`-jéhez tartozó tárból, és told bele a blokk mezőit.
- A prefációnál így majd csak (a) a `prefaciok.json` elkészítése és (b) a
  nyilvántartás egy sora kell, kódmódosítás nélkül.

- **Ütközés-szabály**: ha egy mező a hivatkozó tételben IS szerepel, a **helyi
  érték nyer** - így egy adott napon felül lehet írni a közös szöveg egy
  részét anélkül, hogy a hivatkozás elveszne.

## Checklist

- [x] **Migrációs szkript a repó gyökerében** (`migracio_sharedref.py`), a
      `readings_cleaner.py` mintájára. Végigmegy a `readings/*.json`-on,
      címenként megállapítja a kanonikus változatot, kiírja a
      `readings/egyetemes_konyorgesek.json`-t (lista, katalógus-sorrendben,
      45 elem az 519 eredeti tételből), és a megfelelő tételeket
      `{short_title, sharedRef}`-re cseréli (312 db). **Még NEM törölt** -
      a `b`-változatok (lásd lent) elkészültéig megmarad, utána törlendő.
      Ellenőrizve: a `git diff` a `readings/`-ben pontosan a várt cseréket
      mutatja.
- [x] **Eltérés-riport ELŐSZÖR**: a szkript a csere előtt kiírta a 29
      nem-egyező tételt, automatikusan három kategóriába sorolva
      (`csak elírás` / `részleges felülírás` / `emberi döntés kell`) egy
      opcode-alapú, karakterhossz-korlátos elírás-detektorral (a puszta
      hasonlósági arány ELNYELTE volna a rövid, de valódi szócserét, pl.
      "N." -> "Angéla" egy 140 karakteres szövegben - ez menet közben derült
      ki és lett javítva). Eredmény: **12** pontos egyezés (elírás
      kijavítva), **12** részleges felülírás (helyi `intro` vagy `prayers`
      megtartva), **4** szándékosan érintetlen (lásd lent), és menet közben
      **2 szerkezeti adatbug** (egybeolvadt fohászok) is kiderült és javítva
      lett a forrásban (04-23, két katalógus-szöveg).
      **Emberi átnézés**: a felhasználóval menet közben (nem utólag)
      zajlott, soronként.
- [x] **Többes számú („b") változatok** - a felmérés szerinti 5 jelölt
      közül végül csak **1 valós igény**: `32b. A PÁPÁKRÓL VAGY
      LELKIPÁSZTOROKRÓL` (a felhasználó írta át, `prayers[1]`:
      „pápánk...kövesse" → „pápáink...kövessék"). A `31b`/`33b`/`36b`
      törölve - a felhasználó átnézte a szövegeket, és egyik sem
      tartalmaz olyat, ami több szent esetén másképp kellene. A `30b.`
      is törölve - a felhasználó inkább a `30.` saját szövegét igazította
      (egy felesleges zárójel-pár eltávolítva: „Szent {szent}) és" →
      „Szent {szent} és"), nem külön változatot vett fel.
      **A 8, ténylegesen több névvel jelölt nap közül mind a 8**
      átkötve `32b.`-re (a felhasználó döntése szerint - nem csak a
      "Szent X és Szent Y" párok, az "és társai" napok is). Ellenőrizve
      a regenerált kimeneten: a magasabb rangú napokon (pl. 02-14,
      Cirill és Metód, `level: 7`) helyesen jelenik meg a többes számú
      szöveg; két alacsonyabb rangú napon (01-02, 01-26, `level: 10`
      kötelező emléknap) a generátor A MIGRÁCIÓ ELŐTT is figyelmen kívül
      hagyta az egyetemes könyörgést (a köznapi Mise-proprium váltja
      fel) - ez egy MEGLÉVŐ, a mai munkától független jelenség, nem
      regresszió.
- [x] **Betöltő**: `lib/data_loader.py` `loadSharedCatalogs()` - a
      `MEGOSZTOTT_KATALOGUS_FAJLOK` nyilvántartásból épít
      `{short_title: {kulcs: blokk}}` szótárat.
- [x] **Helyőrző-besorolás**: mind a 18 "N." előfordulás (14 katalógus-
      szövegben) tételesen átnézve és lecserélve `{pápa}` / `{püspök}` /
      `{elhunyt}` / `{szent}` alakra - a döntési táblázat a tervben fent.
      Ellenőrizve: a katalógusban nincs több csupasz "N.", és a meglévő
      SZÖGLETES zárójeles betoldások (pl. "[nővérünkkel]") érintetlenek
      maradtak (csak a kapcsos zárójeles 4 kulcsszót ismeri fel a feloldó).
- [x] **Feloldó**: `lib/data_loader.py` `resolveSharedRefs()` - rekurzívan
      bejárja a teljes `katolikus_data` fát, feltölti a `sharedRef`-es
      tételeket (az ütközés-szabály szerint a helyi mezők megmaradnak), és
      minden helyőrzőt sima "N."-re old fel. Doctest fedi mindhárom esetet
      (sima feloldás, helyi felülírás, helyőrző → "N.").
- [x] **Bekötés**: a `loadKatolikusData()` BETÖLTÉS VÉGÉN hívja meg, mielőtt
      visszaadná az adatot - a parts-feldolgozó lánc (findReadings,
      flatten_prayer_of_the_faithful stb.) így sosem szembesül `sharedRef`-
      fel, mindig kész, feloldott blokkot kap.
- [x] **Feloldhatósági validálás**: `validate_igenaptar.py` új 7. lépése
      (`check_sharedref_resolvability()` / `print_sharedref_resolvability_check()`)
      - BUKTATÓ (a 8-9. informatív lépéssel ellentétben), plusz informatív
      "árva katalógus-tétel" jelzés. Ellenőrizve: a jelenlegi adaton
      "✓ Minden sharedRef hivatkozás feloldható", nincs árva tétel.
- [x] **A legerősebb ellenőrzés: a kimenet csak ott változik, ahol szabad.**
      `.venv/bin/python generate.py --previous-years 1 --do-next-year
      --allow-stale-breviar-raw` után a diff **pontosan** 53 fájlt érint,
      mind a 12 "részleges felülírás" + a 2 szerkezeti adatbug-javítás
      napjain (× 1-3 generált év), MINDEGYIK diff egy valódi, szándékolt
      javítás (típuscsere, lágy kötőjel/elgépelés eltávolítása, vagy az
      egybeolvadt fohász szétbontása) - más napon nulla eltérés.
- [~] **API.md**: **nem releváns** - ellenőrizve, hogy az API.md kizárólag a
      GENERÁLT kimenetet dokumentálja, a `readings/` belső forrásformátumot
      nem; mivel a `sharedRef` a betöltéskor feloldódik, a generált kimenet
      (és vele az API.md tartalma) változatlan. Helyette a `DEVELOPMENT.md`
      (fejlesztői dokumentáció, ami a `lib.data_loader` belső API-ját és a
      `readings/` mappaszerkezetet írja le) kapta meg a dokumentációt.
- [x] **Dokumentáció**: a `T-5` (egyetemes könyörgések rész) átkerült a
      `plans/2016-12-06-todolist.md` 4. szakaszába; a `T-5` megmaradt
      tételként a prefáció-kiterjesztéssel; `DEVELOPMENT.md` is frissült
      (mappastruktúra + `lib.data_loader` API + validálási lépések).

## Eldöntött kérdések (a felhasználó válaszai)

1. **Mezőnév**: `sharedRef`. ✔
2. **A ~29 eltérő tétel**: előbb lássuk a riportot. Ahol a különbség csak
   annyi, hogy az egyik változatban **több fohász** van, ott a **bővebb** a
   kanonikus, és a rövidebbek is azt kapják. ✔
3. **A 203 cím nélküli könyörgés érintetlen marad.** ✔
4. **Helyőrző: kapcsos zárójel** (`{szent}`), és a feloldó **csak a négy
   elfogadott nevet** fogadja el. ✔
5. **Többes számú ünnepeltek**: a közös szöveg `b` utótagos változatot kap,
   a megfogalmazás emberi munka. ✔ - a felmérés 5 jelöltje közül a
   felhasználó végül csak **1-nél** (`32b.`) talált valódi szükségletet;
   a `31b`/`33b`/`36b`/`30b` törölve (a `30.`-at a felhasználó a saját
   szövegében igazította). A 8 ténylegesen több névvel jelölt nap mind
   `32b.`-re lett átkötve.

## Nyitott kérdések

Nincs nyitott kérdés - a kivitelezés kész, lásd a Checklistet.

## Teendők a felhasználónál

Nincs - minden eldőlt és megvalósult. A prefáció-kiterjesztés (a `T-5`
másik fele) külön, önálló munkaként nyitva maradt.
