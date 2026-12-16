"""
note_processor - Napi megjegyzések (T-12): rövid üzenet a direktórium-
kártyára, hosszabb magyarázat a napi nézetbe.

A megjegyzések a readings/megjegyzesek.json-ban élnek, NAP-szintűek (nem
egy ünneplésé): a generátor minden naphoz egy `notes` listát ír a `date`
és a `celebration` mellé. Egy bejegyzés így néz ki:

    "balazs-aldas": {
        "when": {"date": "02-03"},        # a horgony-nap (lásd lent)
        "on": [0, "nextSunday"],          # a horgonyhoz képest mikor (alap: [0])
        "skipIfSunday": false,            # a horgony vasárnapján kimarad
        "title": "Balázs-áldás",
        "short": "a kártyára",
        "text": "a napi nézetbe"
    }

A `when` pontosan egyféle lehet:
    date          "MM-DD", pl. "02-03" (a naptári dátumot nézi, nem az ünneplést)
    readingsId    pl. "NAB04" - a vasárnapi kulcs évbetű nélkül áll, ugyanúgy,
                  ahogy a vasA/B/C.json-ban (a "NAB04" az ANAB04/BNAB04/CNAB04 napra is illik)
    celebration   az ünneplés pontos neve
    sundayOfMonth "hónap/n": n>0 az n-edik, n<0 a hátulról n-edik vasárnap
                  (pl. "10/-2" = október utolsó előtti vasárnapja)

Az `on` elemei: napok száma (0, -1, -7), vagy "previousSunday" /
"nextSunday" (a horgony UTÁNI/ELŐTTI, szigorúan nem a horgony napja),
"nearestSunday" (a legközelebbi, a horgony napja is lehet). Egy elem lehet
lista is: ez lépések egymásutánja ("nearestSunday", majd -7).

A szabály csak a generált év napjaira ír: az év határán átnyúló esetekhez
(pl. jan. 1. előtti vasárnap) a `date` és `sundayOfMonth` horgonyokat az
előző és a következő évre is kiszámoljuk. A `readingsId`/`celebration`
horgony csak az épp generált évben keres.
"""

import json
import re
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

from .error_handler import error, exit_with_error

NOTES_FILE = "readings/megjegyzesek.json"

_ALLOWED_KEYS = {"when", "on", "skipIfSunday", "title", "short", "text"}
_WHEN_KINDS = ("date", "readingsId", "celebration", "sundayOfMonth")
_STEP_NAMES = ("previousSunday", "nextSunday", "nearestSunday")

_DATE_PATTERN = re.compile(r"^(\d{2})-(\d{2})$")
_SUNDAY_OF_MONTH_PATTERN = re.compile(r"^(\d{1,2})/(-?[1-5])$")
# Vasárnapi olvasmánykód évbetűvel (pl. "ANAB04") -> évbetű nélküli alak
_YEAR_LETTER_PATTERN = re.compile(r"^[ABC]((?:ADV|EVK|NAB|HUS|KAR)\d{2})$")


def _isValidStep(step: Any) -> bool:
    return (isinstance(step, int) and not isinstance(step, bool)) or step in _STEP_NAMES


def _validateNote(note: Any) -> List[str]:
    """
    Egy bejegyzés szerkezeti hibáinak listája (üres, ha rendben van) - a
    betöltéskor fut, hogy egy elgépelés (pl. "shrot") ne csendben tűnjön
    el a kimenetből.

    Examples:
        >>> _validateNote({"when": {"date": "02-03"}, "title": "T", "short": "S"})
        []
        >>> _validateNote({"when": {"date": "02-03"}, "title": "T", "shrot": "S"})
        ["ismeretlen mező: 'shrot'", "se 'short', se 'text' nincs"]
        >>> _validateNote({"when": {"date": "2-3"}, "title": "T", "text": "X"})
        ["hibás 'date': '2-3' (MM-DD kell)"]
        >>> _validateNote({"when": {"date": "02-03"}, "on": ["tomorrow"], "title": "T", "text": "X"})
        ["hibás 'on' elem: 'tomorrow'"]
    """
    if not isinstance(note, dict):
        return ["a bejegyzés nem objektum"]

    problems = [f"ismeretlen mező: '{key}'" for key in note if key not in _ALLOWED_KEYS]

    when = note.get("when")
    if not isinstance(when, dict) or len(when) != 1 or next(iter(when)) not in _WHEN_KINDS:
        problems.append(f"a 'when' pontosan egy ebből legyen: {', '.join(_WHEN_KINDS)}")
    else:
        kind, value = next(iter(when.items()))
        if kind == "date" and not (isinstance(value, str) and _DATE_PATTERN.match(value)):
            problems.append(f"hibás 'date': '{value}' (MM-DD kell)")
        if kind == "sundayOfMonth" and not (
            isinstance(value, str) and _SUNDAY_OF_MONTH_PATTERN.match(value)
        ):
            problems.append(f"hibás 'sundayOfMonth': '{value}' (hónap/n kell, pl. 10/-2)")
        if kind in ("readingsId", "celebration") and not (isinstance(value, str) and value):
            problems.append(f"üres '{kind}'")

    on = note.get("on", [0])
    if not isinstance(on, list) or not on:
        problems.append("az 'on' nem üres lista legyen")
    else:
        for offset in on:
            steps = offset if isinstance(offset, list) else [offset]
            for step in steps:
                if not _isValidStep(step):
                    problems.append(f"hibás 'on' elem: '{step}'")

    if not note.get("title"):
        problems.append("hiányzik a 'title'")
    if not note.get("short") and not note.get("text"):
        problems.append("se 'short', se 'text' nincs")

    return problems


