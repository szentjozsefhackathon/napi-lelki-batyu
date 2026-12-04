# generate.py konzolkimenet tisztítása + CI job summary a figyelmeztetésekről

> Állapot: kész · 2026-12-04 (két utólagos finomítással kiegészítve)

## Cél

A `generate.py` jelenleg soronként 1-3 db `\r`-rel "felülírt" state-et ír ki
(ReadingsId, OK, Write...), de mivel ezek különböző hosszúságúak és nem
pad-elik ki egymást, egy nap feldolgozása végül egy girbegurba,
olvashatatlan sorban landol. A hibák (`error()`) viszont jól is viselkednek
(newline-nal zárnak), csak dátum-kontextus nélkül, mert a korábbi `\r`-ek
már felülírták a dátumot, mire a hiba kiíródik.

Kész állapot:
- Sikeres nap feldolgozása: egyetlen, tiszta, felülírt progress-sor
  (nincs scrollback-szemét).
- Hiba/figyelmeztetés: megmarad a scrollbackben, és tartalmazza a dátumot.
- Futás végén: csoportosított összefoglaló (hányszor fordult elő melyik
  pontosan ugyanaz a hibaszöveg, milyen dátumokon).
- `readings/errors.txt` minden `generate.py`-futás elején kiürül, hogy
  mindig csak a LEGUTÓBBI futás problémáit tartalmazza (ne évekre
  visszamenőleg halmozódjon, ahogy most).
- A CI (`validate_igenaptar.py`, ami a `validate-pr.yml`/`static.yml`-ben
  fut) a commitolt `readings/errors.txt`-et is beolvassa, csoportosítva
  kiírja konzolra, és ha `GITHUB_STEP_SUMMARY` van beállítva (GH Actions),
  azt a job summary-ba is beleírja markdown-ban - tisztán informatív,
  nem buktatja el a buildet.

## Döntések

- **`readings/errors.txt` kiürül minden `generate.py`-futás elején**
  (felhasználóval megerősítve) - így a commitolt állapot és a CI summary
  mindig "mi a gond ebben a commitban"-t mutat, nem egy sosem fogyatkozó
  történelmi naplót.
- **A `reading_processor.py`-beli `ReadingsId: ...` debug-print törölve**,
  nem csak felülírva - semmi hasznos infót nem ad, csak zajt.
- **Egyetlen progress-sor naponta**, nem kettő (dátum-sor + write-sor
  külön) - a `writeDataFormattedJSONfile`-ban megjelenő "Write
  napi_batyuk/{date}.json... OK" sor szolgál progress-indikátorként is,
  mert már eleve tartalmazza a dátumot. A korábbi külön dátum-print és a
  celebration-önkénti `\r`-ek törölve.
- **`writeDataFormattedJSONfile` új `overwrite: bool = False` paramétere**:
  ha `True`, a siker-sor `\r`-rel (kipaddelve) zár, nem newline-nal. A
  napi fájlok írásánál `overwrite=True`, az évi összesítőknél/
  `igenaptar.json`-nál marad a jelenlegi (newline, mert ezek ritkák és
  jó, ha látszanak egy checkpontként).
- **Dátum-kontextus az `error()`-ban egy modulszintű "jelenlegi kontextus"
  változóval** (`error_handler.set_context(date_iso)`), nem az összes
  `reading_processor`/`data_transformer` hívás módosításával - a
  `generate.py` a napi ciklus elején állítja be, az `error()` automatikusan
  elé teszi az üzenetnek.
- **`error()` mindig tiszta sorra ír** (előbb kitörli az esetleg ott lévő
  `\r`-es progress-maradékot), így egy hiba sosem keveredik a progress-
  szöveggel.
- **In-memory gyűjtés az `error_handler`-ben** (`_collected_errors` lista,
  `(dátum, szöveg)` páronként) a futás végi összefoglalóhoz - nem kell
  újra megnyitni/parse-olni az `errors.txt`-et a saját összefoglalóhoz.
- **Csoportosítás pontos szövegegyezés szerint**, nem fuzzy/regex-alapú
  kategorizálás - egyszerű, robusztus, és a valóságban is hasznos (pl. ha
  ugyanaz a hiányzó olvasmánykód minden évben ugyanazon a napra esik,
  egy csoportba kerül, dátumlistával).
