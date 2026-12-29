# Napi Lelki Batyu - Adat API

Ez a dokumentum azoknak szól, akik a generált JSON fájlokat
más alkalmazásból, API-ként szeretnék felhasználni (liturgikus appok,
egyházi oldalak, saját feldolgozás). Ha a projektet magad akarod
futtatni/fejleszteni, lásd a főoldalt ([README.md](README.md)) és a
[DEVELOPMENT.md](DEVELOPMENT.md)-t.

## Elérés

A fájlok publikusan, közvetlenül elérhetők a GitHub Pages-en:

```
https://szentjozsefhackathon.github.io/napi-lelki-batyu/[ÉÉÉÉ].json
https://szentjozsefhackathon.github.io/napi-lelki-batyu/[ÉÉÉÉ]-HH-NN.json
https://szentjozsefhackathon.github.io/napi-lelki-batyu/igenaptar.json
```

Javasolt felhasználás: KAPP, egyéb liturgikus applikációk, egyházi oldalak.

## Fájlok

| Fájl | Tartalom | Javasolt felhasználás |
|------|----------|------------------------|
| `igenaptar.json` | Szűrt verzió: csak a releváns napok (30 nap múlt + 365 nap jövő, a legutóbbi generálás napjától) | Ez a belépési pont a legtöbb felhasználáshoz (ma + köré) |
| `[ÉÉÉÉ]-HH-NN.json` | Egy adott nap minden ünnepe, teljes adattal | Egy konkrét nap lekérése |
| `[ÉÉÉÉ].json` | Teljes naptári év, a `parts`/`parts2` mezők típusjelzésekkel (ld. lent) | Ha egy teljes évet akarsz letölteni és magad feldolgozni - **a KAPP ezt használja** (a mindenkori aktuális évet, pl. `2026.json`), **nem** az `igenaptar.json`-t |
| `[ÉÉÉÉ]_simple.json` | Teljes naptári év, egyszerűbb szerkezetben (nincs típusjelzés a parts-on) | Archívum, egyszerűbb feldolgozáshoz |
| `[ÉÉÉÉ]_index.json` | Indexek: nap/hét/szezon szerint, olvasmánykód szerint, ünnepnév szerint | Gyors kereséshez egy év adatai között |

Egy adott `[ÉÉÉÉ]`-re mindig csak azokra az évekre van adat, amiket
legutóbb generáltak (jelenleg lásd a repo `static/` mappáját) - ha egy
általad keresett év hiányzik, az nem hiba a te oldaladon, hanem azt
jelenti, hogy még nem generálták le.

## Kimeneti fájlformátum

### Legfelső szint - egyéves/napi adat

```json
{
  "2024-01-01": { "date": {...}, "celebration": [...], "notes": [...] },
  "2024-01-02": { "date": {...}, "celebration": [...], "notes": [...] },
  ...
}
```

Egy napi fájl (`2024-01-15.json`) a `{ "date": {...}, "celebration": [...],
"notes": [...] }` objektumot adja közvetlenül, ISO-kulcs nélkül - tehát nem
ugyanaz a becsomagolás, mint az évi/szűrt fájloké fent.

### 📅 Date Object (naptári adatok)

Minden naphoz tartozó, liturgiától független alapinformációk:

```json
{
  "ISO": "2024-01-15",          // ISO dátum (éééé-hh-nn)
  "dayOfYear": "15",             // Az év hányadik napja (január 1 = 1)
  "dayofWeek": "1",              // A hét napja (vasárnap=0, hétfő=1, ... szombat=6)
  "dayofWeekText": "hétfő",      // Nap neve betűvel
  "proPopulo": false,            // "pro populo"/"ad intentionem Ordinarii" mise napja-e
                                  // (CIC 534.) - vasárnap vagy a magyarországi parancsolt
                                  // ünnepek egyike (jan. 1., jan. 6., aug. 15., nov. 1.,
                                  // dec. 25.). Napi, nem ünneplésenkénti tulajdonság.
  "anticipatedMass": [           // "Előeste": amikor a mai nap ESTI szentmiséjén már a
    {                             // holnapi ünneplést kell venni (a főünnepek és a
      "type": "vigília",          // vasárnapok saját első esti dicséretük/vesperásuk
      "name": "Vigília - …",      // miatt). Lista, MINDIG ott van, üresen (`[]`), ha nincs
      "local": null               // előeste. Az általános bejegyzés (`local: null`) az
    },                            // első; utána a helyi (egyházmegyei, rendi) főünnepek
    {                             // előestéi, ahol a `local` a `celebration[].local`
      "type": "másnapról",        // objektuma (`id`, `who`, …): pl. a ferencesek Szent
      "name": "Szent Ferenc …",   // Ferenc előtti estéje. `type`: "vigília" (a holnapi
      "local": { "id": "ofm", "who": ["Ferencesek"], "scope": "közösség", "note": null }
    }                             // ünneplés saját vigília-mise, pl. Karácsony, Húsvét,
  ],                              // Pünkösd, Nagyboldogasszony) vagy "másnapról" (van
                                  // előeste, a holnap saját szövegeit vesszük - minden
                                  // más vasárnap/főünnep). A `name` a holnapi ünneplés
                                  // neve. Helyi bejegyzés akkor van, ha a helyi főünnep
                                  // rangja nagyobb az előző napénál. Napi tulajdonság.
  "celebrationShifts": [         // Elmaradó és áthelyezett ünneplések (T-11, T-22). Lista,
    {                             // MINDIG ott van, üresen (`[]`), ha nincs eltérés.
      "type": "elmarad",          // "elmarad" (ebben az évben nem ünnepelhető, mert egy
      "name": "Szent András",     // magasabb rangú ünneplés kiszorítja) vagy "áthelyezve"
      "level": 7,                 // (a főünnep máskor van; a RÉGI napon áll, a célnapon
      "movedTo": null,            // nincs róla bejegyzés). `movedTo`: az új nap (ISO),
      "local": null,              // áthelyezésnél. `local`: a rend, akire az eltérés
      "except": [                 // vonatkozik (null = az alapnaptár). `except`: az alap
        { "scope": "közösség", "id": "ofm", "who": ["Ferencesek"], "note": null }
      ]                           // elmaradásánál azok a rendek, ahol a szent a napon ott
    }                             // van ("kivéve"). Csak előre (legfeljebb 21 nap) csúszik.
  ],
  "massRules": { "gy": 1, "v": 1 }  // A nap GY/V jelölése, ahogy a nyomtatott direktóriumban
                                  // áll ("GY1 V1"). Napi tulajdonság, a nap első ünneplése
                                  // adja. Lásd lent: "GY/V jelölések".
}
```

### 💬 Notes (a nap megjegyzései)