def loadNotes(path: str = NOTES_FILE) -> Dict[str, Dict[str, Any]]:
    """
    A megjegyzések betöltése és szerkezeti ellenőrzése. Hibás vagy hiányzó
    fájl, illetve hibás bejegyzés leállítja a programot, mint a többi
    readings-forrásnál.

    Returns:
        Dict[str, Dict[str, Any]]: azonosító -> bejegyzés, a fájl sorrendjében
    """
    try:
        with open(path, encoding="utf8") as f:
            notes = json.load(f)
    except FileNotFoundError:
        exit_with_error(f"Hiányzik a {path} fájl")
    except json.JSONDecodeError as e:
        exit_with_error(f"Hibás JSON a {path}-ben: {e}")

    for note_id, note in notes.items():
        problems = _validateNote(note)
        if problems:
            exit_with_error(f"{path}: '{note_id}': " + "; ".join(problems))

    return notes


def _sundayOfMonth(year: int, month: int, n: int) -> Optional[date]:
    """
    A hónap n-edik vasárnapja (n>0), vagy hátulról az |n|-edik (n<0);
    None, ha a hónapnak nincs ennyi vasárnapja.

    Examples:
        >>> _sundayOfMonth(2026, 4, -1)
        datetime.date(2026, 4, 26)
        >>> _sundayOfMonth(2026, 10, -2)
        datetime.date(2026, 10, 18)
        >>> _sundayOfMonth(2026, 7, 4)
        datetime.date(2026, 7, 26)
        >>> _sundayOfMonth(2026, 9, 1)
        datetime.date(2026, 9, 6)
        >>> _sundayOfMonth(2026, 2, 5) is None
        True
    """
    if n > 0:
        first = date(year, month, 1)
        day = first + timedelta(days=(6 - first.weekday()) % 7) + timedelta(weeks=n - 1)
    else:
        next_month_first = date(year + (month == 12), month % 12 + 1, 1)
        last = next_month_first - timedelta(days=1)
        day = last - timedelta(days=(last.weekday() + 1) % 7) - timedelta(weeks=-n - 1)
    return day if day.month == month else None


def _applyStep(anchor: date, step: Any) -> date:
    """
    Egy lépés a horgonytól (lásd a modul leírását).

    Examples:
        >>> _applyStep(date(2027, 1, 1), "previousSunday")   # péntek
        datetime.date(2026, 12, 27)
        >>> _applyStep(date(2026, 11, 22), "previousSunday")  # vasárnap -> az előző
        datetime.date(2026, 11, 15)
        >>> _applyStep(date(2026, 2, 3), "nextSunday")        # kedd
        datetime.date(2026, 2, 8)
        >>> _applyStep(date(2026, 11, 19), "nextSunday")      # csütörtök
        datetime.date(2026, 11, 22)
        >>> _applyStep(date(2026, 6, 29), "nearestSunday")    # hétfő -> előző vasárnap
        datetime.date(2026, 6, 28)
        >>> _applyStep(date(2027, 6, 29), "nearestSunday")    # kedd
        datetime.date(2027, 6, 27)
        >>> _applyStep(date(2025, 6, 29), "nearestSunday")    # maga vasárnap
        datetime.date(2025, 6, 29)
        >>> _applyStep(date(2028, 6, 29), "nearestSunday")    # csütörtök -> következő
        datetime.date(2028, 7, 2)
        >>> _applyStep(date(2026, 2, 18), -3)
        datetime.date(2026, 2, 15)
    """
    if isinstance(step, int):
        return anchor + timedelta(days=step)

    weekday = anchor.weekday()  # hétfő = 0 ... vasárnap = 6
    if step == "previousSunday":
        return anchor - timedelta(days=(weekday + 1) % 7 or 7)
    if step == "nextSunday":
        return anchor + timedelta(days=(6 - weekday) % 7 or 7)
    if step == "nearestSunday":
        forward = (6 - weekday) % 7
        return anchor + timedelta(days=forward if forward <= 3 else forward - 7)
    raise ValueError(f"ismeretlen lépés: {step!r}")