- **A CI summary ugyanezt a csoportosítási elvet követi**, az
  `errors.txt` sorait a `"{timestamp} -- {szöveg}"` formátumból
  regex-szel kibontva, majd a dátum-kontextus prefixet is levágva a
  csoportosító kulcsból (de a dátumlistában megtartva).
- **A CI summary sosem buktatja el a buildet** - tisztán informatív lépés,
  nem változik az `error_count`/exit code logika.

### Utólagos finomítás 1: kategória szerinti csoportosítás (nem pontos szövegegyezés)

A felhasználó konkrét példákkal kérte, hogy a csak a kódban/névben
különböző, de egyébként ugyanolyan FAJTA hibák (pl. "Ez az olvasmánykód
(X) hiányzik..." bármilyen X-re) egy csoportba kerüljenek, "{dátum}
{részlet}" páronként felsorolva, ne külön 1x csoportokként szóródjanak
szét. Megoldás: `lib/error_handler.py`-ban `_KNOWN_ERROR_PATTERNS` (a
kódban lévő konkrét error()-sablonokhoz regex + kategória-címke +
részlet-formátum), `_generalize_message()` (ismert sablon, vagy
általános heurisztika: az első idézőjeles/zárójeles rész a "részlet"),
és `summarize_errors()` (csoportosítás + dátum szerinti rendezés
csoportonként). Ezt a `generate.py` és a `validate_igenaptar.py` is
ugyanonnan hívja (nincs duplikált logika). `format_error_group()`
dönt soronkénti (ha van részlet) vagy egysoros (ha csak dátumok)
megjelenítésről.

### Utólagos finomítás 2: `error()` alapesetben nem ír azonnal konzolra

A felhasználó megkérdezte, biztonságos-e elhagyni a menetközbeni azonnali
konzol-kiírást, csak a futás végi összefoglalóra hagyatkozva. Válasz:
igen, mert a fájlba írás és az in-memory gyűjtés továbbra is mindig
megtörténik - csak a kritikus (`exit_with_error`) esetben kell azonnal
látni, mert utána a program leáll. Megoldás: `error()` új
`print_immediately: bool = False` paramétere; `exit_with_error()`
`print_immediately=True`-val hívja. A ~10 meglévő `error(...)` hívást a
kódban (reading_processor.py, part_processor.py) nem kellett módosítani.
Bónusz: mivel a nem-azonnali hibák már nem szakítják meg a progress-sort,
a konzolon a teljes futás alatt egyetlen, folyamatosan frissülő sor
látszik, a végén egyből jön az összefoglaló.

### Utólagos finomítás 3: checkpont-sor a napi fájlok után

A felhasználó jelezte, hogy mivel minden napi írás felülírja az előzőt
(`overwrite=True`), a scrollbackben/log fájlban semmi nyom nem marad
arról, hogy a `napi_batyuk/` egyáltalán feltöltődött egy évre. Megoldás:
a napi ciklus után egy megmaradó (newline-os) sor:
`Write napi_batyuk/{year}-MM-DD.json ({nap szám} nap)... OK` -
`{year}-MM-DD.json` szándékosan egy minta-szerű, nem valódi fájlnév,
jelezve, hogy ez az összes napi fájlra vonatkozik.

## Checklist

- [x] `lib/error_handler.py`: `set_context()`/`_current_context`,
      `error()` a kontextust elé teszi és előbb tiszta sorra ugrik
      (`\r` + padding + `\r`), `_collected_errors` lista +
      `get_collected_errors()`, `reset_error_log()` (kiüríti a fájlt és a
      listát).
- [x] `lib/file_handler.py`: `writeDataFormattedJSONfile` új `overwrite`
      paraméterrel - sikeres írásnál `\r`+padding (120 karakterre), ha
      `overwrite=True`, egyébként a jelenlegi newline-os viselkedés.
- [x] `lib/reading_processor.py`: a `ReadingsId: ...` debug-print sor
      törölve (a felesleges `import sys`-szel együtt).
- [x] `generate.py`: a napi ciklusban a dátum-print és a celebration-
      önkénti `\r`-es print-ek törölve; `error_handler.set_context(date_iso)`
      hívás a nap elején (és `set_context(None)` az évi összesítők előtt);
      a napi fájl mentése `overwrite=True`-val; a futás legelején
      `error_handler.reset_error_log()`; a futás végén (a "Done!" előtt)
      `printErrorSummary()` - csoportosított összefoglaló
      (`get_collected_errors()` alapján, szöveg szerint csoportosítva,
      dátumlistával, darabszám szerint csökkenő sorrendben). Mellékesen
      a felesleges `import json` is törölve.
- [x] `validate_igenaptar.py`: új `print_error_log_summary()` lépés (7.),
      ami beolvassa a `readings/errors.txt`-et (ha létezik és nem üres),
      regex-szel kibontja az üzeneteket (`_parse_error_log`), csoportosítja
      (`_group_error_log_entries`, a dátum-kontextus prefixet levágva a
      kulcsból, de megtartva a dátumlistában), konzolra kiírja csökkenő
      darabszám szerint; ha a `GITHUB_STEP_SUMMARY` env var beállítva,
      ugyanezt markdown-ban appendeli abba a fájlba is. Új `--errors-log`
      CLI argumentum. A lépés sosem állítja az `error_count`-ot.
- [x] Teljes lokális végpróba: `generate.py` teljes futása (2025-2027,
      meglévő cache-szel) - a konzol raw kimenetét `cat -v`-vel
      ellenőriztem: minden napi "Write...OK" sor valóban `\r`-rel zár
      (padding-gel), hiba esetén az `error()` előbb törli a sort, majd
      dátummal ellátott, maradó sort ír; a futás végén 67 figyelmeztetés
      csoportosított összefoglalója jól olvasható (pl. "3x: ... (2025-09-22,
      2026-09-22, 2027-09-22)" - ugyanaz a hiányzó olvasmánykód minden
      évben ugyanarra a napra esik). `readings/errors.txt`: 67 sor, mind a
      mai futásból (a korábbi, évekre visszamenőleg halmozódott ~1500
      sor megszűnt). `validate_igenaptar.py` lefuttatva: a 7. lépés
      ugyanazt a 67/26-os csoportosítást adja; `GITHUB_STEP_SUMMARY`-t
      egy ideiglenes fájlra állítva a markdown helyesen beleíródott; üres
      és nem létező `--errors-log`-gal is hibátlanul futott (nem ír semmit,
      nem crashel).

