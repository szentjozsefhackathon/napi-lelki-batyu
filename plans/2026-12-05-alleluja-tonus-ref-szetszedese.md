# Alleluja/evangélium előtti vers: tónus + bibliai hely szétszedése

> Állapot: kész · 2026-12-05

## Cél

Az `alleluja` és `evangélium előtti vers` short_title-ű part-ok `text`
mezőjének végén lévő, a bibliai helyet és a gregorián tónust jelölő lezárás
(pl. ` Lk 4,18 – 7 b. tónus.`, `(Iz 55,6 – 8 G. tónus.)`) külön mezőkbe kerül:

- `"ref"`: a bibliai hely (pl. `"Lk 4,18"`), ha van
- `"tone"`: a tónus jelölés (pl. `"8 G"`, `"1 D<sup><small>2</small></sup>"`), ha van
- `"teaser"` kulcs **törölve** (nem `""` - lásd Döntések: ez a megoldás
  már létezik kész formában néhány bejegyzésben, azt a mintát követjük)
- `"text"`: csak a tiszta idézet, a záró hely+tónus jelölés nélkül

A generálás (`generate.py`) kimenete NEM változhat: egy új, a
`flatten_prayer_of_the_faithful`-hoz hasonló lépés a `text` végére
visszateszi a `ref`+`tone` részt, pontosan a jelenlegi formában.

Kész állapot: mind az 5 readings-fájlban (`olvasmanyok`, `szentek`, `vasA`,
`vasB`, `vasC`) a felismerhető alleluja/ev.e.vers part-ok szét vannak
szedve, a nem felismerhetők listázva és egyenként átnézve, és a
`generate.py` futtatása után a generált `napi_batyuk/`/`static/` kimenet
bájtra megegyezik a jelenlegivel (vagy a különbség csak a tudottan javított
hibákból adódik).

## Döntések

- **Mintázat-alapú, iteratív script, nem kézi szerkesztés.** ~700 part,
  522 egyedi végződés-forma — kézzel irreális. A script jelentést ad a nem
  illeszkedő esetekről, azokat egyenként nézzük át (ahogy a korábbi CSV-
  párosításoknál is).
- **Elválasztó felismerés:** a ref és a tónus között mindig van valamilyen
  whitespace (szóköz/tab/sortörés), gyakran "–" vagy "-" is — de a bibliai
  hely BELSEJÉBEN lévő verzió-tartomány kötőjele (pl. `12,31b-32`) sosem
  whitespace-szel körülvett. Ez különbözteti meg a két esetet.
- **A tónus formátuma normalizálva lesz** `"8 G"`, `"7 b"`, `"1 D<sup><small>2</small></sup>"`
  stílusban (szóköz a szám és betű között, a `<sup><small>` jelölés
  egységesítve — van `D<small><sup>2</sup></small>` variáns is, azt is erre
  hozzuk).
- **Ha nincs felismerhető tónus/ref a szöveg végén** (pl. bare `"Alleluja"`,
  `OrokFopap` néhány bejegyzése, `09-14`/`10-22`/`11-02` speciális esetek):
  a part változatlan marad, nem kap `ref`/`tone`/`teaser` mezőt. Ezeket a
  "Nyitott kérdések" vagy a checklist egy pontjában egyenként átnézzük.
- **A visszaállító lépés** (`text` végére `ref`+`tone` visszatevése
  generáláskor) a `lib/part_processor.py`-ba kerül, és a `generate.py`
  pipeline-jába ugyanott hívjuk meg, ahol a `flatten_prayer_of_the_faithful`-t.
- **`"teaser"` kulcs törölve, nem `""`.** Felfedezve, hogy néhány bejegyzés
  (pl. `olvasmanyok.json` → `NAB064CsutortokKrizma`) már a célformában van
  (short_title/text/ref/tone, `teaser` kulcs nélkül) - ezt a precedenst
  követjük minden bejegyzésnél, a felhasználó megerősítésével.
