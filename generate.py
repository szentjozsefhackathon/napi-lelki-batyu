"""
generate.py - Napi Lelki Batyú generátor.

Ez a főprogram a teljes napi lelki batyú generálásért felelős.
A feldolgozás lépései:

0. Zsolozsma naptár cache ellenőrzése MINDEN szükséges évre (a kért évek +
   a loadLocalSolemnities miatti szomszédos évek) - ha hiányzik vagy
   elavult, a program a feldolgozás elindítása előtt leáll, és megadja,
   mit kell kézzel letölteni (a breviar.sk Cloudflare-védelme miatt nem
   tölthető le automatikusan)
1. A static/ és napi_batyuk/ mappa korábbi JSON kimenetének törlése,
   hogy a régebbi futások/évek elavult fájljai ne halmozódjanak fel
   évről évre (a static/ alatti kézzel karbantartott frontend-fájlokat
   nem érinti)
2. Zsolozsma naptárának betöltése (breviarData_yyyy.json)
3. Readings mappában tárolt olvasmányok betöltése
4. Minden nap feldolgozása: ünnepek transzformálása, olvasmányok keresése
5. JSON fájlok generálása: napi fájlok a napi_batyuk/ mappába (a bulk,
   nem kerül a deploy-ba közvetlenül), évi összesítők és az
   igenaptar.json a static/ mappába (a frontenddel együtt)
6. Indexek építése a gyors kereséshez

Használat:
    python generate.py --year 2024
    python generate.py --year 2024 --do-next-year
    python generate.py --year 2024 --previous-years 2
"""

import argparse
from datetime import datetime, timedelta
import glob
import os
import sys

from lib import (
    file_handler,
    data_loader,
    data_transformer,
    reading_processor,
    error_handler,
    credo_processor,
    gloria_processor,
    gyv_processor,
    note_processor,
    calendar_shifts
)


# A futás alatt gyűlő, a végén kiírt rendi teendők (RR-24)
ORDER_NAME_ONLY = {}  # (rend, hh-nn, rendi név, alapnév) -> első előfordulás dátuma
ORDER_MISSING_READINGS = {}  # rend -> {(hh-nn, név): típus}


def reportNameOnly() -> None:
    """A csak névben eltérő, döntésre váró rendi ünneplések a hibanaplóba kerülnek."""
    for (order_id, _, name, base_name), iso in sorted(ORDER_NAME_ONLY.items()):
        error_handler.set_context(iso)
        error_handler.error(
            f"Csak névben eltérő rendi ünneplés, döntésre vár ({order_id}): '{name}' - alap: '{base_name}'")
    error_handler.set_context(None)


def printOrderSummary(years) -> None:
    """A hiányzó rendi naptárfájlok és saját olvasmányok összesítése (egyik sem hiba)."""
    for order in data_loader.ORDERS:
        missing = [str(m['year']) for m in data_loader.missingOrderFiles(sorted(years))
                   if m['calendar'] == order['calendar']]
        if missing:
            print(f"{order['who']}: nincs letöltve ({', '.join(missing)}), kimaradt. "
                  "Letöltés: breviar_letoltes.html")
    for order_id, items in ORDER_MISSING_READINGS.items():
        own = sorted(f"{day} {name}" for (day, name), kind in items.items() if kind in ("ünnep", "főünnep"))
        print(f"{order_id}: {len(items)} ünneplésnek nincs saját olvasmánya (readings/{order_id}.json), "
              f"ebből ünnep vagy főünnep, tehát üres: {len(own)}")
        for line in own:
            print(f"      {line}")


