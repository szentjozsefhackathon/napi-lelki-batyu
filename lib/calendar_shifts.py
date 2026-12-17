"""
calendar_shifts - elmaradó és áthelyezett ünneplések (T-11, T-22).

Ütközéskor egy dátumhoz kötött ünneplés vagy elmarad abban az évben, vagy
áthelyeződik a törzsnapjától legfeljebb MAX_SHIFT nappal később (csak előre).
A törzsnapot nem kézi listából vesszük: az a nap, ahol az ünneplés a legtöbb
évben áll. Rangot nem számolunk, csak összevetünk (lásd
plans/2026-12-17-elmarado-es-athelyezett-unneplesek.md).

Egy naptár (az alap vagy egy rendi) évenként: {év: {iso: [nyers ünneplés]}}.
"""

import collections
import datetime as dt
import re
from typing import Any, Dict, List, Optional, Tuple

from .data_transformer import cleanName, sameSaint

MAX_SHIFT = 21
FIXED_RID = re.compile(r"^\d+\.\d+\.$")
# Templomi ünnepek (felszentelés, búcsú): a saját templomukban főünnepek, nem jelezzük
CHURCH_FEAST = re.compile(r"felszentelés|búcsú|templom", re.IGNORECASE)


def dayMap(calendar_days: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
    """
    A nyers CalendarDay lista ISO-dátum szerinti térképe, ünneplések listájával.

    >>> dayMap([{"DateISO": "2026-01-01", "Celebration": {"LiturgicalCelebrationName": None}}])
    {'2026-01-01': [{'LiturgicalCelebrationName': None}]}
    """
    out = {}
    for day in calendar_days:
        celebration = day["Celebration"]
        out[day["DateISO"]] = celebration if isinstance(celebration, list) else [celebration]
    return out


def _fixedOccurrences(days: Dict[str, List[Dict[str, Any]]]) -> Dict[str, List[Tuple[str, int]]]:
    """Név -> [(iso, rang)], csak a dátumhoz kötött ünneplések (nap.hónap. azonosító)."""
    out: Dict[str, List[Tuple[str, int]]] = collections.defaultdict(list)
    for iso, items in days.items():
        for raw in items:
            name = cleanName(raw["LiturgicalCelebrationName"])
            rid = raw.get("LiturgicalReadingsId") or ""
            if name and FIXED_RID.match(rid):
                out[name].append((iso, int(raw["LiturgicalCelebrationLevel"])))
    return out


def homes(calendars: Dict[int, Dict[str, List[Dict[str, Any]]]]) -> Dict[str, Tuple[str, int, Dict[int, List[Tuple[str, int]]]]]:
    """
    Név -> (törzsnap MM-DD, legmagasabb rang, évenkénti előfordulások).
    A mozgó ünnepeknek nincs törzsnapjuk: amelyik név minden évben más napon áll, kimarad.

    >>> c = {2025: {"2025-04-02": [_raw("Paolai", 12, "2.4.")]}, 2026: {"2026-04-02": [_raw("Paolai", 12, "2.4.")]}}
    >>> homes(c)["Paolai"][0], homes(c)["Paolai"][1]
    ('04-02', 12)
    >>> c = {2025: {"2025-06-08": [_raw("Ágnes", 12, "8.6.")]}, 2026: {"2026-06-13": [_raw("Ágnes", 12, "13.6.")]}}
    >>> homes(c)
    {}
    """
    occ: Dict[str, Dict[int, List[Tuple[str, int]]]] = collections.defaultdict(dict)
    for year, days in calendars.items():
        for name, items in _fixedOccurrences(days).items():
            occ[name][year] = items

    out = {}
    for name, per_year in occ.items():
        counts = collections.Counter(
            md for items in per_year.values() for md in {iso[5:] for iso, _ in items}
        )
        md, times = counts.most_common(1)[0]
        if times == 1 and len(per_year) > 1:
            continue
        level = min(rank for items in per_year.values() for _, rank in items)
        out[name] = (md, level, per_year)
    return out


def _days(a: str, b: str) -> int:
    return (dt.date.fromisoformat(a) - dt.date.fromisoformat(b)).days


def _collides(name: str, level: int, items: List[Dict[str, Any]]) -> bool:
    """
    Van-e a napon olyan ünneplés, ami kiszorítja: magasabb rangú, vagy egy másik
    kötelező emléknap (10.) a kötelező emléknapot.

    >>> _collides("Páduai Szent Antal", 10, [_raw("Szeplőtelen Szív", 10, "13.6.")])
    True
    >>> _collides("Szent Ferenc", 10, [_raw("feria", 6, None)])
    True
    >>> _collides("Pál", 12, [_raw("Szent Ambrus", 12, "7.12.")])
    False
    """
    for raw in items:
        other = cleanName(raw["LiturgicalCelebrationName"]) or ""
        other_level = int(raw["LiturgicalCelebrationLevel"])
        if sameSaint(name, other):
            continue
        if other_level < level or (other_level == level == 10):
            return True
    return False


def findShifts(
    calendars: Dict[int, Dict[str, List[Dict[str, Any]]]],
    year: int,
    base_day_items: Dict[str, List[Dict[str, Any]]],
) -> Tuple[List[Dict[str, Any]], List[str]]:
    """
    Az év elmaradó és áthelyezett ünneplései egy naptárra.

    Args:
        calendars: a naptár évenként (lásd a modul leírását)
        year: a vizsgált év (kell hozzá a calendars[year])
        base_day_items: az alap naptár nyers ünneplései ISO-dátum szerint, az
            ütközés vizsgálatához (az alap naptárra ugyanaz)

    Returns:
        (eltérések, hibák). Eltérés: {kind: "elmarad"|"athelyezett", iso (törzsnap),
        to (új nap, csak áthelyezettnél), name, level}. A hiba a forrás vagy a
        szabály sérülését jelzi, ilyenkor nincs jelzés.

    >>> base = {2025: {"2025-11-30": [_raw("Szent András", 7, "30.11.")]},
    ...         2026: {"2026-11-30": [_raw("feria", 6, None)]}}
    >>> shifts, errors = findShifts(base, 2026, {"2026-11-30": [_raw("feria", 6, None)]})
    >>> [(s["kind"], s["iso"], s["name"]) for s in shifts], errors
    ([('elmarad', '2026-11-30', 'Szent András')], [])
    >>> moved = {2024: {"2024-03-25": [_raw("Gyümölcsoltó", 3, "25.3.")]},
    ...          2025: {"2025-03-25": [_raw("Gyümölcsoltó", 3, "25.3.")]},
    ...          2026: {"2026-03-25": [_raw("Nagycsütörtök", 2, "6P4")],
    ...                 "2026-04-05": [_raw("Gyümölcsoltó", 3, "5.4.")]}}
    >>> shifts, errors = findShifts(moved, 2026, {})
    >>> [(s["kind"], s["iso"], s["to"]) for s in shifts], errors
    ([('athelyezett', '2026-03-25', '2026-04-05')], [])
    """
    shifts: List[Dict[str, Any]] = []
    errors: List[str] = []
    days = calendars.get(year)
    if days is None:
        return [], [f"Nincs {year}. évi naptár az elemzéshez"]

    for name, (md, level, per_year) in homes(calendars).items():
        if CHURCH_FEAST.search(name):
            continue
        home_iso = f"{year}-{md}"
        if home_iso not in days:  # február 29. nem szökőévben
            continue
        here = [iso for iso, _ in per_year.get(year, [])]
        if home_iso in here:
            continue

        later = [iso for iso in here if 0 < _days(iso, home_iso) <= MAX_SHIFT]
        if later and level <= 4:
            shifts.append({"kind": "athelyezett", "iso": home_iso, "to": later[0], "name": name, "level": level})
            continue
        if here:
            errors.append(f"{name}: idén máshol áll ({here[0]}), nem a törzsnap utáni 1–{MAX_SHIFT}. napon")
            continue
        if level <= 4:
            errors.append(f"{name}: főünnep nincs meg, és nincs áthelyezve ({home_iso})")
            continue
        if not _collides(name, level, base_day_items.get(home_iso, [])):
            errors.append(f"{name}: hiányzik {home_iso}-ről, de nincs ütköző ünneplés")
            continue
        shifts.append({"kind": "elmarad", "iso": home_iso, "to": None, "name": name, "level": level})
    return shifts, errors


def movedReadingsIds(shifts: List[Dict[str, Any]]) -> Dict[Tuple[str, str], str]:
    """
    (új nap ISO, ünneplés neve) -> a törzsnap olvasmánykódja ("25.3."), a T-22 szerint.

    >>> movedReadingsIds([{"kind": "athelyezett", "iso": "2026-03-25", "to": "2026-04-05", "name": "G"}])
    {('2026-04-05', 'G'): '25.3.'}
    """
    out = {}
    for shift in shifts:
        if shift["kind"] == "athelyezett":
            day, month = shift["iso"][8:], shift["iso"][5:7]
            out[(shift["to"], shift["name"])] = f"{int(day)}.{int(month)}."
    return out


def movedRaw(raw: Dict[str, Any], iso: str, moved: Dict[Tuple[str, str], str]) -> Dict[str, Any]:
    """
    Az áthelyezett ünneplés nyers elemét a törzsnapja olvasmánykódjával látja el.
    Az eredeti dict nem módosul.

    >>> raw = {"LiturgicalCelebrationName": "G", "LiturgicalReadingsId": "5.4."}
    >>> movedRaw(raw, "2026-04-05", {("2026-04-05", "G"): "25.3."})["LiturgicalReadingsId"]
    '25.3.'
    >>> movedRaw(raw, "2026-04-06", {("2026-04-05", "G"): "25.3."}) is raw
    True
    """
    rid = moved.get((iso, cleanName(raw["LiturgicalCelebrationName"]) or ""))
    if rid is None:
        return raw
    return dict(raw, LiturgicalReadingsId=rid)


def orderLocal(order: Dict[str, str]) -> Dict[str, Any]:
    """
    A rend `local` objektuma, ugyanolyan alakban, mint a rendi ünneplésen.

    >>> orderLocal({"id": "ofm", "who": "Ferencesek"})
    {'scope': 'közösség', 'id': 'ofm', 'who': ['Ferencesek'], 'note': None}
    """
    return {"scope": "közösség", "id": order["id"], "who": [order["who"]], "note": None}


def shiftEntries(
    shifts: List[Dict[str, Any]],
    order: Optional[Dict[str, str]],
    base_shifts: List[Dict[str, Any]],
    other_days: List[Tuple[Dict[str, str], Dict[str, List[Dict[str, Any]]]]],
) -> Dict[str, List[Dict[str, Any]]]:
    """
    A `date.celebrationShifts` bejegyzései (ISO -> lista) egy naptár eltéréseiből.
    Egy bejegyzés: {type: "elmarad" | "áthelyezve", name, level, movedTo, local, except}.

    Az alap naptárnál (order=None) a `local` null, és az elmaradásnál az `except`
    azokat a rendeket sorolja fel, amelyeknél a szent a napon ott van
    (other_days: (rend, nyers napok)). Rendi naptárnál csak az szerepel, ami az
    alapnál nincs ugyanúgy elmaradva vagy áthelyezve.

    >>> s = [{"kind": "elmarad", "iso": "2026-11-30", "to": None, "name": "Szent András", "level": 7}]
    >>> shiftEntries(s, None, [], [])["2026-11-30"][0]
    {'type': 'elmarad', 'name': 'Szent András', 'level': 7, 'movedTo': None, 'local': None, 'except': []}
    >>> m = [{"kind": "athelyezett", "iso": "2027-03-25", "to": "2027-04-05", "name": "Gy", "level": 3}]
    >>> shiftEntries(m, {"id": "sj", "who": "Jezsuiták"}, [], [])["2027-03-25"][0]["local"]["who"]
    ['Jezsuiták']
    >>> shiftEntries(m, {"id": "sj", "who": "Jezsuiták"}, m, [])
    {}
    """
    out: Dict[str, List[Dict[str, Any]]] = collections.defaultdict(list)

    for shift in shifts:
        iso, name, level = shift["iso"], shift["name"], shift["level"]
        if order and any(
            s["kind"] == shift["kind"] and s["iso"] == iso and sameSaint(name, s["name"]) for s in base_shifts
        ):
            continue  # az alap eltérése a rendeknél is érvényes, nem ismételjük
        kept_by = []
        if shift["kind"] == "elmarad" and order is None:
            kept_by = [
                orderLocal(other) for other, days in other_days
                if any(sameSaint(name, cleanName(r["LiturgicalCelebrationName"]) or "")
                       for r in days.get(iso, []))
            ]
        out[iso].append({
            "type": "elmarad" if shift["kind"] == "elmarad" else "áthelyezve",
            "name": name,
            "level": level,
            "movedTo": shift["to"],
            "local": orderLocal(order) if order else None,
            "except": kept_by,
        })
    return dict(out)


def _raw(name: str, level: int, rid: Optional[str]) -> Dict[str, Any]:
    """Teszt-segéd: nyers ünneplés."""
    return {
        "LiturgicalCelebrationName": {"#text": name},
        "LiturgicalCelebrationLevel": str(level),
        "LiturgicalReadingsId": rid,
    }
