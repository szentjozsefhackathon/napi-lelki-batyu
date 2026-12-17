# GY/V jelölések (T-17) - a „GYV processzor"

> Állapot: kész (a nyomtatott kép kivételével) · 2026-12-17

## Cél

A direktórium-kártyán minden napnál ott legyen a nyomtatott direktóriumban
megszokott jelölés (pl. `GY1 V1`), kis `?` jellel, ami a „Mi ez?" lap
magyarázatára visz. A végén igaz lesz:

- a generált napi JSON minden napján van `date.massRules` (`gy`, `v`),
- a kártyán látszik, a `?` a magyarázatra mutat,
- a szabály egy helyen él (`lib/gyv_processor.py`), és egyezik a nyomtatott
  direktórium mintaoldalaival.

## A jelmagyarázat (forrás: a felhasználó által küldött táblázat + a todolist melléklete)

A jelölés a **napé**, nem az egyes ünneplésé. Szabályozás: RMÁR 372., 373-374.,
376., 380-381.

| Jelölés | Napok | Jelentés |
|---|---|---|
| **GY0 V0** | parancsolt főünnepek; advent, nagyböjt, húsvét vasárnapjai; nagycsütörtök és a Szent Háromnap | semmilyen gyászmise, rituális, votív vagy különféle alkalmakra szóló mise |
| **GY1 V0** | nem parancsolt főünnepek; halottak napja; hamvazószerda; nagyhét I. (hétfő-szerda); húsvét nyolcada alatti napok | temetési mise igen; rituális, votív, különféle nem |
| **GY1 V1** | ünnepek; karácsony és az évközi idő vasárnapjai | temetési és rituális mise igen; votív/különféle csak az ordinárius engedélyével, súlyosabb szükségben |
| **GY2 V1** | advent köznapjai dec. 17-24.; karácsony nyolcada alatti köznapok; nagyböjt köznapjai | gyászmise halálhír, temetés vagy első évforduló alkalmával; rituális mise igen; votív/különféle az ordinárius engedélyével |
| **GY2 V2** | (kötelező) emléknapok; advent köznapjai dec. 16-ig; karácsonyi idő köznapjai jan. 2-től; húsvéti idő köznapjai | gyászmise mint fent; votív/különféle a templomigazgató vagy a miséző pap megítélése szerint, komoly igény vagy lelkipásztori érdek alapján |
| **GY3 V3** | évközi köznapok | megemlékező gyászmisék is; votív és különféle alkalmakra szóló misék szabadon |

A **GY3 V3 napjait** a küldött táblázat nem sorolja fel, csak a nyomtatott
direktórium mintaoldala mutatja (2026. jan. 19-20., évközi köznap, „e"
emléknapokkal) - ez egy következtetés, a teszteknél külön figyeljük.

## Döntések

- **Új processzor: `lib/gyv_processor.py`**, a `credo_processor.py` mintájára:
  egy `main()` függvény a meglévő mezőkből (`level`, `season`, `dayofWeek`,
  `dateISO`) számol, nincs új adatforrás. Miért: ugyanaz a jel-készlet, nem
  hozunk be új réteget.
- **Nap-szintű mező: `date.massRules`** (`{"gy": 0-3, "v": 0-3}`), mint a
  `proPopulo`. A nap besorolását a **legelső (legmagasabb rangú)** ünneplés
  adja. Miért: a nyomtatott direktórium is napot jelöl; a szabadon választható
  emléknapok a köznap jelölését nem változtatják.
- **A szabályok sorrendje számít** (a szigorúbb nyer): parancsolt ünnep dátuma
  → advent/nagyböjt/húsvét vasárnapja → Szent Háromnap és nagycsütörtök →
  főünnep (rang 1-4) → ünnep (5-8) és karácsonyi/évközi vasárnap → „zárt"
  köznapok (szezon 1, 2, 6) → kötelező emléknap és „nyitott" köznapok
  (szezon 0, 3, 4, 10, 11) → évközi köznap. Miért: az advent dec. 17-24.
  köznapjai az adatban rang 9-re emelkednek, mégsem emléknapok, ezért a
  szezon előbb dönt, mint a rang.
- **A parancsolt ünnepeket dátum szerint** azonosítjuk (nem névvel), ugyanazt
  a halmazt használva, mint a `proPopulo` (`data_transformer`).
- **Frontend: a kártya jobb szélén, kis betűvel**; a `?` a „Mi ez?" lap új
  szakaszára (`#gy-v`) mutat. A naptár-nézetben nem jelenik meg.
- **Nem része (első körben):** az esti szentmise külön jelölése (a nyomtatott
  direktóriumban `Esti szentmise: GY1 V1`), a T-14 előeste-jelzéséhez
  kapcsolódik.

## Checklist

- [x] A jelmagyarázat megszerzése (GY2/V1/V2 sorok) → kész, a táblázat fent.
- [x] `lib/gyv_processor.py` → kész.
- [x] Tesztesetek: a nyomtatott direktórium 5 napja (2025-12-25 0/0,
      2025-12-26 1/1, 2026-01-18 1/1, 2026-01-19 és -20 3/3) és 27 további
      nap a jelmagyarázatból (advent, nagyhét, húsvét, halottak napja,
      zárt és nyitott köznapok, kötelező emléknap stb.) → kész, mind a 32
      egyezik (scratchpad `gyv_check.py`, csak olvas).
- [x] Bekötés `generate.py`-ba (`date.massRules`) → kész, a generátor
      figyelmeztetés nélkül lefutott, mind az 1095 nap kapott értéket.
- [x] `igenaptar-schema.json`, `API.md`, TS-típus → kész; a
      `validate_igenaptar.py` sikeres (a séma ellenőrzi a 0-3 tartományt,
      külön lépés nem kellett).
- [x] Kártya + „Mi ez?" szakasz (`#gy-v`) → kész, `npm run check` tiszta,
      képernyőképen megnézve (napi lap, heti nézet).
- [x] Todolist: T-17 átkerült a 4. szakaszba.
- [~] Nyomtatott kép ellenőrzése → **nem ellenőrzött**: a PDF-megjelenítő
      (`pdftoppm`) most nem elérhető; a `?` a `csak-kepernyon` osztályt kapja,
      így papíron csak a „GY1 V1" szöveg marad, de ezt nem néztem meg.

## Nyitott kérdések

- A GY3 V3 napjainak teljes körét nem tartalmazza a küldött táblázat (lásd
  fent) - ha a nyomtatott direktórium másképp mondja, a szabály egy sor.

## Teendők a felhasználónál

- A kész besorolás átnézése 3-4 olyan napon, amit jól ismersz a nyomtatott
  könyvből.