def cleanOldBatyukJsonFiles() -> None:
    """
    A static/ és a napi_batyuk/ mappa korábbi generált JSON kimenetének
    törlése.

    A generálás mindig a teljes, aktuálisan kért évkört írja újra - ha a
    régi fájlokat nem törölnénk előtte, a korábbi évek/futások már nem
    releváns napi és évi fájljai (pl. egy olyan év, ami kiesett a
    --previous-years/--do-next-year ablakból) örökre ott maradnának, és
    évről évre halmozódnának. A static/*.json glob csak a generált
    összesítőket/igenaptar.json-t érinti - a kézzel karbantartott
    frontend-fájlokat (html, css, zip, readme.md) nem, azok nem .json
    kiterjesztésűek.
    """
    # A napi_batyuk/ mappa friss checkoutnál még nem létezik
    os.makedirs("napi_batyuk", exist_ok=True)

    old_files = glob.glob("static/*.json") + glob.glob("napi_batyuk/*.json")

    if not old_files:
        return

    print(f"Régi generált JSON fájlok törlése ({len(old_files)} db)...", end='')
    sys.stdout.flush()

    for path in old_files:
        os.remove(path)

    print(" OK")


def generateLelkiBatyuk(year: int) -> dict:
    """
    Egy év teljes napi lelki batyúját generálja.

    Ez a függvény egy teljes évhez létrehozza az összes napi lelki batyú
    fájlt JSON formátumban. A feldolgozás komplexek:

    1. Zsolozsma adatok betöltése
    2. Readings adatok betöltése
    3. Minden nap feldolgozása:
       - Ünnepek transzformálása
       - Olvasmányok keresése
       - Kommentárok hozzáadása
       - Év-paritás szerinti szűrés
    4. Indexek építése
    5. JSON fájlok írása

    Args:
        year (int): Az év, amire az adatokat generálni szeretnénk

    Returns:
        dict: A teljes év lelki batyú adata (2024-01-01 -> ... -> 2024-12-31)

    Examples:
        >>> all_data = generateLelkiBatyuk(2024)
        >>> len(all_data)  # Napok száma
        366  # 2024 szökőév
    """
    print(f"\n=== {year}. év feldolgozása ===\n")

    # 1. Zsolozsma adatok betöltése (a cache-t a main() már előzetesen
    # biztosította az ensureBreviarDataReady hívással)
    breviar_data = data_loader.loadBreviarData(year)

    # 2. Readings (olvasmányok) betöltése
    katolikus_data = data_loader.loadKatolikusData()

    # Az évközi idő köznapi egyetemes könyörgéseihez (lásd
    # reading_processor.addFerialOrdinaryTimeUniversalPrayers): a
    # loadKatolikusData() már feloldotta a FORRÁSBAN szereplő sharedRef-
    # eket, ez a katalógus-betöltés külön kell, mert ezeket a tételeket
    # nem a forrás, hanem a generátor hozza létre futás közben.
    megosztott_katalogusok = data_loader.loadSharedCatalogs()

    # Vasárnapra eső helyi főünnepek (a breviar ezeket kihagyja)
    local_solemnities = data_loader.loadLocalSolemnities(year)

    # Helyi ünneplések (egyházmegyék, székesegyházak, rendek): a breviar
    # typeLocal szövegeinek kézi megfeleltetése (readings/helyi_unnepek.json)
    local_mapping = data_loader.loadLocalMapping()

    # Napi megjegyzések (readings/megjegyzesek.json) - a szerkezeti hibák
    # itt, a feldolgozás elején állítják le a futást
    notes = note_processor.loadNotes()

    # Szerzetesrendi naptárak (RR-24): nem kötelezők, ami nincs letöltve, kimarad
    order_readings = data_loader.loadOrderReadings()
    order_calendars = []
    for order in data_loader.ORDERS:
        calendar = data_loader.loadOrderCalendar(year, order['calendar'])
        if calendar is not None:
            neighbours = [
                c for c in (data_loader.loadOrderCalendar(y, order['calendar']) for y in (year - 1, year + 1))
                if c is not None
            ]
            order_calendars.append((order, calendar, neighbours))
    order_counts = {order['id']: 0 for order, _, _ in order_calendars}

    # Elmaradó és áthelyezett ünneplések (T-11, T-22): az alap és a
    # rendi naptárak összevetése a szomszédos évekkel. A törzsnap olvasmányait
    # kapja az áthelyezett ünneplés (movedRaw), az eltérések a date.celebrationShifts-be kerülnek.
    base_calendars = {}
    for y in (year - 1, year, year + 1):
        try:
            base_calendars[y] = calendar_shifts.dayMap(
                data_loader.loadBreviarData(y)['LHData']['CalendarDay'])
        except FileNotFoundError:
            pass
    base_shifts, shift_errors = calendar_shifts.findShifts(
        base_calendars, year, base_calendars.get(year, {}))
    for message in shift_errors:
        error_handler.error(f"Elmaradás/áthelyezés (alap): {message}")
    base_moved = calendar_shifts.movedReadingsIds(base_shifts)
    print(f"Elmaradó/áthelyezett (alap, {year}): {len(base_shifts)} eltérés")

    # Rendi naptárak: a saját eltérésük, az alapé mellett (az alap olvasmány-
    # áthelyezése is érvényes rájuk, a nap közös)
    order_years_calendars = {}
    shift_entries = {}  # ISO -> a date.celebrationShifts bejegyzései
    moved_by_order = {}
    for order, _, _ in order_calendars:
        order_years = {}
        for y in (year - 1, year, year + 1):
            calendar = data_loader.loadOrderCalendar(y, order['calendar'])
            if calendar is not None:
                order_years[y] = calendar
        order_years_calendars[order['id']] = order_years[year]
        order_shifts, order_errors = calendar_shifts.findShifts(
            order_years, year, base_calendars.get(year, {}))
        for message in order_errors:
            if message not in shift_errors:  # az alap hibáját nem ismételjük meg rendenként
                error_handler.error(f"Elmaradás/áthelyezés ({order['id']}): {message}")
        moved_by_order[order['id']] = {**base_moved, **calendar_shifts.movedReadingsIds(order_shifts)}
        print(f"Elmaradó/áthelyezett ({order['id']}, {year}): {len(order_shifts)} eltérés")
        for iso, entries in calendar_shifts.shiftEntries(
                order_shifts, order, base_shifts, []).items():
            shift_entries.setdefault(iso, []).extend(entries)

    # Az alap eltérései: az "except" listához a rendi napok kellenek; az alap
    # bejegyzései a rendiek előtt állnak
    base_entries = calendar_shifts.shiftEntries(
        base_shifts, None, [],
        [(order, order_years_calendars[order['id']]) for order, _, _ in order_calendars])
    for iso, entries in base_entries.items():
        shift_entries.setdefault(iso, [])[:0] = entries

    # 3. Adatstruktúrák inicializálása
    lelki_batyuk = {}  # Összes nap
    index_dayofweek = {}  # Nap/hét/szezon szerinti index
    index_readings_id = {}  # Olvasmánykód szerinti index
    index_name = {}  # Ünnep név szerinti index

    # Az évközi idő köznapi miseproprium-örökléséhez: a hét vasárnapjának
    # miseproprium-tételei és neve - mindig a legutóbb látott, season==5
    # vasárnap adataira frissül (lásd reading_processor.inheritSundayMisePropers)
    evkozi_vasarnap_mise_parts = None
    evkozi_vasarnap_neve = None

    # 4. Minden nap feldolgozása
    calendar_days = breviar_data['LHData']['CalendarDay']

    for calendar_day in calendar_days:
        date_iso = calendar_day['DateISO']

        # A hibaüzenetek (error()) ettől a ponttól ezzel a dátummal lesznek
        # prefixelve, hogy scrollbackben is lássuk, melyik naphoz tartoznak
        error_handler.set_context(date_iso)

        # Napi batyú inicializálása
        lelki_batyu = {}

        # A. Nap alapadatai
        lelki_batyu['date'] = {
            'ISO': calendar_day['DateISO'],
            'dayOfYear': calendar_day['DayOfYear'],
            'dayofWeek': calendar_day['DayOfWeek']['@Id'],
            'dayofWeekText': calendar_day['DayOfWeek']['#text'],
            # "pro populo" kötelezettség napja (vasárnap vagy parancsolt
            # ünnep, lásd data_transformer.isProPopuloDay) - napi, nem
            # ünneplésenkénti tulajdonság, a frontend csak megjeleníti
            'proPopulo': data_transformer.isProPopuloDay(
                calendar_day['DateISO'], calendar_day['DayOfWeek']['@Id']
            )
        }

        # B. Ünnepek feldolgozása
        lelki_batyu['celebration'] = []

        # Celebrations lehet dict vagy list
        celebrations = (
            calendar_day['Celebration']
            if isinstance(calendar_day['Celebration'], list)
            else [calendar_day['Celebration']]
        )
        base_celebrations = celebrations  # a rendi naptárak ehhez mérődnek (C3)
        celebrations = data_transformer.addLocalSolemnities(calendar_day, celebrations, local_solemnities)

        for celebration in celebrations:
            # Ünnep transzformálása XML-ből
            # Áthelyezett ünneplés: a törzsnapja olvasmányai (T-22)
            celebration = calendar_shifts.movedRaw(celebration, date_iso, base_moved)
            transformed = data_transformer.transformCelebration(celebration, calendar_day)
            lelki_batyu['celebration'].append(transformed)

        # C. Speciális ünnepek szétbontása (pl. Karácsony többrészes ünneplése)
        data_transformer.addCustomCelebrationstoBreviarData(lelki_batyu)

        # C2. Helyi ünneplések (RR-8): 'local' mező minden ünneplésre, a
        # másolatként létrehozandó helyiek hozzáadása, a helyiek a lista végére
        lelki_batyu['celebration'], local_problems = data_transformer.applyLocalCelebrations(
            lelki_batyu['celebration'], local_mapping
        )
        for problem in local_problems:
            error_handler.error(problem)

        # C3. Szerzetesrendi naptárak (RR-24): ami a rendnél más, mint az alap
        # naptárban, az helyi ünneplésként a lista végére kerül
        for order, order_calendar, neighbours in order_calendars:
            # A rend teljes naptára kiváltja a helyi_unnepek.json-ból jövő bejegyzést
            lelki_batyu['celebration'] = [
                c for c in lelki_batyu['celebration'] if (c['local'] or {}).get('id') != order['id']
            ]
            order_day = order_calendar.get(date_iso, [])
            new_items, name_only, only_missing = data_transformer.compareOrderDay(
                base_celebrations, order_day, order['id'], local_mapping['csak_nevben']
            )
            for name, base_name in name_only:
                ORDER_NAME_ONLY.setdefault((order['id'], date_iso[5:], name, base_name), date_iso)
            if only_missing:
                error_handler.error(f"Rendi naptárból hiányzó ünneplés, helyette nincs semmi ({order['id']})")
            new_items = new_items + data_transformer.displacedChurchFeasts(
                calendar_day, base_celebrations, order_day, neighbours
            )
            order_counts[order['id']] += len(new_items)
            lelki_batyu['celebration'] += [
                data_transformer.makeOrderCelebration(
                    calendar_shifts.movedRaw(raw, date_iso, moved_by_order[order['id']]),
                    calendar_day, order, local_mapping['helyi'])
                for raw in new_items
            ]

        # D. Minden ünnep feldolgozása
        for key in range(len(lelki_batyu['celebration'])):
            celebration = lelki_batyu['celebration'][key]
            celebration['celebrationKey'] = key

            # 1. Olvasmánykódok generálása
            reading_processor.createReadingIds(celebration, calendar_day)

            # 2. Olvasmányok keresése
            found = reading_processor.findReadings(
                celebration, katolikus_data, lelki_batyu, order_readings
            )
            if not found and reading_processor.isOrderCelebration(celebration):
                ORDER_MISSING_READINGS.setdefault(celebration['local']['id'], {})[
                    (date_iso[5:], celebration['name'])] = celebration['celebrationType']

            # 3. Köznapi olvasmányok hozzáadása (level 10, 11, 12)
            reading_processor.addreadingstolevel10(celebration, katolikus_data)

            # 4. Év-paritás szerinti olvasmányok szűrése
            data_transformer.clearYearIorII(celebration)

            # 5. Kommentárok keresése
            reading_processor.findCommentaries(celebration, katolikus_data)

            # 6. Bűnbánati napok megállapítása
            celebration['dayOfPenance'] = data_transformer.dayOfPenance(celebration)

            # 7. gloria
            celebration['gloria'] = gloria_processor.main(celebration)

            # 8. Credo
            celebration['credo'] = credo_processor.main(celebration)

            # 9a. A karácsonyi idő és az évközi 1. és 34. hét köznapi miséje
            reading_processor.addWeekdayMass(celebration, katolikus_data)

            # 9b. Évközi idő köznapi miseproprium öröklése a hét
            # vasárnapjáról (lásd a terv "Döntések" szakaszát - csak
            # évközi időben, mert ott "szabadon választható" a mise;
            # adventben/karácsonyban/nagyböjtben/húsvétban a köznapoknak
            # saját miséjük van, amit hamis adatként nem helyettesítünk)
            reading_processor.inheritSundayMisePropers(
                celebration, evkozi_vasarnap_mise_parts, evkozi_vasarnap_neve
            )

            # 10. Évközi idő köznapi egyetemes könyörgése (hétfő-szombat) -
            # a hét paritása szerinti sorrendben, VAGY-alternatívaként
            # (lásd a felhasználó visszajelzését és a terv döntését)
            reading_processor.addFerialOrdinaryTimeUniversalPrayers(
                celebration, megosztott_katalogusok
            )

            # 11. Nagyböjt köznapi egyetemes könyörgése (hétfő-szombat) -
            # ugyanaz a logika, mint a 10. lépésnél, csak nagyböjtre
            reading_processor.addLentenFerialUniversalPrayers(
                celebration, megosztott_katalogusok
            )

            # 12. Húsvéti idő köznapi egyetemes könyörgése (hétfő-szombat,
            # beleértve húsvét nyolcadát is) - ugyanaz a logika, mint a
            # 10-11. lépésnél, csak húsvétra, 3 változat között forgatva
            reading_processor.addEasterFerialUniversalPrayers(
                celebration, megosztott_katalogusok
            )

            # 12b. Helyi ünneplésnél az 'info' rész (kié az ünneplés) az
            # olvasmányok keresése UTÁN kerül a parts/parts2 elejére
            data_transformer.addLocalInfoPart(celebration)

            # 12c. Megemlékezés (T-10):
            # nagyböjtben, dec. 17-24-én és karácsony nyolcadában az emléknap
            # csak megemlékezésül vehető - ez az utolsó lépés, mert a rang
            # alapján dolgozó lépések (gloria, credo, bűnbánat) már lefutottak
            if key > 0:
                reading_processor.applyCommemoration(
                    celebration, lelki_batyu['celebration'][0]['name']
                )

            # 13. Ha ez egy évközi vasárnap saját miséje, frissítjük a
            # "legutóbbi évközi vasárnap" állapotot a következő hétre (a helyi
            # ünneplés, pl. egy székesegyház felszentelése, nem a hét miséje)
            if (calendar_day['DayOfWeek']['@Id'] == '0' and
                    not celebration.get('local') and
                    celebration.get('season') == '5' and
                    reading_processor.hasOwnMiseTetelek(celebration.get('parts'))):
                evkozi_vasarnap_mise_parts = reading_processor.extractMiseTetelek(
                    celebration['parts']
                )
                evkozi_vasarnap_neve = celebration.get('name')

        # D2. GY/V jelölés (T-17):
        # a NAP jellemzője (mint a proPopulo), a nap első ünneplése adja.
        lelki_batyu['date']['massRules'] = gyv_processor.main(
            lelki_batyu['celebration'][0]
        )

        # E. Index frissítése
        lelki_batyuk[date_iso] = lelki_batyu
        data_transformer.index_celebration_data(
            index_dayofweek,
            index_readings_id,
            index_name,
            calendar_day,
            lelki_batyu
        )

    # A napi kontextus már nem releváns az évi összesítők írásánál
    error_handler.set_context(None)

    for order_id, count in order_counts.items():
        print(f"Rendi eltérések ({order_id}, {year}): {count} ünneplés")
        if count == 0:
            error_handler.error(
                f"A rendi naptár azonos az alap naptárral, jó fájl lett elmentve? ({order_id}, {year})")

    # F. Előeste-jelző (date.anticipatedMass, T-14) - lásd a terv
    # "A szabály" és "Generátor-mező" szakaszát. Ehhez minden napnál a
    # KÖVETKEZŐ nap első ünneplése kell, ezért csak most, a teljes év
    # feldolgozása UTÁN számolható - nem fér bele a fenti per-napos
    # ciklusba, ahol a holnap még nincs feldolgozva.
    #
    # Az év utolsó napjához (dec. 31.) a következő ÉV január 1-je kell,
    # ami ebben a függvényhívásban még nincs feldolgozva - de a breviar-
    # cache-je a main() ensureBreviarDataReady hívása miatt már biztosan
    # megvan (lásd data_loader.ensureBreviarDataReady docstringjét: a
    # kért évek +-1 éves környezetét mindig előkészíti), ezért egy
    # könnyűsúlyú, csak az első ünneplés rangjára kíváncsi "kukucskálással"
    # (transformCelebration, a teljes napi feldolgozás nélkül) ez a
    # határeset is megoldható, külön betöltés nélkül más évek napjaira.
    next_year_breviar_data = data_loader.loadBreviarData(year + 1)
    next_year_first_day = next_year_breviar_data['LHData']['CalendarDay'][0]
    next_year_first_day_celebrations = (
        next_year_first_day['Celebration']
        if isinstance(next_year_first_day['Celebration'], list)
        else [next_year_first_day['Celebration']]
    )
    next_year_jan1_first_celebration = data_transformer.transformCelebration(
        next_year_first_day_celebrations[0], next_year_first_day
    )

    sorted_isos = sorted(lelki_batyuk.keys())
    for i, iso in enumerate(sorted_isos):
        today_first_celebration = lelki_batyuk[iso]['celebration'][0]
        if i + 1 < len(sorted_isos):
            tomorrow_first_celebration = lelki_batyuk[sorted_isos[i + 1]]['celebration'][0]
        else:
            tomorrow_first_celebration = next_year_jan1_first_celebration
        # date.anticipatedMass: lista (üres, ha nincs előeste); az általános
        # bejegyzés (local: null) az első, utána a helyi főünnepek előestéi
        general = data_transformer.determineAnticipatedMass(
            today_first_celebration, tomorrow_first_celebration
        )
        lelki_batyuk[iso]['date']['anticipatedMass'] = [] if general is None else [
            {'type': general, 'name': tomorrow_first_celebration['name'], 'local': None}
        ]
    for iso, entries in data_transformer.localAnticipatedMasses(lelki_batyuk).items():
        lelki_batyuk[iso]['date']['anticipatedMass'].extend(entries)

    # F1. date.celebrationShifts (T-11, T-22): a nap elmaradó és áthelyezett
    # ünneplései, mindig kiírva (üres lista, ha nincs); a megjelenítés szövegét
    # a weboldal rakja össze
    for iso in sorted_isos:
        lelki_batyuk[iso]['date']['celebrationShifts'] = shift_entries.get(iso, [])

    # F2. Megjegyzések (T-12):
    # nap-szintű `notes` lista minden naphoz. Szintén a teljes év
    # feldolgozása UTÁN, mert a horgony-napok (pl. nagyböjt 4. vasárnapja)
    # kereséséhez az egész év olvasmánykódjai kellenek.
    note_processor.addNotesToDays(lelki_batyuk, notes)

    # G. Napi fájlok mentése (a napi_batyuk/ mappába, elkülönítve a
    # static/ "nagy" évi összesítőitől) - csak most, az előeste-jelző
    # kiszámítása UTÁN, hogy a fájlokban már a végleges 'date' szerepeljen.
    # overwrite=True: felülírja az esetleg korábbi futásból ottmaradt fájlt.
    for iso in sorted_isos:
        file_handler.writeDataFormattedJSONfile(
            lelki_batyuk[iso],
            f"napi_batyuk/{iso}.json",
            ensure_ascii=False,
            overwrite=True
        )
    print(f"Write napi_batyuk/{year}-MM-DD.json ({len(calendar_days)} nap)... OK")

    # 5. Összefoglaló JSON-ök mentése (a static/ mappába, a frontend mellé)
    # A. Egyszerű verzió (napi adat, celebrationok, de nincs parts feldolgozás)
    file_handler.writeDataFormattedJSONfile(
        lelki_batyuk,
        f"static/{year}_simple.json",
        ensure_ascii=False
    )

    # B. Index fájl
    index = {
        "seasonWeekDayofWeek": index_dayofweek,
        "readingsId": index_readings_id,
        "name": index_name
    }
    file_handler.writeDataFormattedJSONfile(
        index,
        f"static/{year}_index.json",
        ensure_ascii=False
    )

    # 6. Komplex verzió (parts feldolgozása: lista/dict tipizálás)
    lelki_batyuk_complex = lelki_batyuk

    for day_value in lelki_batyuk_complex.values():
        for cid, celebration in enumerate(day_value['celebration']):
            # Parts és parts2 feldolgozása
            for parts_key in ['parts', 'parts2']:
                if parts_key in day_value['celebration'][cid]:
                    for pid, part in enumerate(day_value['celebration'][cid][parts_key]):
                        # Ha dict, akkor egyszerűen "object" típus
                        if isinstance(part, dict):
                            day_value['celebration'][cid][parts_key][pid]['type'] = 'object'
                        else:
                            # Ha lista, akkor létrehozunk egy wrapper objektumot
                            tmp = {
                                'type': 'array',
                                'content': part
                            }

                            # Minden elem a listában is "object"
                            for content in tmp['content']:
                                content['type'] = 'object'

                            day_value['celebration'][cid][parts_key][pid] = tmp

    # C. Komplex verzió mentése
    file_handler.writeDataFormattedJSONfile(
        lelki_batyuk_complex,
        f"static/{year}.json",
        ensure_ascii=False
    )

    return lelki_batyuk_complex


