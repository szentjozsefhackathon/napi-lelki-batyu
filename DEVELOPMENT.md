# Napi Lelki Batyu - Fejlesztői dokumentáció

Ez a dokumentum a feldolgozás belső működését írja le: kinek szól, aki a
kódon dolgozik vagy a generálás/validálás lépéseit mélyebben meg akarja
érteni. Ha csak futtatni akarod a projektet, elég a [README.md](README.md);
ha az adatokat API-ként akarod felhasználni, lásd az [API.md](API.md)-t.

## Mappastruktúra

```
napi-lelki-batyu/
├── lib/                          # Feldolgozási modulok
│   ├── error_handler.py         # Hibakezelés és naplózás
│   ├── file_handler.py          # JSON fájlkezelés
│   ├── data_loader.py           # Breviar-cache biztosítása, XML/JSON adatok betöltése
│   ├── data_transformer.py      # Adattranszformáció és feldolgozás
│   ├── reading_processor.py     # Olvasmánykereső
│   ├── note_processor.py        # Napi megjegyzések dátumszabályainak kiértékelése (T-12)
│   └── part_processor.py        # HTML olvasmányrészek feldolgozása
│
├── readings/                     # Kézzel karbantartott JSON olvasmányok
│   │                                        # (nincs külön CSV forrás - ez a readings/*.json
│   │                                        # maga az elsődleges, kézzel szerkesztett adat)
│   ├── vasA.json, vasB.json, vasC.json    # Vasárnapi olvasmányok (A, B, C év)
│   ├── olvasmanyok.json                    # Hétköznapi olvasmányok (I-II év)
│   ├── szentek.json                        # Szentek saját olvasmányai
│   ├── commentaries.json                   # Kommentárok
│   ├── megjegyzesek.json                   # Napi megjegyzések (világnapok, gyűjtések, liturgikus
│   │                                        # megjegyzések): dátumszabály + rövid és hosszú szöveg,
│   │                                        # lásd lib/note_processor.py és az alábbi szakaszt
│   ├── egyetemes_konyorgesek.json          # Közös egyetemes könyörgés-katalógus (T-5,
│   │                                        # lásd lib.data_loader.loadSharedCatalogs) -
│   │                                        # a readings/*.json-ban "sharedRef"-fel hivatkozott
│   │                                        # tételek ide mutatnak, nem ismétlődnek
│   ├── prefaciok.json                      # Közös prefáció-katalógus (T-5, #69): a prefációk
│   │                                        # egyetlen helyen, cím szerint; a readings/*.json-ban
│   │                                        # csak {"short_title": "prefáció", "sharedRef": "<cím>"}
│   ├── szertartasok.json                   # Közös szertartás-katalógus: a szent három nap, a hamvazás,
│   │                                        # a virágvasárnap és a gyertyaszentelő szövegei
│   └── errors.txt                          # Feldolgozási hibák napló
│
├── static/                       # A "nagy" generált JSON (commitolt build-eredmény) +
│   │                                        # a régi, jQuery-alapú frontend maradványai
│   ├── index.html, ma.html, holnap.html,   # RÉGI frontend HTML oldalak - a web/ Astro-
│   │   nap.html, naptar.html               # projekt váltja ki őket, egyelőre szándékosan
│   ├── igenaptar.css                       # megtartva referenciaként (lásd a plans/ alatti
│   │                                        # tervet), törlésük a main-be olvasztás előtti
│   │                                        # nyitott pont
│   ├── images.zip                          # Frontend képek (megmarad)
│   │
│   ├── 2024.json                           # Teljes év (komplex, types-elhöz)
│   ├── 2024_simple.json                    # Teljes év (egyszerű)
│   ├── 2024_index.json                     # Indexek (gyors kereséshez)
│   └── igenaptar.json                      # Szűrt verzió (-30 nap / +365 nap, lásd API.md)
│
├── napi_batyuk/                   # Napi fájlok egyesével (a bulk, ~1000+ fájl,
│   ├── 2024-01-15.json           # commitolt build-eredmény, de a static/-tól
│   └── ...                       # elkülönítve, hogy ne vegyüljön a kisebb résszel)
│
├── web/                           # Az ÚJ frontend: Astro-projekt (lásd a plans/ alatti
│   │                                        # "statikus oldalak újratervezése" tervet)
│   ├── astro.config.mjs                    # base: /napi-lelki-batyu (GitHub Pages aldomain)
│   ├── scripts/copy-data.mjs               # static/*.json + napi_batyuk/*.json -> web/public/
│   │                                        # (predev/prebuild npm-hook, lásd package.json)
│   ├── src/
│   │   ├── data/batyu.ts                   # Napi JSON-ok beolvasása build-időben; a
│   │   │                                   # generálási ablak (-30 nap / +9 hónap - CSAK a
│   │   │                                   # HTML-lapokra vonatkozik, a JSON API-t nem
│   │   │                                   # szűkíti) egyetlen hangolható konstansból
│   │   ├── lib/                            # datum, slug, hetek, parts, liturgikus, format,
│   │   │                                   # szoveg, unnep, nezetUtvonalak - build-idejű
│   │   │                                   # segédmodulok (Node fs-t feltételeznek)
│   │   ├── lib-client/datumParam.ts        # KLIENSOLDALI segéd (?date= feloldás a
│   │   │                                   # böngészőben, nem build-időben - lásd a
│   │   │                                   # külön könyvtárat, hogy ne keveredjen a lib/-vel)
│   │   ├── components/                     # DirektoriumKartya, Tetel, NapLink (az egyetlen
│   │   │                                   # kapu nap-hivatkozásokhoz, lásd az
│   │   │                                   # "ablakszél-szabályt" a tervben)
│   │   ├── layouts/Konyv.astro             # Közös váz minden nézethez
│   │   ├── styles/konyv.css, print.css     # Könyv-tipográfia + nyomtatási szabályok
│   │   └── pages/                          # címlap, naptar/[ev]/, het/[vasarnap]/,
│   │       │                               # [datum]/{index,mise,olvasmanyok}, 404,
│   │       │                               # nap/mise/olvasmanyok (?date= belépőlapok)
│   │   └── public/nap.html, ma.html,       # A régi *.html címek megőrzése, nyers
│   │       holnap.html, naptar.html        # statikus átirányítóként (lásd a plans/ tervet)
│   └── package.json                        # npm run dev / build / check
│
├── generate.py                   # Főprogram: napi lelki batyu generálása
├── split_prefaciok.py            # A readings/*.json prefációinak mezőkre bontása (T-4)
├── split_enekek.py               # A kezdőének/áldozási ének mezőkre bontása: ref, cause, alternatíva
├── migracio_prefaciok.py         # A prefációk közös katalógusba gyűjtése, hivatkozás-tételek listává bontása (T-5, #69)
├── validate_igenaptar.py         # Igenaptar + generált fájlok validáló script
├── hianyzo_misereszek.py         # Melyik miséből melyik miserész hiányzik (informatív, a validáló is hívja)
├── igenaptar-schema.json         # JSON Schema az igenaptar.json-hez
├── README.md                     # Rövid áttekintés, saját gépen futtatás
├── API.md                        # Az adatok API-ként: fájlok, séma, rangok, színek
└── DEVELOPMENT.md                # Ez a fájl
```

