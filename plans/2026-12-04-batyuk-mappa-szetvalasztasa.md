# batyuk/ mappa szétválasztása: static/, napi_batyuk/

> Állapot: kész · 2026-12-04

## Cél

A `batyuk/` mappa kevert volt: 7 kézzel karbantartott frontend-fájl +
~1095 generált napi JSON + néhány évi összesítő egy kalapban. Cél egy
tisztább szétválasztás, úgy, hogy a GitHub Pages deploy eredménye (a
publikus URL-szerkezet) ne változzon:

- `static/` — a 7 kézzel karbantartott frontend-fájl (html/css/zip/readme)
  **+** a "nagy" generált fájlok: évi összesítők (`{year}.json`, `_simple`,
  `_index`) + `igenaptar.json` (ezeket a `generate.py` írja ide)
- `napi_batyuk/` — a napi fájlok egyesével (`{date}.json`, a bulk, ~1095 db)

A deploy (`static.yml`) a `napi_batyuk/*.json`-t bemásolja a `static/`
mellé feltöltés előtt, így a honlap URL-szerkezete nem változik.
Lokálisan **nincs szükség semmilyen egyesítésre vagy szkriptre**: a
`static/` mappa magában is elég egy sima `python -m http.server`-hez,
mert már tartalmazza a frontendet ÉS az összesítő JSON-okat is - csak a
konkrét napi nézet (`?date=...`) nem fog lokálisan adatot találni, ami
egy rövid README-megjegyzés, nem külön mechanizmus.

## Döntések

- **Nincs külön `batyuk/` mappa** - az eredeti terv ezt is bevezette
  volna a "nagy" összesítőknek, de a felhasználó jelezte, hogy egy
  lokális-tesztelési másolási lépés ("nem kis ár") felesleges komplikáció
  lenne. Egyszerűbb: a `generate.py` az összesítőket és az
  `igenaptar.json`-t egyenesen a `static/`-ba írja, a frontend mellé -
  így `static/` önmagában elég a legtöbb lokális teszteléshez, nincs
  szükség `serve.py`-ra vagy másolásra.
- **`napi_batyuk/` külön mappa a napi fájloknak** - ez a tényleges
  tömeg (~1095 fájl), a szétválasztás fő haszna, hogy a `static/` mappa
  listázásakor nem vész el bennük. Csak a deploy-hoz kell bemásolni a
  `static/` mellé (`cp napi_batyuk/*.json static/`), lokálisan nem.
- **`static/` a frontend-nek**, nem `frontend/` - a felhasználó ezt a
  nevet használta.
- **Nincs `serve.py`** - az eredeti terv ezt is bevezette volna két
  mappa (static/+batyuk/) egyesítésére, de mivel végül nincs külön
  `batyuk/`, ez feleslegessé vált. Lokális tesztelés: sima
  `cd static && python -m http.server`.
- **A régi, commitolt `batyuk/` tartalom szétmozgatva**: a 10 "nagy" fájl
  (`{year}.json`/`_simple`/`_index` × 3 év + `igenaptar.json`) → `static/`;
  a napi fájlok → `napi_batyuk/`; a 7 frontend-fájl → `static/`. Mindegyik
  `git mv`-vel, a történet megmaradt. A `batyuk/` mappa trackelt tartalma
  nullára ürült.

## Checklist

- [x] `generate.py`: a napi fájlok írása átírva `napi_batyuk/{date_iso}.json`-ra;
      az évi összesítők és az `igenaptar.json` írása átírva `static/...`-ra;
      a `napi_batyuk/` mappa létrehozása (`os.makedirs(exist_ok=True)`), ha
      még nem létezik.
- [x] `generate.py`: `cleanOldBatyukJsonFiles()` kiegészítve - a
      `static/*.json` és `napi_batyuk/*.json` fájlokat törli (a static/
      alatti nem-JSON frontend-fájlokat nem érinti, mert azok nem .json
      kiterjesztésűek).
- [x] A 7 statikus frontend-fájl + a 10 "nagy" generált fájl átmozgatása
      `batyuk/` → `static/`, a napi fájlok → `napi_batyuk/` (`git mv`).
- [x] `validate_igenaptar.py`: új `--napi-batyuk` argumentum
      (alapértelmezés: `napi_batyuk`); a napi fájl teljesség-ellenőrzés
      ezt a mappát nézi, az évi összesítők ellenőrzése az `--igenaptar`
      szülőmappáján (`static/`, új alapértelmezés: `static/igenaptar.json`).
- [x] `.github/workflows/static.yml`: egy lépés a "Validate" és az
      "Upload artifact" közé (`cp napi_batyuk/*.json static/`), az
      upload célja `static/`-ra változott (korábban `batyuk/`).
- [x] `.github/workflows/validate-pr.yml`: a lépés neve frissítve
      ("batyuk/" → "generated files"), a validálás a
      `validate_igenaptar.py` új alapértelmezéseivel fut, nincs más
      módosítás szükséges.
- [x] `README.md`: a "Frontend tesztelése lokálisan" szakasz
      egyszerűsítve - sima `cd static && python -m http.server`, + egy
      rövid megjegyzés, hogy a napi nézet (`?date=...`) lokálisan nem
      fog adatot találni.
- [x] `DEVELOPMENT.md` és `API.md`: a mappastruktúra és a maradék
      `batyuk/`-hivatkozások frissítve `static/`/`napi_batyuk/`-ra.
- [x] Teljes lokális végpróba: `generate.py` újrafuttatva a meglévő
      cache-szel - sikeresen írt a `napi_batyuk/` és a `static/` mappákba;
      `validate_igenaptar.py` → SIKERES (396 nap, minden napi fájl és évi
      összesítő megvan, 1 figyelmeztetés - meglévő, nem kapcsolódó
      olvasmányhiány); `cd static && python -m http.server` elindítva, a
      `naptar.html`, `2026.json` és `igenaptar.json` mind HTTP 200-at
      adott vissza a lokális szerverről.

## Nyitott kérdések

Nincs.

## Teendők a felhasználónál

- Semmi külön teendő - a szokásos `generate.py` + `validate_igenaptar.py`
  kör megy tovább, csak a kimeneti mappák változtak (`static/` +
  `napi_batyuk/`, nincs többé `batyuk/`).
