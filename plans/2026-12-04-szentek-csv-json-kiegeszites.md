# szentek.csv → szentek.json ideiglenes kiegészítő script

> Állapot: folyamatban · 2026-12-04

## Cél

A `readings/szentek.json` kézzel finomított, ezért a meglévő
`generateparts.py` (ami a teljes fájlt felülírná a CSV-ből) nem
futtatható biztonságosan rá. Kész állapot: egy ideiglenes script, ami a
`sources/szentek.csv`-ből **csak azokat a dátumokat** illeszti be a
JSON-ba, amik ott **egyáltalán nem léteznek még** (nincs ütközés,
semmit nem ír felül), és három riportot ad:
- mit illesztett be automatikusan
- mely CSV-sorok dátuma már foglalt a JSON-ban (kézi döntés kell)
- mely JSON-bejegyzéseknek nincs CSV-megfelelője (árvák)

## Előzetes elemzés (már elvégezve)

- A CSV dátum-mezője esetenként betű-utótagot kap (`01-20b`, `01-20c`)
  több egy-napos szent esetén - a `generateparts.py` ugyanazzal a
  regexszel (`^(\d{2})-(\d{2})([a-z]{0,1})$`) ezt leveszi, a kanonikus
  kulcs mindig a sima `MM-DD`.
- 274 CSV sor, ebből 267 pontosan megvan a JSON-ban (dátum+név egyezik).
- Csak **3 CSV-sor dátuma (`04-08`, `06-07`, `06-16`) hiányzik teljesen**
  a JSON-ból - ezek biztonságosan automatikusan beilleszthetők.
- **4 CSV-sor dátuma már foglalt** a JSON-ban (pl. `05-23`, `12-04`) -
  ezek jellemzően mozgóünnepek (amik a JSON-ban már egy szemantikus
  kóddal, pl. `PUNK01`, `AHUS105Pentek`, szerepelnek, nem dátummal) vagy
  tartalmi eltérések - automatikus beillesztésük duplikátumot
  hozhatna létre, ezért csak riportba kerülnek.
- **5 JSON-bejegyzésnek nincs CSV-megfelelője** - ebből 3 nem
  dátum-formátumú kulcs (`PUNK01`, `AHUS105Pentek`, `HUS106Szombat` -
  valószínűleg szándékos), 2 pedig valódi dátum-kulcs (`03-25`,
  `12-04`).
- A felhasználó megerősítette: csak az üres kulcsokat töltse fel
  automatikusan; a többit kézzel nézi át (akár a CSV-t írja át).

## Döntések

- **Csak teljesen üres (JSON-ban nem létező) dátum-kulcsra illeszt be
  automatikusan** - biztonságos, sosem hoz létre duplikátumot vagy ír
  felül kézzel finomított tartalmat. Minden más eset csak riportba
  kerül, a fájl nem módosul azon a kulcson.
- **A konverziós logika (CSV sor → `parts`) megegyezik a
  `generateparts.py` "szentek" ágával** - ugyanaz a `part_processor.
  partFromReading`/`partFromPsalm` hívás, ugyanaz a mezőleképezés
  (`elsoolv`→olvasmány, `zsoltar`→zsoltár, `masodikolv`→szentlecke,
  `alleluja`, `evangelium`) - konzisztens eredmény, nem kell újra
  kitalálni a formátumot.
- **A script a repo gyökerébe kerül** (`merge_szentek.py`,
  `generateparts.py` mellé), nem a scratchpadba - mert importálnia
  kell a `lib` package-et, és a felhasználó szerint "még kell", nem
  egyszeri futás. Ideiglenes - a végén megkérdezem, töröljük-e.
- **A riportok csak konzolra írnak** - a darabszám kicsi (3+4+5), nem
  kell külön fájl.
- **A duplikált CSV-dátumok** (pl. két sor `05-23`-ra) a
  `generateparts.py`-hoz hasonlóan listává alakulnak, ha mindkettő új
  (jelenleg nem fordul elő a 3 biztonságos esetben, de a kód kezeli).

## Checklist

- [x] Előzetes elemzés (CSV betöltés, dátum-normalizálás, (dátum,név)
      páronkénti összevetés a JSON-nal) - lásd fent.
- [ ] `merge_szentek.py` megírása: CSV betöltés, dátum-normalizálás
      (generateparts.py regexével), csoportosítás kanonikus dátum
      szerint, a JSON betöltése, minden csoportra: ha a dátum-kulcs
      nincs a JSON-ban → konvertálás + beillesztés; ha van → riportba
      → kész, ha: a script hibátlanul lefut, és a három riport
      megjelenik konzolon.
- [ ] A módosított `readings/szentek.json` mentése (csak a 3 új
      dátummal bővülve, minden más byte-azonos) → kész, ha: egy `git
      diff` csak a 3 új kulcs hozzáadását mutatja.
- [ ] Futtatás és a riportok átnézése a felhasználóval → kész, ha: a
      felhasználó látta a három listát (beillesztett/foglalt-dátumú/
      árva) és eldöntötte, mi legyen a CSV-vel.
- [ ] Döntés a `merge_szentek.py` sorsáról (törlés most, vagy marad
      még egy körre) → kész, ha: a felhasználó válaszolt.

## Nyitott kérdések

- A JSON-ban már foglalt dátumú CSV-sorok (4 db) és az árva
  JSON-bejegyzések (5 db) pontos kezelése a felhasználónál marad - a
  script csak riportol, nem dönt.

## Teendők a felhasználónál

- A riportban szereplő "foglalt dátum" és "árva" esetek kézi átnézése,
  esetleg a `sources/szentek.csv` kézi javítása (ahogy jelezte).