- **A már kézzel kész kivételek** (`EVK025Pentek` - elírt `tonus` kulcs;
  `OrokFopap` x3 a vasA/B/C.json-ban - `ref` már kitöltve, de `teaser`==`text`
  duplikátum, nincs tónus) csak tisztítást kapnak (teaser törlése, `tonus`→
  `tone` átnevezés), újra-parse-olás nélkül.

## Utólagos kiegészítés (2026-12-05, később a session-ben)

A felhasználó kérte: a generált kimenetben (`napi_batyuk/`/`static/`) legyen
`"teaser"` mező az alleluja/ev.e.vers part-okon, a tiszta szöveggel (ref/tone
nélkül) - ez pontosan a `restore_alleluja_tone_ref` hozzáfűzés ELŐTTI `text`
érték. Megoldás: a függvény a hozzáfűzés pillanatában (csak akkor, ha
valóban hozzáfűz - idempotens) `part['teaser'] = part['text']`-et állít be,
mielőtt a `text`-et kiegészíti. Azok a part-ok, ahol nincs `"tone"` kulcs
(pl. `OrokFopap`, vagy az 5 szándékosan kihagyott összetett eset), nem
kapnak `teaser`-t sem - ellenőrizve (script-tel, az összes generált fájlon:
nincs olyan `teaser`, amiben még "tónus" szó szerepelne).

## Checklist

- [x] Felmérés: hány alleluja/ev.e.vers part van az 5 fájlban, hány nem
      illeszkedik egy durva "van benne tónus szó" mintára → kész:
      `inspect_alleluja.py`/`inspect_alleluja2.py` lefutott, 522 egyedi
      végződés-minta összegyűjtve.
- [x] Pontos split-regex megírása (`split_alleluja_tonus.py`, projekt
      gyökér) → kész: token-alapú visszafelé-olvasó ref-kinyerés (bibliai
      könyv-rövidítés whitelist alapján, ld. `inspect_alleluja3.py`),
      self-teszt a `test_split_alleluja.py`-ban a teljes mintakészleten.
- [x] A nem illeszkedő esetek egyenkénti átnézése → kész: 9 eset volt,
      ebből 5-öt a `MANUAL_OVERRIDES` szótár (azonos szövegű, más napon
      meglévő teljes tónus-jelölésből következtetve) és 1-et a vessző/pont
      elírás regex-javítása oldott meg; 3 marad szándékosan kihagyva (ld.
      lejjebb).
- [x] A split script éles futtatása (fájlba írás) mind az 5
      `readings/*.json`-on → kész: lefutott, 700+ part szétszedve, a
      `teaser` kulcs törölve, `ref`/`tone` kitöltve, `text` a tiszta idézet.
- [x] Visszaállító lépés a `lib/part_processor.py`-ban
      (`restore_alleluja_tone_ref`) → kész: csak akkor fűzi hozzá a
      `ref`+`tone`-t a `text` végéhez, ha a `"tone"` kulcs LÉTEZIK a part-on
      (akár `null` értékkel is) - ez különbözteti meg a valódi szétszedett
      part-okat azoktól, ahol a `ref` csak kézzel kitöltött kísérő-adat,
      sosem volt hozzá tónus-jelölés a szövegben (pl. `OrokFopap`).
- [x] A visszaállító lépés bekötése a `generate.py` pipeline-ba → kész: a
      hívás mind a 4 helyen megtörtént, ahol a `flatten_prayer_of_the_faithful`
      (`lib/reading_processor.py`, parts+parts2, 2 blokk).