def printErrorSummary() -> None:
    """
    A futás során összegyűlt hibák/figyelmeztetések csoportosított
    összefoglalójának kiírása a konzolra.

    Az azonos FAJTA hibákat (pl. "hiányzó olvasmánykód", függetlenül a
    konkrét kódtól/névtől - lásd error_handler.summarize_errors) egy
    csoportba gyűjti, darabszám szerint csökkenő sorrendben - így ha
    ugyanaz a hibatípus több napon/éven ismétlődik, egyben látszik, nem
    szétszórva a scrollbackben.
    """
    collected = error_handler.get_collected_errors()

    print(f"\n{'=' * 60}")

    if not collected:
        print("Nincs figyelmeztetés vagy hiba ebben a futásban. ✓")
        print('=' * 60)
        return

    groups = error_handler.summarize_errors(collected)

    print(f"ÖSSZEFOGLALÓ: {len(collected)} figyelmeztetés/hiba, {len(groups)} kategória")
    print('=' * 60)

    for label, items in groups:
        lines, has_detail = error_handler.format_error_group(items)
        print(f"\n{len(items)}x: {label}")
        if has_detail:
            for line in lines:
                print(f"      {line}")
        else:
            print(f"      {'; '.join(lines)}")

    print(f"\n{'=' * 60}")


