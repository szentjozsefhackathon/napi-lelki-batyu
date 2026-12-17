"""
GY/V processzor (T-17, lásd plans/2026-12-17-gyv-jelolesek.md).

A nyomtatott direktórium minden napnál megadja, milyen gyászmise (GY) és
milyen rituális / különféle alkalmakra szóló / votív mise (V) mondható.
Mindkettő 0-3 közötti szám, a kisebb a szigorúbb:

    GY0 V0  parancsolt főünnepek; advent, nagyböjt, húsvét vasárnapjai;
            nagycsütörtök és a Szent Háromnap
    GY1 V0  nem parancsolt főünnepek; halottak napja; hamvazószerda;
            nagyhét hétfő-szerda; húsvét nyolcada
    GY1 V1  ünnepek; karácsony és az évközi idő vasárnapjai
    GY2 V1  "zárt" köznapok: advent dec. 17-24., karácsony nyolcada,
            nagyböjt
    GY2 V2  (kötelező) emléknapok és a "nyitott" köznapok: advent dec.
            16-ig, karácsonyi idő jan. 2-től, húsvéti idő
    GY3 V3  évközi köznapok

A jelölés a NAPÉ, nem az egyes ünneplésé: a nap legelső (legmagasabb rangú)
ünneplése adja, a szabadon választható emléknapok a köznap jelölését nem
változtatják. A szabályok sorrendje számít, a szigorúbb nyer.

A bemenet ugyanaz a celebration-dict, mint a credo_processor-nál
(level, season, dayofWeek, dateISO) - nincs új adatforrás.
"""
from typing import Any, Dict, Optional

from lib import error_handler

# A magyarországi parancsolt ünnepek (hónap-nap). Ugyanaz a halmaz, mint a
# data_transformer.isProPopuloDay()-ban - ott privát, ezért itt nem
# importáljuk, hanem a kettőt a teszt tartja szinkronban.
_PARANCSOLT_UNNEP_HONAP_NAP = {"12-25", "01-01", "01-06", "08-15", "11-01"}

# A liturgikus szezonok azonosítói (API.md "Liturgikus szezonok").
_ADVENT_KOZEP_ES_VEGE = "1"        # dec. 17-24.
_KARACSONY_NYOLCADA = "2"
_NAGYBOJT = "6"
_NAGYHET = "7"
_SZENT_HARMANAP = "8"
_ZART_KOZNAPOK = {_ADVENT_KOZEP_ES_VEGE, _KARACSONY_NYOLCADA, _NAGYBOJT}
# Azok a szezonok, amelyek vasárnapjai GY0 V0-t kapnak: advent, nagyböjt
# (és a nagyhét), húsvét (a nyolcad és a húsvéti idő vasárnapjai is).
_GY0_VASARNAP_SZEZONOK = {"0", "1", "6", "7", "8", "9", "10", "11"}
# "Nyitott" köznapok: advent dec. 16-ig, karácsonyi idő jan. 2-től, húsvéti idő.
_NYITOTT_KOZNAPOK = {"0", "3", "4", "10", "11"}


def _rules(gy: int, v: int) -> Dict[str, int]:
    return {"gy": gy, "v": v}


def main(celebration: Dict[str, Any]) -> Optional[Dict[str, int]]:
    """A nap GY/V jelölése a nap első ünneplése alapján.

    Returns:
        {"gy": 0-3, "v": 0-3}, vagy None, ha a szükséges mező hiányzik
        (ez hibát jelez, a generátor ilyenkor figyelmeztet).
    """
    try:
        date_iso = str(celebration["dateISO"])
        season = str(celebration["season"])
        level = int(celebration["level"])
        sunday = str(celebration["dayofWeek"]) == "0"
        thursday = str(celebration["dayofWeek"]) == "4"
    except Exception as e:
        error_handler.error(f"GY/V: hiányzó mező: {e}")
        return None

    # 1. Parancsolt főünnepek (dátum szerint, nem névvel).
    if date_iso[5:] in _PARANCSOLT_UNNEP_HONAP_NAP:
        return _rules(0, 0)

    # 2. Advent, nagyböjt, húsvét vasárnapjai.
    if sunday and season in _GY0_VASARNAP_SZEZONOK:
        return _rules(0, 0)

    # 3. Szent Háromnap (nagypéntek, nagyszombat) és nagycsütörtök.
    if season == _SZENT_HARMANAP or (season == _NAGYHET and thursday):
        return _rules(0, 0)

    # 4. Nem parancsolt főünnepek (rang 1-4): ide tartozik halottak napja,
    # hamvazószerda, a nagyhét hétfő-szerdája és húsvét nyolcadának napjai is
    # (mind rang 1-4 az adatban).
    if level <= 4:
        return _rules(1, 0)

    # 5. Ünnepek (rang 5-8), valamint karácsony és az évközi idő vasárnapjai.
    if level <= 8 or sunday:
        return _rules(1, 1)

    # 6. "Zárt" köznapok. A szezon előbb dönt, mint a rang: advent dec.
    # 17-24. köznapjai az adatban rang 9-re emelkednek, mégsem emléknapok.
    if season in _ZART_KOZNAPOK:
        return _rules(2, 1)

    # 7. (Kötelező) emléknapok és a "nyitott" köznapok.
    if level <= 10 or season in _NYITOTT_KOZNAPOK:
        return _rules(2, 2)

    # 8. Évközi köznapok.
    return _rules(3, 3)
