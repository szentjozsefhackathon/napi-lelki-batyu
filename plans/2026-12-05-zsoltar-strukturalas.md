# Zsoltár részek strukturálása (response/responseRef/tone/verses)

> Állapot: kész · 2026-12-05

## Cél

Az `readings/*.json`-ban (olvasmanyok, szentek, vasA/B/C, custom) a
`"zsoltár"` short_title-ű part-ok `"teaser"`/`"text"` nyers HTML-blobja
helyett strukturált mezők kerülnek:

- `"response"`: a visszatérő antifóna/válasz szövege (a `"Válasz:
  <b>...</b>"` tartalma, HTML jelölőkkel - pl. `<u>` hangsúlyjelek -
  együtt)
- `"responseRef"`: a válasz melletti versszám-jelző, ha van (pl. `"Vö.
  8a. vers."`, `"1. vers."`, `"Zsolt 39,5a"`) - `null`, ha nincs
- `"tone"`: a gregorián tónus (pl. `"5"`, `"4 g"`, `"1
  D<sup><small>2</small></sup>"`) - `null`, ha nincs
- `"verses"`: lista, minden eleme egy "Előénekes:"/"E:" blokk nyers
  szövege (a 2 félsoros versszak, belső `<br>`-vel, ha eredetileg is 2
  soros volt) - a visszatérő "Hívek:"/"H:" válasz-sorokat NEM tároljuk,
  azokat a generálás építi vissza
- `"teaser"` és `"text"` kulcs **törölve** (ugyanaz a döntés, mint az
  alleluja-munkánál - lásd [[2026-12-05-alleluja-tonus-ref-szetszedese]])

A generálás (`lib/part_processor.py` `generate_psalm_text`) a
`response`+`responseRef`+`tone`+`verses`-ből újraépíti a `"text"`-et,
**a valós, ma használt `"Hívek:"/"Előénekes:"/"E:"/"H:"` jelölésekkel**
(a függvény jelenleg hibásan `"V:"/"E:"`-t épít, ez javítandó).

Kész állapot: mind a 6 readings-fájlban minden zsoltár part át van
alakítva (vagy egyenként átnézett kivétellel kihagyva), és a
`generate.py` a visszaépített szöveggel ugyanazt (vagy tudottan csak
normalizált/javított) tartalmat adja, mint korábban.

## Döntések

- **`"responseRef"` külön mező** (nem olvad bele a `tone`-ba vagy a
  `ref`-be) - a felhasználó döntése.
- **Egyben az összes 1001 bejegyzés, nem pilóta** - a felhasználó
  döntése, mert az alleluja-mintájú iteratív dry-run/self-check
  megbízhatónak bizonyult.
- **A meglévő 22, már `"answer"`/`"verses"` mezőkkel rendelkező
  bejegyzés is átnevezésre kerül** (`"answer"` → `"response"`), a
  korábbi "mindenütt egységes elnevezés" elv alapján (lásd az
  "egyetemes könyörgések" átnevezést).
- **A `generate_psalm_text` függvény javítva** a valós `"Hívek:"/
  "Előénekes:"/"E:"/"H:"` konvencióra (a jelenlegi `"V:"/"E:"` csak 22
  bejegyzésnél volt használva, és soha nem egyezett a nyers adat 979
  többi előfordulásával).
- **A tónus-kinyerés a `split_alleluja_tonus.py` logikáját
  újrahasznosítja** (szám + opcionális betű/D-jelölés + "tónus" szó) -
  ugyanazok a formátum-variánsok jönnek elő itt is.
- **Nem illeszkedő esetek** (a 17, "Válasz:" nélküli teaser, és minden
  egyéb váratlan forma) egyenként átnézve, kézi kivételként vagy
  szándékosan kihagyva - mint az alleluja 5 összetett eseténél.

## Checklist

- [x] Felmérés: hány zsoltár part van összesen (1001), hány van már a
      célformában (22), a `teaser`/`text` minta-diverzitás átnézése
      (40 véletlen minta) → kész.
- [x] Pontos split-parser megírása (`split_zsoltar.py`, projekt gyökér)
      → kész: dry-run self-teszt az összes 1001 bejegyzésen, 959/981
      (97,8%) elsőre illeszkedik; a maradék hibákból (195 unmatched a
      durva első kísérletnél) kiderült egy FONTOS, eredetileg nem várt
      minta: 176 bejegyzésben van egy "Vagy: Alleluja. N. szám."
      alternatíva is a válasz(ok) mellett (évszak szerint egyszerű
      "Alleluja" is énekelhető a teljes antifóna helyett) - ezt a
      felhasználóval megbeszélve `"alleluiaValasz": true/false` bool
      mezőként tároljuk (a szám redundáns, a tone-ból vezethető le).
- [x] A nem illeszkedő esetek egyenkénti átnézése → kész: 20 maradt
      (7 üres mező, 7 valódi két-alternatívás összetett zsoltár
      "<i>vagy</i>" jelzéssel, 3 "Szent István Társulati Biblia"
      jelölés nélküli stílus a custom.json-ban, 2 verscím-számozott
      kantikum Válasz/Hívek szerkezet nélkül, 1 "Előénekes:"-sel
      félrejelzett fejsor egy belső szöveg-ellentmondással) - mind
      szándékosan kihagyva, változatlan `teaser`/`text` formában.
- [x] Éles futtatás mind a 6 `readings/*.json`-on → kész: 959 split +
      15 átnevezés (`answer`→`response`), 20 kihagyva. Egy apró hibát
      is találtam és javítottam közben: a 22 régi (`answer`-ről
      átnevezett) bejegyzésnél elsőre nem állt be az
      `alleluiaValasz: false` alapérték - utólag pótolva mind a 22-nél.
- [x] `generate_psalm_text` javítása a valós `"Hívek:"/"Előénekes:"/
      "E:"/"H:"` konvencióra, `responseRef`+`tone` visszaillesztése, és
      az `alleluiaValasz` esetén a "Vagy: Alleluja. N. szám." sorok
      visszaépítése (a szám a tone-ból levezetve) → kész, minipróbával
      és valós bejegyzésekkel ellenőrizve - a visszaépített szöveg
      tartalmilag megegyezik az eredetivel (csak a kisebb,
      szándékos normalizálások - pl. felesleges dupla sortörés,
      szóköz-nélküli sortörés-működ javítva).
- [x] `generate.py` teljes futtatása és a kimenet összevetése → kész:
      nincs új hiba/warning (19, változatlan), a `git diff` a zsoltár
      részeken csak a várt normalizálásokat mutatja.

## Nyitott kérdések

- Nincs - mindkét döntés (responseRef mező, teljes kör) megvalósult, és
  a közben felfedezett "Vagy: Alleluja" eset is lezárva.

## Teendők a felhasználónál

- A nem illeszkedő esetekről (ha lesznek) egyenkénti döntés, ahogy az
  alleluja-munkánál is történt.