def main():
    """
    Főprogram: parancssori argumentumok feldolgozása és a generálás indítása.

    Opciók:
    --year YYYY : Az év (alapértelmezés: mostani év)
    --do-next-year : Jövő évét is generálja (alapértelmezés: nem)
    --previous-years N : Előző N évet is generálja (alapértelmezés: 0)
    --allow-stale-breviar-raw : a meglévő breviarRaw_YYYY.xml fájlokat
        akkor is elfogadja, ha 1 napnál régebbiek (alapértelmezés: nem -
        ilyenkor újakat kér a felhasználótól)

    Returns:
        None
    """
    parser = argparse.ArgumentParser(
        description='Napi lelki batyuk generalasa'
    )
    parser.add_argument(
        '--year',
        default=datetime.now().year,
        type=int,
        help='the year to generate'
    )
    parser.add_argument(
        '--do-next-year',
        action='store_true',
        help='generate next year as well',
        default=False,
        dest='next_year'
    )
    parser.add_argument(
        '--previous-years',
        type=int,
        default=0,
        help='generate previous N years in addition to the given year'
    )
    parser.add_argument(
        '--allow-stale-breviar-raw',
        action='store_true',
        default=False,
        help='accept existing breviarRaw_YYYY.xml files even if older than 1 day, instead of asking for fresh ones',
        dest='allow_stale_breviar_raw'
    )

    args = parser.parse_args()

    # A hibanapló kiürítése a futás elején, hogy a readings/errors.txt
    # (és a commitolt állapot) mindig csak EZT a futást tükrözze, ne
    # évekre visszamenőleg halmozódjon
    error_handler.reset_error_log()

    # Generálandó évek összeállítása
    years = set()
    years.add(args.year)

    # Előző évek hozzáadása
    for i in range(1, args.previous_years + 1):
        years.add(args.year - i)

    # Jövő év hozzáadása (ha kérte)
    if args.next_year:
        years.add(args.year + 1)

    # 0. Zsolozsma cache ellenőrzése MINDEN szükséges évre (a kért évek + a
    # loadLocalSolemnities miatti szomszédos évek), mielőtt bármi más
    # elindulna - hiányzó/elavult cache esetén leáll, és megadja, mit kell
    # kézzel letölteni
    data_loader.ensureBreviarDataReady(years, ignore_xml_age=args.allow_stale_breviar_raw)

    # 1. Régi generált JSON kimenet törlése, hogy a korábbi évek/futások
    # elavult fájljai ne maradjanak ott örökre
    cleanOldBatyukJsonFiles()

    # Generálás minden évre
    all_lelki_batyuk = {}

    for y in sorted(years):
        all_lelki_batyuk = all_lelki_batyuk | generateLelkiBatyuk(y)

    # Szűrés: csak a releváns napok (30 nap múlt + 365 nap jövő)
    today = datetime.now()
    start_date = (today - timedelta(days=30)).strftime('%Y-%m-%d')
    end_date = (today + timedelta(days=365)).strftime('%Y-%m-%d')

    filtered_lelki_batyuk = {
        k: v for k, v in all_lelki_batyuk.items()
        if start_date <= k <= end_date
    }

    # Szűrt verzió mentése (a felület használja)
    file_handler.writeDataFormattedJSONfile(
        filtered_lelki_batyuk,
        "static/igenaptar.json",
        ensure_ascii=False
    )

    reportNameOnly()
    printErrorSummary()
    printOrderSummary(years)

    print("\nDone!")


if __name__ == "__main__":
    main()