A napra vonatkozó rövid üzenetek és magyarázatok: világnapok, gyűjtések,
liturgikus megjegyzések (pl. Balázs-áldás, rózsaszín szín használata). Napi,
nem ünneplésenkénti tulajdonság: a `date` és a `celebration` mellett, a nap
szintjén áll. **Mindig ott van, üres listaként (`[]`) is.** Egy napnak több
megjegyzése is lehet; előre is utalhat (pl. „jövő vasárnap gyűjtés").

```json
"notes": [
  {
    "id": "balazs-aldas",          // Stabil azonosító
    "title": "Balázs-áldás",       // Cím
    "short": "Február 3-án és ...", // Rövid üzenet a direktórium-nézetre (lehet null)
    "text": "Szent Balázs ..."      // Hosszabb, lelki magyarázat a napi nézetre (lehet null)
  }
]
```

A `short` és a `text` közül legalább az egyik ki van töltve.

**Milyen megjegyzések vannak?** Csak kézzel írtak (`readings/`): világnapok,
gyűjtések, liturgikus megjegyzések (pl. `balazs-aldas`, `gyujtes-karitasz`,
`rozsaszin-advent`, előre utalók: `…-elozetes`) és a parancsolt ünnepek jelzései
(`parancsolt-…`). A generált jelzések (elmaradó és áthelyezett ünneplések,
helyi előeste) nem itt vannak, hanem a `date` strukturált mezőiben:
`date.celebrationShifts` és `date.anticipatedMass`.

### ⛪ Celebration Object (ünnep/liturgia)

Az adott nap liturgikus információi és olvasmányai:

```json
{
  "dateISO": "2024-01-15",                      // Naptári dátum
  "yearLetter": "A",                            // Liturgikus év betűje (A, B, C)
  "yearParity": "II",                           // Év paritása (I vagy II köznapokhoz)
  "week": "2",                                  // Heti sorszám az adott időszakban
  "dayofWeek": 1,                               // A hét napja (szám)
  "weekOfPsalter": "2",                         // A zsolozsmában használt zsoltáros hét (1-4)

  "season": "5",                                // Liturgikus időszak azonosítója (ld. lent)
  "seasonText": "évközi idő",                   // Időszak megnevezése
  "typeLocal": null,                            // Helyi liturgikus megjegyzés (ha van)
  "level": "13",                                // Az ünnep rangja (ld. lent)
  "required": "1",                              // Kötelezőség (0 vagy 1)

  "name": "évközi idő 2. hét, hétfő",           // Az ünnep/köznap megnevezése
  "title": "évközi idő 2. hét, hétfő",          // A kijelzendő cím (name + rang info)
  "celebrationType": "köznap",                  // Az ünnep típusa (köznap, főünnep, ünnep, emléknap, stb.)

  "readingsBreviarId": "1A1",                   // Az XML-ből jövő olvasmánykód (belső)
  "readingsId": "ADV011Hetfo",                  // A readers/...json-ekben keresett kód
  "ferialReadingsId": "01-01",                  // Az opcionális köznapok olvasmányainak kódja

  "volumeOfBreviary": "III",                    // A 4 kötetes zsolozsma hanyadik kötete (I, II, III, IV)
  "colorId": "3",                               // Liturgikus szín azonosítója (ld. lent)
  "colorText": "zöld",                          // Liturgikus szín megnevezése
  "comunia": null,                              // Közös részek hivatkozása (null vagy lista)

  "celebrationKey": 0,                          // Ha több ünnep van egy napon, a sorszáma
  "dayOfPenance": 0,                            // Bűnbánati nap szintje (ld. lent)

  "local": null,                                // Helyi ünneplésnél objektum (ld. lent), általánosnál null

  "parts": [...],                               // Az ünnep olvasmányai (lent)
  "parts2": [...],                              // Opcionális: alternatív olvasmányok (opcionális emléknapokon)
  "parts2cause": "(Vagy) saját olvasmányok",   // A parts2 magyarázata

  "teaser": "...",                              // Az ünnep rövid bemutatása (opcionális)
  "commentary": {...},                          // Az ünnepre vonatkozó kommentár (opcionális)
  "image": "..."                                // Az ünnep 16:9 képe (opcionális): fájlnév az images.zip-ben, ritkán https URL
}
```

#### Közös misék (`propria` az ünneplésen)

A legtöbb szentnek csak néhány saját misetétele van (gyakran csak a könyörgés), a többi
valamelyik közös miséből vehető. Ilyenkor:

- a `parts` (emléknapon a `parts2`) **teljes**: a hiányzó tételeket az első választható közös mise
  adja, a tétel `propria` címkéje megmondja, melyik (pl. `"Lelkipásztorok miséje, 1."`);
- az ünneplés `propria` listája az **összes** választható közös misét felsorolja, mindegyiknél csak
  a szentnél hiányzó tételekkel. Aki nem akar választást adni, figyelmen kívül hagyhatja.

```json
"propria": [
  { "id": "KOZOS-Lelkipasztorok", "name": "Lelkipásztorok miséje", "number": 1, "parts": [...] },
  { "id": "KOZOS-Hithirdetok", "name": "Hithirdetők miséje", "number": 1, "parts": [...] }
]
```

A `number` a mise sorszáma a csoportban, vagy `null`, ha a csoportban csak egy van. A liturgikus
időhöz kötött misék (pl. vértanúk húsvéti időben) közül csak az időben illők szerepelnek. A
`parts` elemei alternatívánál itt minden fájlban egyszerű listák. A "Szent N." helyén a szent
neve áll, kivéve a ragozott alakokat és a több szentről szóló szövegeket.

A forrásban (`readings/szentek.json`, `custom.json`) a bejegyzés `propria` mezője kulcsok listája a
`parts` mellett: `"propria": ["KOZOS-Lelkipasztorok", "KOZOS-Hithirdetok"]`; a közös misék a
`readings/kozos.json`-ban vannak. **A szentnél csak a saját tétele álljon**, a közösből valót a
generátor tölti ki.

Ugyanígy működik a halottak napja három, szabadon választható miséje: ezek nem közös misék, ezért az
`id` `"MISEK-HalottakNapja"`, `KOZOS-` helyett `MISEK-` előtaggal.

#### Megemlékezésül (`celebrationType: "megemlékezésül"`)

December 17–24-én, karácsony nyolcadában és nagyböjtben a szentek emléknapjai
nem ünnepelhetők; helyettük a szent kollektája vehető a napi kollekta
helyett. Ezeket (általános, helyi és rendi emléknapokat egyaránt) a `celebration`
lista továbbra is önálló elemként tartalmazza, de:

- a `celebrationType` értéke `"megemlékezésül"` (a `level` marad az eredeti, 11 vagy 12);
- nincs `parts2` (a szentnek nincs saját olvasmánya), a `parts` a köznapé;
- ha a szentnek megvan a kollektája, az a `parts`-ban a köznapi helyett áll,
  `propria: "Megemlékezésül: <név>"` felirattal; a többi tétel `propria` mezője a köznap neve;
- ha a kollekta nálunk nincs meg, a köznapi marad, és nincs "Megemlékezésül" feliratú tétel.

#### Helyi ünneplések (`local`)

Ha egy ünneplés csak egy helyen vagy közösségben érvényes (egyházmegye,
székesegyház, szerzetesrend), akkor **külön elem a `celebration` listában**,
saját rangjával, Dicsőségével és Hitvallásával, és a `local` mező leírja,
kié. Az általános ünnepléseken a `local` értéke `null`. A helyiek a lista
**végén** állnak, a `celebration[0]` mindig általános.

```json
{
  "name": "Szent Mór püspök",
  "level": "4",                                 // helyi főünnep (4), helyi ünnep (8), helyi emléknap (11)
  "celebrationType": "főünnep",
  "gloria": "Dicsőség",
  "credo": "Hitvallás van",
  "local": {
    "scope": "terület",                         // terület | templom | közösség
    "id": null,                                 // szerzetesrendnél pl. "ofm", "sj"
    "who": ["Pécsi Egyházmegye"],               // kié az ünneplés
    "note": "az egyházmegye társvédőszentje"    // rövid magyarázat (opcionális)
  },
  "parts": [
    { "short_title": "info", "title": "Helyi ünneplés",
      "text": "Pécsi Egyházmegye: Szent Mór püspök, az egyházmegye társvédőszentje; főünnep." },
    ...
  ]
}
```

A helyi ünneplés `parts` listájának első eleme mindig egy `info` rész, így az is
megtudja, kié az ünneplés, aki a `local` mezőt nem olvassa. Több azonos
tartalmú helyet (pl. több egyházmegye) egyetlen ünneplés sorol fel a `who`-ban.

Szerzetesrendeknél a `local.id` a rend jele: `ofm` (ferencesek), `svd`
(verbiták), `sj` (jezsuiták), `sdb` (szaléziak), `schp` (piaristák). Minden rend
külön elem, és csak az szerepel, ami az általános naptártól eltér. Ha egy
emléknap a rendnél elmarad, az ottani köznap is bekerül helyi ünneplésként
(`level` 13). Rendi ünnepnél előfordul, hogy a `parts` csak az `info` részből
áll, mert a saját olvasmányok még hiányoznak.

### 📖 Parts Array (olvasmányok)

Az ünnephez tartozó olvasmányrészek (evangélium, szentlecke, zsoltár, stb.):

```json
[
  {
    "type": "object",                          // Típus: "object" vagy "array"
    "short_title": "evangélium",               // Rész típusa: evangélium, olvasmány, szentlecke, zsoltár, passió, szertartás stb.
    "title": "EVANGÉLIUM Máté 1:1-17",        // Rész címe
    "ref": "Mt 1:1-17",                       // Bibliográfiai referencia
    "teaser": "Jézus Krisztus nemzetségtáblázata...",  // Rövid kivonat az elején
    "text": "Abraham nemzetsége: Abraham atya volt Izsák atyja...",  // A teljes szöveg
    "ending": "Ezek az evangélium igéi."      // A záró formula (automatikus olvasmánynál, szentleckénél, evangéliumnál)
  },

  // Zsoltár: verses szerkezet és opcionális tone
  {
    "type": "object",
    "short_title": "zsoltár",
    "title": "ZSOLTÁR",
    "ref": "Zs 23",
    "verses": [                                // Verses szerkezet (text helyett)
        "Az <u>Ú</u>r az én pásztorom *<br>Nincs semmib<u>e</u>n hiányom",
        "Zöld rétekre vezet engem...",
    ],
    "answer": "Dicsőség legyen az Atyának...",    // Antifóna/feleletes rész
    "tone": "8 G",                  // Opcionális: a zsoltár tónusa
    "ending": null                             // Zsoltárnál nincs automatikus ending
  },

  // Ha egy rész több verzióban van (I. és II. év):
  {
    "type": "array",                          // Array típus
    "content": [
      {
        "type": "object",
        "short_title": "olvasmány",
        "title": "1. OLVASMÁNY – I. ÉVBEN",
        "ref": "1Kor 2:1-5",
        "text": "...",
        "ending": "Ez az Isten igéje.",        // Automatikus olvasmánynál
        "cause": "I. évben"                   // Az oka, hogy miért van ez a lehetőség. Például rövidebb forma.
      },
      {
        "type": "object",
        "short_title": "szent lecke",
        "title": "SZENTLECKE – II. ÉVBEN",
        "ref": "2Kor 1:3-7",
        "text": "...",
        "ending": "Ez az Isten igéje.",  // Automatikus olvasmánynál, szentleckénél, evangéliumnál
        "cause": "II. évben"
      }
    ]
  }
]
```

**Megjegyzések:**
- **Olvasmány, szentlecke, evangélium**: az `ending` mező automatikusan hozzáadódik.
- **Zsoltár**: a `verses` array helyett használható a `text` mező, valamint van `answer` (antifóna) és opcionális `tone` mező.
- **`propria`** (opcionális, string vagy `null`): emberi, olvasható címke arra, hogy a rész szövege
  honnan való, ha nem az adott ünnepre írt, egyedi szöveg:
  - **Átvett miseproprium**: az évközi idő köznapjain (ahol a misekönyv szerint "szabadon
    választható" a mise) a hét vasárnapjának miseproprium-tételeit (`kezdőének`, `könyörgés`,
    `felajánló könyörgés`, `áldozási ének`, `áldozás utáni könyörgés`) kapja a nap - a
    `propria` ilyenkor a vasárnap neve (pl. `"Évközi 5. vasárnap"`). A hét száma dönt: ha a
    vasárnap helyén ünnep volt, a köznapokon akkor is a számozott vasárnap miséje áll. A
    `prefáció` a hat közös prefáció (alternatívák), mert az évközi I-VIII. vasárnapra szól. Más liturgikus
    időszakokban (advent, karácsonyi idő, nagyböjt, húsvéti idő) NEM örökölünk, mert ott a
    köznapoknak saját miséjük van. Az évközi 1. és 34. hét köznapjai sem a vasárnapét kapják
    (azon ünnep van), hanem a misekönyv külön miséjét; a `propria` itt `"Évközi 1. vasárnap"`,
    illetve `"Évközi 34. vasárnap"`.
  - **Közös hívek könyörgése**: ha az `egyetemes könyörgések` rész egy újrafelhasznált,
    számozott katalógusból való (pl. "31. A VÉRTANÚKRÓL"), nem az adott ünnepre írt egyedi
    szöveg, a `propria` értéke `"szentek könyörgéseiből"`.
  - **Közös mise**: a szentnél hiányzó, közösből kitöltött tételnél a közös mise neve (lásd
    fent, "Közös misék"; az ünneplés ugyanilyen nevű mezője a választható misék listája).
- **`kezdőének`, `áldozási ének`**: a `text` csak az ének szövege; a végén álló bibliai
  hivatkozás a `ref` mezőben van, a "Vö." előtaggal együtt, ha volt (pl.
  `"ref": "Vö. Zsolt 22,5"`). A "Misekönyv N. oldal" előtag nincs az adatban. Ha több ének
  közül lehet választani ("vagy"), az alternatíva-lista (két-három part egy tömbben, mint más
  alternatíváknál); az egyes énekek `cause` mezője mondja meg, mikor szól (pl. `"A évben"`,
  `"Reggeli misén"`), ha van ilyen. A weben mindegyik ének látszik, köztük piros "vagy".
- **`prefáció`** (T-4): a forrásban (`readings/*.json`) mezőkre bontva áll, minden mező
  elhagyható, ha nincs:
  - `title`: a prefáció címe sorszámmal (pl. `"II. adventi prefáció"`);
  - `subtitle`: a téma-sor (pl. `"Kettős várakozás Krisztusra"`);
  - `page`: a misekönyv oldala **szövegként** (pl. `"428"`, `"447–454"`, `"440; ünnepélyes
    dallammal 1066"`);
  - `usage`: mikor szokás mondani (pl. `"A következő prefációt december 17-e és 24-e közötti
    időszaki misékben mondjuk..."`);
  - `text`: a prefáció törzse. A **kimenetben** az állandó bevezető párbeszéd ("Az Úr legyen
    veletek ... Méltó és igazságos.") a `text` **elejére** kerül (a generátor teszi hozzá,
    `lib.part_processor.restore_preface_dialogue`; a forrásban nincs benne), így a régi
    fogyasztók (KAPP) ugyanazt kapják, mint korábban - a fejléc-adatok viszont már külön
    mezőben vannak, nem a `text`-ben.
  - **Csak címes tétel** (T-5, #69): a prefációk a forrásban közös katalógusból
    (`readings/prefaciok.json`) töltődnek, a kimenet mégis teljes tétel. Ha egy hivatkozott
    prefáció még nincs feltöltve a katalógusba, a tételnek nincs `text`-je, csak `title`
    (és esetleg `page`). Ahol a misekönyv több közül enged választani (pl. Évközi I-VIII.),
    ott annyi külön tétel van, ahány a választható prefáció (alternatíva-lista).
  - Ha egy napon két prefáció közül lehet választani, az alternatíva-lista (két part egy
    tömbben), mint más alternatíváknál.
- **`szertartás`**: a rendhagyó napok saját szertartási szövege a Misekönyvből (hamvazás,
  barkaszentelés, gyertyaszentelés, a papi ígéretek megújítása, lábmosás, hódolat a kereszt előtt,
  a húsvéti vigília részei stb.). Mezői: `title` (mindig kitöltött, ezt érdemes fejlécnek
  kiírni, mint az `info`-nál) és `text`. A `parts`-ban a liturgia szerinti helyén áll, egy napon
  több is lehet. Aki nem akarja megjeleníteni, a `short_title` alapján kihagyhatja.
  A `text` egyszerű HTML: `<i>` = rubrika (a könyvben piros), `<b>` = alcím, `<br>` = sortörés,
  két `<br>` egymás után = új bekezdés.
- **`egyetemes könyörgések` nagypénteken**: a tíz ünnepélyes könyörgés egyetlen `text`, a fenti
  jelöléssel; `intro`, `prayers` és `outro` itt nincs.
- **`title`**: a kulcs minden részen ott van, de lehet `null` (pl. `könyörgés`, `zsoltár`).
- **`egyetemes könyörgések`**: a lapos `text` mező mellett (visszafelé kompatibilitásért) a
  szerkezetes forrás is megvan: `title` (a könyörgés-csoport neve), `intro` (a pap bevezetője),
  `prayers` (a számozott kérések tömbje, "Hívek: ..." válasz nélkül - az mindig ugyanaz a fixen
  beépített formula), `outro` (a záró könyörgés, "Ámen" nélkül).

## Liturgikus szezonok (`season`)

| ID | Megnevezés | Kötet |
|----|------------|-------|
| 0-1 | Advent I-II | I |
| 2-4 | Karácsony, Karácsony nyolcada, Karácsony II | I |
| 5 | Évközi idő | III |
| 6 | Nagyböjti idő | II |
| 7-9 | Húsvét előtti napok, Húsvét nyolcada | II |
| 10-11 | Húsvéti idő I-II | II |

## Ünnepek rangja (`level`)

| Level | Típus | Olvasmányok |
|-------|-------|------------|
| 1-4 | Főünnep | Saját |
| 5-8 | Ünnep | Saját |
| 9 | Emléknap | Saját |
| 10-12 | Kötelező emléknap | Köznapok + saját (választható) |
| 13 | Köznap | Szezonhoz kötött köznapok |

## Liturgikus szín (`colorId`)

| ID | Szín |
|----|------|
| 1 | Piros (mártírok, adventus) |
| 2 | Fehér (ünnepek, karácsony) |
| 3 | Zöld (évközi idő) |
| 4 | Lila (nagyböjt, advent) |
| 5 | Rózsaszín |
| 6 | Fekete (gyászmise) |
| 7 | Lila\|Fekete (Halottak napja) |
| 8 | Lila\|Fehér (Nagycsütörtök) |
| 9 | Rózsaszín\|Lila (Advent 3. vasárnap, nagyböjt 4. vasárnap) |

A `colorText` a `|`-vel elválasztott osztott színeknél is ugyanígy adja
vissza mindkét felet (pl. `"lila|fekete"`) - a frontend ezeket egy
fele-fele gradienssel jeleníti meg, nem csak az elsőt.

## Bűnbánati nap (`dayOfPenance`) és "pro populo" nap (`proPopulo`)

Mindkettő a **napot** jellemzi, nem az egyes ünneplést - minden
celebration-ön ugyanazt az értéket hordozza (`dayOfPenance` a
celebration objektumon, `proPopulo` a `date` objektumon), tehát a
frontendnek nem ünneplésenként, hanem naponta egyszer kell megjelenítenie.

| `dayOfPenance` | Jelentés |
|----|------|
| 0 | nem bűnbánati nap |
| 1 | bűnbánati nap (közönséges péntek) |
| 2 | hústilalmi nap (nagyböjti péntek) |
| 3 | szigorú böjti nap (nagypéntek vagy hamvazószerda) |

Forrás: CIC 1249-1253; a Magyar Katolikus Püspöki Kar 1966. XII. 13-i
rendelkezése (vö. Bűnbánat és Oltáriszentség Szertartáskönyv, Budapest
1976, 318.).

A pénteki bűnbánat alól csak **főünnep** (`level` 1-4) és **ünnep**
(`level` 5-8) old fel, valamint egy fix kivétel-lista (febr. 2., márc.
25., máj. 1., aug. 20., szept. 8., dec. 24., dec. 31., okt. 23. -
egyházi és világi ünnepek, amikor felmentés van a bűnbánat alól).
**Emléknapon** (`level` 9) és **kötelező emléknapon** (`level` 10-12) a
péntek bűnbánati jellege megmarad, még ha a nap rangja a köznapnál
magasabb is - lásd `lib.data_transformer.dayOfPenance` docstringjét a
pontos indoklásért.

`proPopulo` igaz vasárnap és a magyarországi parancsolt ünnepeken (jan.
1., jan. 6., aug. 15., nov. 1., dec. 25.) - ezeken a napokon a
plébánosokra (és a jog szerint érintettekre) nézve kötelező a "pro
populo"/"ad intentionem Ordinarii" mise bemutatása (CIC 534.). Forrás:
`lib.data_transformer.isProPopuloDay`.

## GY/V jelölések (`massRules`)

A nap gyászmise (`gy`) és rituális / különféle alkalmakra szóló / votív
mise (`v`) szintje, 0-3 között, a kisebb a szigorúbb. Szabályozás: RMÁR
372., 373-374., 376., 380-381. A besorolást a nap **első** ünneplése adja, a
szabadon választható emléknapok a köznap jelölését nem változtatják. Forrás:
`lib.gyv_processor`.

| Jelölés | Napok |
|---|---|
| GY0 V0 | parancsolt főünnepek; advent, nagyböjt, húsvét vasárnapjai; nagycsütörtök és a Szent Háromnap |
| GY1 V0 | nem parancsolt főünnepek; halottak napja; hamvazószerda; nagyhét hétfő-szerda; húsvét nyolcada |
| GY1 V1 | ünnepek; karácsony és az évközi idő vasárnapjai |
| GY2 V1 | advent köznapjai dec. 17-24.; karácsony nyolcada alatti köznapok; nagyböjt köznapjai |
| GY2 V2 | (kötelező) emléknapok; advent köznapjai dec. 16-ig; karácsonyi idő köznapjai jan. 2-től; húsvéti idő köznapjai |
| GY3 V3 | évközi köznapok |

## Még hiányzó / kiszámolandó adat

Ami a jelenlegi forrásból (lásd DEVELOPMENT.md "Adatforrások") még nem
állítható elő, vagy csak részben:

- **Prefáció-hivatkozás** a saját prefáció nélküli napokon (melyik
  időszaki prefáció jár).
- **Zsoltár strukturált alakja**: az akcentusjelek, a `*` és a `†` adatként,
  nem `<u>`/`<sup>` HTML-ként.
- **`comunia` címke a part-okon**: a celebration `comunia` mezője (mely
  "közösökből" meríthet az ünnep, pl. "vértanú férfi", "lelkipásztorok –
  püspökök") felsorolja a lehetőségeket, de a könyörgés/felajánló
  könyörgés/áldozás utáni könyörgés/hívek könyörgése part-jain nincs
  jelölve, melyikhez tartoznak - ez kézi adatmunka a `readings/` alatt.
- A nyomtatott egyházi direktórium további mezői, ha egyszer közelíteni
  akarjuk: zsolozsma-részletek (Oi., Ed., Bi.), az eucharisztikus ima
  megkötései, búcsúk, "idén elmarad" megjegyzések, parancsolt ünnep
  jelzése, gyertya- és virágszámok.