def _applyOffset(anchor: date, offset: Any) -> date:
    """
    Egy `on` elem kiértékelése: egy lépés, vagy lépések listája egymás után.

    Examples:
        >>> _applyOffset(date(2026, 6, 29), ["nearestSunday", -7])
        datetime.date(2026, 6, 21)
    """
    steps = offset if isinstance(offset, list) else [offset]
    for step in steps:
        anchor = _applyStep(anchor, step)
    return anchor


def _findAnchors(when: Dict[str, str], year: int, days: Dict[str, Any]) -> List[date]:
    """
    A `when` horgony-napjai. `date` és `sundayOfMonth` esetén az előző és a
    következő évre is (az évhatáron átnyúló `on` miatt); `readingsId` és
    `celebration` esetén csak az épp generált év napjai közül.

    Examples:
        >>> _findAnchors({"date": "01-01"}, 2026, {})
        [datetime.date(2025, 1, 1), datetime.date(2026, 1, 1), datetime.date(2027, 1, 1)]
        >>> _findAnchors({"sundayOfMonth": "10/-2"}, 2026, {})[1]
        datetime.date(2026, 10, 18)
    """
    kind, value = next(iter(when.items()))

    if kind == "date":
        month, day = map(int, value.split("-"))
        anchors = []
        for y in (year - 1, year, year + 1):
            try:
                anchors.append(date(y, month, day))
            except ValueError:  # pl. február 29. nem szökőévben
                pass
        return anchors

    if kind == "sundayOfMonth":
        month, n = map(int, value.split("/"))
        found = (_sundayOfMonth(y, month, n) for y in (year - 1, year, year + 1))
        return [d for d in found if d]

    anchors = []
    for iso, day_data in days.items():
        for celebration in day_data["celebration"]:
            if kind == "celebration":
                matches = celebration.get("name") == value
            else:
                readings_id = celebration.get("readingsId") or ""
                year_letter_match = _YEAR_LETTER_PATTERN.match(readings_id)
                matches = readings_id == value or (
                    year_letter_match is not None and year_letter_match.group(1) == value
                )
            if matches:
                anchors.append(date.fromisoformat(iso))
                break
    return anchors


def addNotesToDays(days: Dict[str, Dict[str, Any]], notes: Dict[str, Dict[str, Any]]) -> None:
    """
    Minden naphoz hozzáírja a `notes` listát (üres is lehet), a bejegyzések
    fájlbeli sorrendjében. IN-PLACE módosít.

    Ha egy `readingsId`/`celebration` bejegyzés egy évben egyetlen napra
    sem illik, az `error()`-ral jelez - elgépelés ellen. (A `skipIfSunday`
    miatti kimaradás nem hiba.)

    Args:
        days: egy év napjai, ISO-dátum -> napi batyu ({date, celebration})
        notes: loadNotes() eredménye
    """
    if not days:
        return

    year = int(next(iter(days))[:4])

    for day_data in days.values():
        day_data["notes"] = []

    for note_id, note in notes.items():
        anchors = _findAnchors(note["when"], year, days)
        if not anchors:
            error(f"Megjegyzés egyetlen napra sem illik: '{note_id}' ({year})")
            continue

        for anchor in anchors:
            if note.get("skipIfSunday") and anchor.weekday() == 6:
                continue
            for offset in note.get("on", [0]):
                iso = _applyOffset(anchor, offset).isoformat()
                if iso not in days:
                    continue
                if any(existing["id"] == note_id for existing in days[iso]["notes"]):
                    continue
                days[iso]["notes"].append({
                    "id": note_id,
                    "title": note["title"],
                    "short": note.get("short"),
                    "text": note.get("text"),
                })