## Feldolgozási folyamat

```
0. ZSOLOZSMA-ADAT BIZTOSÍTÁSA (lásd a README.md "Zsolozsma-adat biztosítása" szakaszát)
   ├─ friss breviarData_YYYY.json minden szükséges évre? -> folytatás
   ├─ van hozzá friss breviarRaw_YYYY.xml? -> lokális konvertálás JSON-ra
   └─ különben: breviar_letoltes.html generálása + leállás

1. RÉGI GENERÁLT JSON KIMENET TÖRLÉSE (static/*.json, napi_batyuk/*.json)
   └─ hogy a korábbi évek/futások elavult fájljai ne halmozódjanak fel
      (a static/ alatti kézzel karbantartott frontend-fájlokat nem érinti,
      azok nem .json kiterjesztésűek)

2. ADATOK BETÖLTÉSE
   ├─ breviarData_2024.json → dict
   └─ readings/*.json → dict

3. NAPI FELDOLGOZÁS (minden napra)
   ├─ XML celebration → dict (transformCelebration)
   ├─ Speciális ünnepek szétbontása (karácsony, húsvét)
   ├─ Olvasmánykódok generálása (regex alapján)
   ├─ Olvasmányok keresése (fuzzy matching)
   ├─ Kommentárok keresése
   ├─ Év-paritás szerinti szűrés
   └─ Parts feldolgozása (HTML → JSON)

4. FÁJLOK MENTÉSE
   ├─ napi_batyuk/YYYY-MM-DD.json (minden nap - a bulk, külön mappában)
   ├─ static/YYYY.json (teljes év)
   ├─ static/YYYY_simple.json (egyszerű verzió)
   ├─ static/YYYY_index.json (indexek)
   └─ static/igenaptar.json (szűrt verzió)

5. FRONTEND ÁLTAL HASZNÁLT FÁJLOK
   ├─ static/igenaptar.json (30 nap múlt + 365 nap jövő)
   └─ napi_batyuk/YYYY-MM-DD.json (konkrét nap - élesben a deploy
      bemásolja a static/ mellé; a web/ Astro-projekt prebuild lépése
      (web/scripts/copy-data.mjs) lokálisan ugyanígy a web/public/ alá
      másolja mindkettőt, lásd a README.md "Frontend tesztelése
      lokálisan" szakaszát)
```