- [x] `generate.py` teljes futtatása és a kimenet ellenőrzése → kész, 4
      iterációban, 3 valódi hibát találva és javítva közben:
      1) `readings/custom.json` hiányzott a split-script `FILES`
         listájából (1 alleluja-part benne maradt szétszedetlenül, utána
         duplán kapta a visszaillesztést) → pótolva.
      2) Egyetlen `text` mezőbe írt, "Vagy:"/`<i>vagy</i>` jelzéssel
         összefűzött TÖBB alternatíva (mindegyiknek saját tónus-jelölése)
         a split scriptet megtévesztette (csak az utolsó tónust vágta le,
         a korábbi beágyazva maradt) → védelem: ha a `text`-ben 1-nél
         több "tónus" szó van, a script érintetlenül hagyja (lásd lejjebb,
         3 ilyen eset van most).
      3) A visszaállító lépés kezdetben minden `ref`-fel rendelkező
         part-hoz hozzáfűzött egy tónus-végződést, még ha a part SOHA nem
         is tartalmazott tónus-jelölést (pl. `OrokFopap` x3, ahol a `ref`
         csak kézzel bejegyzett kísérő-infó) → javítva: csak a `"tone"`
         kulcs megléte alapján dönt.
      Végeredmény: `git diff` az alleluja/ev.e.vers részeken kizárólag a
      várt, szándékos eltéréseket mutatja (zárójelek elhagyása, "–"
      egységesítés, tónus normalizálás) - duplikáció vagy hamis tónus-
      hozzáfűzés nincs (ellenőrizve script-tel az összes generált fájlon).

## Nyitott kérdések

- **Szándékosan kihagyva, nem lett szétszedve** (5 eset, mindegyik azért,
  mert egy `text` mezőben KÉT alternatíva van összefűzve, saját-saját
  tónussal, vagy nincs is tónus/ref):
  - `szentek.json` `10-22`: a text csak `"Alleluja"` - nincs mit szétszedni.
  - `szentek.json` `09-12`: két `<i>vagy</i>` alternatíva, mindkettő
    `"t."`-re rövidített tónus-jelöléssel (nem "tónus.").
  - `szentek.json` `11-02`: két `<i>vagy</i>` alternatíva, de egyikben
    sincs bibliai hely/tónus.
  - `olvasmanyok.json` `NAB063Szerda`: két, "Vagy:" szóval összefűzött
    alternatíva, mindkettő `"– 4 g. tónus."` végződéssel.
  - `vasC.json` `KAR01`: két, `<i>vagy</i>` jelzéssel összefűzött
    alternatíva, különböző ref/tónussal (`Kol 3,15a.16a – 5. tónus.` /
    `Vö. ApCsel 16,14b – 2. tónus.`).
  Mind az 5 esetben a part változatlan maradt (`teaser`+`text`, nincs
  `ref`/`tone`), a generálás kimenete is változatlan rájuk nézve - ha
  később ezeket is szét kell szedni, valószínűleg listává kellene alakítani
  a part-ot (két önálló alternatívára), ahogy más multi-alternatíva
  part-ok is listaként szerepelnek a readings/*.json-ban.
- `HUS074Csutortok` (olvasmanyok.json): a ref (`Jn 17,21`) szétválasztva,
  de a tónus száma hiányzik a forrásból, és nincs máshol azonos szövegű
  bejegyzés, amiből kiderülne - `"tone": null` maradt, a generált szöveg
  végén `"– tónus."` (szám nélkül) jelenik meg, pontosan úgy, mint a
  forrásban eredetileg. Ezt a felhasználó tudja csak kézzel kitölteni, ha
  ismeri a helyes tónust.

## Teendők a felhasználónál

- Ha ismert a `HUS074Csutortok` (olvasmanyok.json) helyes gregorián tónusa,
  azt kézzel be lehet írni (`"tone"` mező, jelenleg `null`) - script nem
  tudta kikövetkeztetni.
- Döntés az 5 szándékosan kihagyott, összetett (két alternatívás) esetről
  (ld. Nyitott kérdések) - most változatlanul maradtak, `teaser`+`text`
  formában.
- Döntés, mi legyen a `split_alleluja_tonus.py`-jal (a tényleges, újra
  futtatható eszköz, benne a `MANUAL_OVERRIDES` döntésekkel) - a tisztán
  eldobható vizsgáló/teszt-szkripteket (inspect/find/test) már törölve
  lettek. A projekt eddigi gyakorlata szerint a hasonló `merge_*`/`fix_*`
  scriptek a repo gyökerében maradtak és bekerültek a commitba.