- [x] `lib/error_handler.py`: `_KNOWN_ERROR_PATTERNS`, `_generalize_message()`,
      `summarize_errors()` (régi exact-match csoportosítás helyett),
      `format_error_group()`. `generate.py` és `validate_igenaptar.py`
      mindkettő ezt hívja (a `validate_igenaptar.py` saját
      `_group_error_log_entries()`-e törölve) → kész, ha: egy teszt
      (2 különböző kódú "olvasmánykód hiányzik" + 2 különböző "köznapi
      olvasmányok nem találhatók" bejegyzéssel) egy-egy közös csoportba
      kerül, "{dátum} {részlet}" páronként, dátum szerint rendezve.
- [x] `lib/error_handler.py`: `error()` új `print_immediately: bool =
      False` paramétere (alapértelmezésben nem ír konzolra, csak naplóz +
      gyűjt); `exit_with_error()` `print_immediately=True`-val hívja →
      kész, ha: egy sima `error("x")` hívás nem ír a konzolra, de
      bekerül a fájlba és a gyűjteménybe; `exit_with_error("x")` azonnal
      kiír és leáll.
- [x] `generate.py`: a napi ciklus után egy megmaradó checkpont-sor
      (`Write napi_batyuk/{year}-MM-DD.json ({nap szám} nap)... OK`) →
      kész, ha: egy teljes futás után a scrollbackben évente látszik
      egy ilyen sor, közvetlenül az évi összesítők előtt.
- [x] Végpróba a finomításokkal: `generate.py` teljes futása - a konzol
      a teljes futás alatt egyetlen, folyamatosan frissülő sor (nincs
      megszakító hibasor), a végén 67 figyelmeztetés 6 kategóriába
      csoportosítva, dátum szerint rendezve, a részletes csoportok
      soronként, a tiszta-dátum csoportok egy sorban; `readings/errors.txt`
      továbbra is mind a 67 bejegyzést tartalmazza (a fájl-naplózás nem
      függ a konzol-kiírástól); `exit_with_error` külön tesztelve:
      azonnal kiír és leáll.

## Nyitott kérdések

Nincs - a fő döntés (errors.txt kiürítése) megerősítve a felhasználó által.

## Teendők a felhasználónál

- Semmi külön teendő.