A `static/` és a `napi_batyuk/` kimenet a repóba commitolt
build-eredmény (lásd lent a "GitHub Actions Integráció" szakaszt).

## API Modulok

#### 📦 `lib.file_handler`
```python
from lib import file_handler

# JSON formázott mentése
file_handler.writeDataFormattedJSONfile(data, "static/2024.json")

# Fájl öregsség ellenőrzése (adott korlátnál régebbi?)
if file_handler.isFileOldOrMissing("breviarData_2024.json", max_age_seconds=86400):
    ...  # 1 napnál régebbi vagy hiányzik
```

#### 📦 `lib.data_loader`
```python
from lib import data_loader

# Minden szükséges évhez (a kért évek + a loadLocalSolemnities miatti
# szomszédos évek) friss breviar-cache biztosítása - ha hiányzik/elavult,
# legenerálja a breviar_letoltes.html segédfájlt és leállítja a programot
data_loader.ensureBreviarDataReady({2025, 2026, 2027})

# Kézzel letöltött nyers XML (breviarRaw_2024.xml) lokális konvertálása
# breviarData_2024.json cache-re - nincs hozzá hálózati hívás
data_loader.convertBreviarXml(2024)

# Zsolozsma JSON betöltése
breviar = data_loader.loadBreviarData(2024)

# Readings JSON betöltése - ez MÁR feloldja a "sharedRef"-es (közös
# katalógusbeli) tételeket is, lásd lent
readings = data_loader.loadKatolikusData()

# A "sharedRef"-tel hivatkozott közös szövegek (pl. egyetemes könyörgések)
# betöltése nyilvántartás szerint: {short_title: {cím: blokk}}
katalogusok = data_loader.loadSharedCatalogs()

# Egy "sharedRef"-es tétel (vagy egy teljes fa) feloldása IN-PLACE - a
# loadKatolikusData() a betöltés végén már automatikusan meghívja ezt,
# külön csak akkor kell, ha más forrásból épített adatfán dolgozol
data_loader.resolveSharedRefs(readings, katalogusok)
```

**Közös (katalógusbeli) szövegek hivatkozással (T-5)** - a `readings/*.json`-
ban az ismétlődő szövegek (ma: `egyetemes könyörgések`, pl. "31. A
VÉRTANÚKRÓL" 56 napon szó szerint ugyanaz) egyetlen katalógus-fájlban
állnak (`readings/egyetemes_konyorgesek.json`, lista, `{title, intro,
prayers, outro}` elemekkel), az eredeti helyükön pedig csak egy
hivatkozás marad:
```json
{"short_title": "egyetemes könyörgések", "sharedRef": "31. A VÉRTANÚKRÓL"}
```
Ha egy adott napon a közös szöveg egy mezőjét (pl. `intro`-ban az
ünnepelt szent neve) felül kell írni, az a hivatkozó tételben helyben
megadható - a HIÁNYZÓ mezők jönnek csak a katalógusból:
```json
{"short_title": "egyetemes könyörgések", "sharedRef": "30. AZ APOSTOLOKRÓL",
 "intro": "Kérjük, testvéreim, ..., hogy Szent Pál és a többi apostol..."}
```
A katalógusban az "N." (elhunyt/pápa/püspök/ünnepelt szent neve, amit a
celebráns mond ki, nem a generátor) kapcsos zárójeles, típusos helyőrzőként
szerepel - `{pápa}`, `{püspök}`, `{elhunyt}`, `{szent}`. Az 1. fázisban
(a mostani állapot) ezek mindegyike sima `"N."`-re oldódik fel, a generált
kimenet emiatt (a kanonikus-választás közben javított elírásokat
leszámítva) a migráció előttivel megegyezik; egy későbbi 2. fázis fogja
ténylegesen kitölteni őket (vagy pirosan megjeleníteni, ha nem tölthetők
ki).

A mechanizmus más `short_title`-re (pl. "prefáció") is bővíthető: csak egy
sor a `data_loader.MEGOSZTOTT_KATALOGUS_FAJLOK` nyilvántartásban, és egy
saját katalógus-fájl - a betöltő/feloldó kód nem módosul.

**Feloldhatósági ellenőrzés**: a `validate_igenaptar.py` buktató lépésként
(nem csak informatívan) ellenőrzi, hogy minden `sharedRef` feloldható-e -
lásd ott a `check_sharedref_resolvability()` függvényt.

#### 📦 Prefációk szerkezete: `split_prefaciok.py` (T-4)

A `readings/*.json`-ban a `prefáció` tételek `title` / `subtitle` / `page` /
`usage` / `text` mezőkre bontva állnak (lásd `API.md`); az állandó
párbeszéd nincs bennük, a generátor (`part_processor.restore_preface_dialogue`)
teszi a kimenet `text`-jének elejére.

A bontást a repó gyökerében lévő `split_prefaciok.py` végezte, és **ott is
marad**, hogy a módszer és a kézi javítások követhetők legyenek:

```bash
python3 split_prefaciok.py           # csak kiírja, mi változna
python3 split_prefaciok.py --lista   # a különböző szövegek új alakja
python3 split_prefaciok.py --apply   # átírja a readings/*.json fájlokat
python3 -m doctest split_prefaciok.py
```

- **Idempotens**: ami már szerkezetes (van `title`/`subtitle`/`page`/`usage`,
  vagy a `text` már a törzzsel indul), ahhoz nem nyúl - új, még nyers
  prefációt (pl. újonnan bemásolt) szépen szétvág.
- Amit nem tud biztosan szétvágni, azt **nem módosítja**, hanem kilistázza;
  ezekre az `OVERRIDES` táblába kell kézi bejegyzés (kulcs: az eredeti
  szöveg sha1-ének első 8 jegye, a `--lista` kiírja).
- Elírásokat (`igazsákos`, `û`/`ô`, `<>`) is javít (`TEXT_FIXES`), és csak
  olyan törzset ír ki, ami szó szerint része az eredetinek.

#### 📦 Prefáció-katalógus: `readings/prefaciok.json` (T-5, #69)

A prefációk egyetlen helyen, a `readings/prefaciok.json` listában állnak
(kulcs a `title`, mezők: `title` / `subtitle` / `page` / `usage` / `text`),
a `vasA/B/C.json`-ban és a `szentek.json`-ban csak hivatkozás van:
`{"short_title": "prefáció", "sharedRef": "II. karácsonyi prefáció"}`. A
betöltő (`resolveSharedRefs`) feltölti; a hivatkozó tételben megadott mező
(pl. helyi `page`) nyer. Ami **választható lista** (pl. „Évközi I–VIII.”),
az annyi külön hivatkozás-tétel, ahány prefáció közül lehet választani.

- **Saját (címtelen) prefáció**: mi adunk neki címet, „<Ünnep> prefációja”
  alakban (pl. „Gyümölcsoltó Boldogasszony prefációja”).
- **Hiányzó katalógus-tétel** = hibajelzés (a generálás `errors.txt`-je és a
  validátor 7. lépése, ×N összevonással): a prefációt még fel kell tölteni a
  `prefaciok.json`-ba. Ilyenkor a kimeneti tételnek csak a címe (és helyi
  oldalszáma) van. A katalógusban használaton kívüli tétel csak információ.
- **Cím-ütközés** (ugyanaz a cím több eltérő változattal): a
  `migracio_prefaciok.py` egyesítette (mezőnként az első kitöltött; a szöveg a
  legtöbb éneklési hangsúly-jelölésű), az egyesítést kiírta. A címek
  egységesítése a `prefaciok.json`-ban kézzel történik.

```bash
python3 migracio_prefaciok.py          # csak kiírja, mit tenne
python3 migracio_prefaciok.py --apply  # átírja a readings/*.json-t, létrehozza/bővíti a katalógust
python3 -m doctest migracio_prefaciok.py
```

Idempotens: a már `sharedRef`-es tételt nem bántja, a katalógus meglévő
tételét nem írja felül.

A katalógus 51 tétele a `prefaciok.pdf`-ből (A mise rendje, az állandó
prefációk) került be egyszeri importtal; a kulcs/cím és a `page` a PDF
fejlécéből való (a weblapon az oldalszám nem jelenik meg). Az importszkript
utóbb kikerült a repóból, a `6b720ac0` commitban még megvan.

#### 📦 Szertartás-katalógus: `readings/szertartasok.json`

A `Misekonyv_1.pdf` szertartási szövegei `{title, text}` elemekként; a napokon
csak hivatkozás van: `{"short_title": "szertartás", "sharedRef": "A lábmosás szertartása"}`.
Egy szertartás helyét a `parts` sorrendje adja, más napra nem öröklődik. A
`text` jelölése: `<i>` = piros rubrika, `<b>` = alcím, `<br>` + üres sor =
bekezdésköz; a weben a `szoveg.ts` `szertartasHtml()` függvénye rajzolja ki a
misekönyv tipográfiájával. A Húsvéti örömének (hosszabb szöveg) és az első
virágvasárnapi antifóna a PDF-ben csak kottakép, onnan leírt szöveg.

#### 📦 Kezdő- és áldozási ének szerkezete: `split_enekek.py`

A `readings/*.json`-ban a `kezdőének` és `áldozási ének` tételek `{short_title, ref?, cause?, text}`
alakúak (lásd `API.md`): a záró bibliai hivatkozás (`(Zsolt 65,4)`, `(Vö. Jn 6,51)`) a `ref`-be
került, a "Misekönyv N. oldal" előtag eldobva, a "vagy"-gyal elválasztott énekek beágyazott
alternatíva-listává bontva (a dőlt feltétel-címke, pl. "A évben", a `cause`-ba).

```bash
python3 split_enekek.py            # csak kiírja, mi változna
python3 split_enekek.py --lista    # az átalakított tételek új alakja
python3 split_enekek.py --apply    # átírja a readings/*.json fájlokat
python3 -m doctest split_enekek.py
```

Idempotens (a `ref`-es tételhez nem nyúl); amit nem tud biztosan szétvágni, azt kilistázza (kézi
felülírás: `OVERRIDES`, kulcs: az eredeti szöveg sha1-ének első 8 jegye). Csak olyan szöveget ír
ki, ami szó szerint része az eredetinek (az ismert elírás-javítást leszámítva: `ô`→`ő`).

#### 📦 `lib.note_processor`
```python
from lib import note_processor

# readings/megjegyzesek.json betöltése és szerkezeti ellenőrzése (hibánál leáll)
notes = note_processor.loadNotes()

# Egy év napjaihoz (ISO -> napi batyu) hozzáírja a `notes` listát, IN-PLACE
note_processor.addNotesToDays(lelki_batyuk, notes)
```

**Napi megjegyzések (T-12)** - a `readings/megjegyzesek.json` egy bejegyzése
egy horgony-napot (`when`) és egy eltolást (`on`) ad meg, plusz a rövid
(`short`, a direktórium-kártyára) és a hosszú (`text`, a napi nézetbe)
szöveget:
```json
"balazs-aldas": {
  "when": {"date": "02-03"},
  "on": [0, "nextSunday"],
  "title": "Balázs-áldás",
  "short": "...", "text": "..."
}
```
A `when` pontosan egyféle lehet: `date` (`"MM-DD"`), `readingsId` (pl.
`"NAB04"` - a vasárnapi kulcs évbetű nélkül, mint a `vasA/B/C.json`-ban),
`celebration` (az ünneplés pontos neve), `sundayOfMonth` (`"10/-2"` =
október utolsó előtti vasárnapja). Az `on` elemei: napok száma, vagy
`"previousSunday"` / `"nextSunday"` (szigorúan a horgony előtti/utáni),
`"nearestSunday"`; lista is lehet (lépések egymásutánja). A `skipIfSunday`
kihagyja a bejegyzést, ha a horgony vasárnapra esik. A pontos szabályok és
példák: `lib/note_processor.py` modul-docstringje.

A betöltés elgépelést is fog (ismeretlen mező, hibás dátumforma, `short` és
`text` nélküli bejegyzés leállítja a futást); egy `readingsId`/`celebration`
szabály, ami az adott év egyetlen napjára sem illik, hibát ír a
`readings/errors.txt`-be.

#### 📦 `lib.data_transformer`
```python
from lib import data_transformer

# Év-paritás (I vagy II)
parity = data_transformer.yearIorII("C", 2024, "5")  # → "I"

# Bűnbánati nap szintje
level = data_transformer.dayOfPenance(celebration)  # → 0-3

# XML celebration transzformálása
cel = data_transformer.transformCelebration(xml_cel, day)

# Indexek építése
data_transformer.index_celebration_data(...)
```

#### 📦 `lib.reading_processor`
```python
from lib import reading_processor

# Olvasmánykódok generálása
reading_processor.createReadingIds(celebration, day)

# Olvasmányok keresése
reading_processor.findReadings(celebration, readings, lelki_batyu)

# Kommentárok keresése
reading_processor.findCommentaries(celebration, readings)

# Köznapok olvasmányai hozzáadása
reading_processor.addreadingstolevel10(celebration, readings)
```

#### 📦 `lib.part_processor`
```python
from lib import part_processor

# HTML olvasmány feldolgozása
part = part_processor.partFromReading(html_text, "01-15")

# HTML zsoltár feldolgozása
psalm = part_processor.partFromPsalm(html_psalm)
```

## Hibakezelés és biztonsági lépések

### 🚨 JSON validálás

A `generate.py` futtatása után **kötelezően** futtasd a validálást:

```bash
python validate_igenaptar.py
```

Ez megvédi az alkalmazást attól, hogy hibás adatok kerüljenek az igenaptar.json-ba.

### 📋 Validálási lépések

1. **Fájllétezés**: ellenőrzi, hogy az `igenaptar.json` fájl megvan-e
2. **JSON szintaxis**: biztosítja, hogy a fájl érvényes JSON
3. **Schema validálás**: ellenőrzi, hogy a JSON megfelel az `igenaptar-schema.json` sémának
4. **Tartalom-ellenőrzések**:
   - Napok száma (minimum 300 elvárás)
   - Minden naphoz van-e ünnep
   - Ünnepekhez vannak-e olvasmányok
5. **Generált fájlok teljesség-ellenőrzése**:
   - Minden `igenaptar.json`-ban szereplő naphoz megvan-e a `napi_batyuk/{date}.json` napi fájl (érvényes, nem üres JSON)
   - Minden érintett évhez megvan-e a `static/{year}.json`, `{year}_simple.json`, `{year}_index.json` is
6. **sharedRef-hivatkozások feloldhatósága** (T-5, **ez is buktató**, nem
   csak informatív): minden `readings/*.json`-beli `sharedRef` feloldható-e
   a megfelelő katalógusban (`check_sharedref_resolvability()`) - egy
   feloldhatatlan hivatkozás hiányzó liturgikus szöveget jelentene a
   kimenetben. Informatívan a nem hivatkozott ("árva") katalógus-tételeket
   is jelzi.
7. **Generálási figyelmeztetések összefoglalása** (tisztán informatív,
   nem befolyásolja a validálás eredményét): beolvassa a `generate.py`
   hibanaplóját (`readings/errors.txt`), csoportosítva (pontosan egyező
   üzenet szerint, dátumlistával) kiírja konzolra, és ha GitHub
   Actions-ben fut (`GITHUB_STEP_SUMMARY` env var), markdown-ban a
   job summary-ba is.
8. **Hiányzó miserészek** (tisztán informatív): melyik generált miséből
   melyik miserész hiányzik, csoportosítva. GitHub Actions-ben a teljes
   lista a job summary-ban van, és egy figyelmeztetés is megjelenik.
   Önállóan: `python hianyzo_misereszek.py` (`--mind`: teljes lista). Hogy
   mi számít hiánynak, a fájl elején áll.

### ⚠️ Hibakezelés

**JSON Decode hibák leállítják az alkalmazást:**

Ha a JSON betöltésénél hiba lép fel (szintaxis, típushiba, stb.), az alkalmazás:
1. Kiír egy **KRITIKUS HIBA** üzenetet
2. **Naplózza** a hibát a `readings/errors.txt` fájlba
3. **Leállítódik** `exit(1)` kóddal

**A `readings/errors.txt` minden `generate.py`-futás elején kiürül** -
mindig csak a LEGUTÓBBI futás figyelmeztetéseit tartalmazza, nem
halmozódik évekre visszamenőleg.

Ez biztosítja, hogy hibás adatok ne kerüljenek a rendszerbe.

### 🤖 GitHub Actions Integráció

**A `generate.py` NEM fut a CI-ban** - a `breviar.sk` Cloudflare JS-challenge
mögött van, HTTP klienssel (tehát GitHub Actions-ből sem) nem tölthető le
automatikusan. Ezért a munkafolyamat:

1. A `generate.py`-t **lokálisan, kézzel** futtatjuk (a zsolozsma-adat kézi
   letöltésével, lásd a README.md "Zsolozsma-adat biztosítása" szakaszát).
2. A generált `static/*.json` és `napi_batyuk/*.json` kimenetet
   **commitoljuk** a repóba - ez a build-eredmény, nem a CI generálja.
3. A CI (`validate-pr.yml` és `static.yml`) **csak validál**, nem generál:

```yaml
# .github/workflows/validate-pr.yml / static.yml

- name: Install dependencies
  run: pip install jsonschema

- name: Validate igenaptar.json and generated files
  run: python validate_igenaptar.py
  continue-on-error: false        # Ha validáció fails, workflow leállítódik
```

A `static.yml` deploy a validálás után **az Astro-oldalt építi** (`web/`
alatt, `npm ci` + `npm run build`), ami a saját prebuild lépésével
(`web/scripts/copy-data.mjs`) maga másolja be a `static/*.json` és
`napi_batyuk/*.json` fájlokat a kimenetébe - így a meglévő `*.json`
API-címek (lásd API.md) változatlanul elérhetők maradnak, a HTML-oldalak
pedig a `web/dist/` alól épülnek fel:

```yaml
- name: Install frontend dependencies
  working-directory: web
  run: npm ci
- name: Build frontend (Astro)
  working-directory: web
  run: npm run build
# ... Upload artifact: path: 'web/dist/'
```

A workflow heti `schedule`-t is tartalmaz (lásd a `plans/` alatti tervet):
az Astro-oldal csak egy gördülő ablakra (-30 nap / +9 hónap) generál
lapokat, ezért újra kell építeni, ha hosszabb ideig nincs push - **a
GitHub 60 nap inaktivitás után felfüggeszti az ütemezett workflow-kat**,
ezt tartsd szem előtt, ha a repóban sokáig nem történik commit.

**Ez azt jelenti:**
- Ha az `igenaptar.json` nem valid, vagy hiányzik/üres/sérült egy
  `napi_batyuk/{date}.json` vagy `static/{year}[._]*.json` fájl, az
  Actions fails
- **Hibás vagy hiányos adat nem fog publikálódni a GitHub Pages-en**
- **Fontos korlátozás**: a CI csak a generált fájlok *szerkezetét*
  ellenőrzi (van-e elég fájl, érvényes-e, nem üres-e) - azt **nem**, hogy
  a tartalma naprakész-e a `readings/` vagy a feldolgozó kód (`lib/*.py`)
  legutóbbi módosításaihoz képest. **Ha egy PR olvasmányt vagy
  feldolgozólogikát módosít, utána kézzel futtatni kell a
  `generate.py`-t, és a frissült fájlokat ugyanabba a PR-be (vagy
  legalábbis mielőbb utána) commitolni** - a CI ezt nem ellenőrzi
  automatikusan, zölden átmehet elavult tartalommal is.

### 🔍 Hibakeresés

A feldolgozás közben fellépő hibák több helyen találhatók:

1. **Konzolon** - valós idejű hibaüzenetek (a `generate.py` sikeres
   napokat egy felülírt progress-sorral jelez, hibánál viszont megáll
   egy dátummal ellátott, maradó soron), és a futás végén egy
   csoportosított összefoglaló
2. **`readings/errors.txt`** - a legutóbbi futás hibáinak naplója:
   ```
   2024-03-02 21:00:00.123456 -- 2024-03-02: Ez az olvasmánykód (ABC123) hiányzik a kulcsok között...
   ```
3. **GitHub Actions** - az Actions run sikertelen lesz, ha validálási
   hiba van; a `readings/errors.txt` csoportosított tartalma (ha van)
   a job summary-ban is megjelenik, informatívan

## Adatforrások

- **Breviar:** https://breviar.sk/ (XML - digitális zsolozsma; Cloudflare
  JS-challenge mögött, kézi letöltés szükséges - lásd a README.md-t)
- **Readings:** `readings/*.json` (kézzel karbantartva, eredetileg az
  igenaptar.katolikus.hu adatbázisából)
- **Commentaries:** `readings/commentaries.json` (saját és egyházi források)

## Technikai részletek

- **Függőségek:** `xmltodict`, `Levenshtein`, `jsonschema`
- **Python verzió:** 3.8+
- **Karakterkódolás:** UTF-8
- **Típusjelzések:** Type hints az összes függvénynél
