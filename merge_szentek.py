#!/usr/bin/env python3
"""
merge_szentek.py - IDEIGLENES script: sources/szentek.csv adatainak
biztonságos beillesztése/kiegészítése a readings/szentek.json-ban.

A readings/szentek.json kézzel finomított - a generateparts.py teljes
felülírása adatvesztéshez vezetne. Ez a script helyette:

1. Azokat a dátum-kulcsokat, amik a JSON-ban MÉG EGYÁLTALÁN NEM
   léteznek, teljesen beilleszti (olvasmány/zsoltár/szentlecke/
   alleluja/evangélium parts, ugyanúgy, mint a generateparts.py
   "szentek" ága).
2. A MÁR LÉTEZŐ bejegyzéseket (dátum ÉS név egyezik a CSV-vel) két
   új parts-elemmel egészíti ki, HA eddig még nincs ott:
   - "prayer_of_the_faithful" (a CSV 'egyetemeskonyorgesek' oszlopa) -
     az "evangélium" short_title-ű part UTÁN kerül
   - "biography" (a CSV 'eletrajz' oszlopa, "source":
     "igenaptar.katolikus.hu" mezővel) - a parts lista VÉGÉRE kerül
   Ez a két lépés sosem töröl és sosem ír felül meglévő tartalmat.
3. Minden más esetet (a dátum már foglalt, de a név nem egyezik;
   vagy a JSON-ban van dátum, amihez nincs CSV-sor) csak riportol,
   kézi döntésre - nem nyúl hozzá.

Ideiglenes eszköz - a sources/szentek.csv kézi átnézése/javítása után
törölhető.

Használat:
    python merge_szentek.py
"""

import csv
import json
import re
from typing import Any, Dict, List, Optional, Tuple

from lib import part_processor

CSV_PATH = "sources/szentek.csv"
JSON_PATH = "readings/szentek.json"
BIOGRAPHY_SOURCE = "igenaptar.katolikus.hu"

# Ugyanaz a regex, mint a generateparts.py-ban: MM-DD, opcionális
# betű-utótaggal (több szent egy napon)
_DATE_PATTERN = re.compile(r'^(\d{2})-(\d{2})([a-z]{0,1})$')


def canonical_date_id(raw_datum: str) -> str:
    """A CSV 'datum' mezőjének kanonikus (utótag nélküli) MM-DD alakja."""
    match = _DATE_PATTERN.match(raw_datum)
    if not match:
        return ""
    return f"{match.group(1)}-{match.group(2)}"


def buildReadingFromRow(row: Dict[str, str], reading_id: str) -> Dict[str, Any]:
    """
    Egy CSV sor átalakítása a readings/szentek.json-ban használt
    reading-objektummá (csak az alap olvasmányrészek) - ugyanaz a
    logika, mint a generateparts.py processCsvToJson()-jának "szentek"
    ága.
    """
    reading: Dict[str, Any] = {
        'igenaptarId': row.get("datum", ""),
        'name': row.get("nev", ""),
        'parts': []
    }

    if row.get('elsoolv', ''):
        part = part_processor.partFromReading(row['elsoolv'], reading_id)
        part['ref'] = row.get('elsoolvhely', '')
        reading['parts'].append(part)

    part = part_processor.partFromPsalm(row.get('zsoltar', ''))
    part['ref'] = row.get('zsoltarhely', '')
    reading['parts'].append(part)

    if row.get('masodikolv', ''):
        part = part_processor.partFromReading(row['masodikolv'], reading_id)
        part['ref'] = row.get('masodikolvhely', '')
        reading['parts'].append(part)

    if row.get('alleluja', ''):
        reading['parts'].append({
            'short_title': None,
            'ref': None,
            'teaser': row.get('alleluja', ''),
            'text': row.get('alleluja', '')
        })

    if row.get('evangelium', ''):
        part = part_processor.partFromReading(row['evangelium'], reading_id)
        part['ref'] = row.get('evhely', '')
        reading['parts'].append(part)

    return reading


def addExtraParts(reading: Dict[str, Any], row: Dict[str, str]) -> List[str]:
    """
    A CSV 'egyetemeskonyorgesek' -> "prayer_of_the_faithful" (az
    "evangélium" short_title-ű part után) és 'eletrajz' -> "biography"
    (a parts lista végén, "source" mezővel) hozzáadása, ha van hozzá
    tartalom a sorban, és még nincs ott (idempotens újrafuttatás).

    In-place módosítja a reading['parts']-ot.

    Returns:
        List[str]: a tényleg hozzáadott short_title-ek (riporthoz)
    """
    parts = reading.setdefault('parts', [])
    existing_titles = {p.get('short_title') for p in parts if isinstance(p, dict)}
    added_titles: List[str] = []

    prayer_text = (row.get('egyetemeskonyorgesek') or '').strip()
    if prayer_text and 'prayer_of_the_faithful' not in existing_titles:
        insert_at = len(parts)
        for i, part in enumerate(parts):
            if isinstance(part, dict) and part.get('short_title') == 'evangélium':
                insert_at = i + 1
                break
        parts.insert(insert_at, {
            'short_title': 'prayer_of_the_faithful',
            'text': row.get('egyetemeskonyorgesek', '')
        })
        added_titles.append('prayer_of_the_faithful')

    biography_text = (row.get('eletrajz') or '').strip()
    if biography_text and 'biography' not in existing_titles:
        parts.append({
            'short_title': 'biography',
            'text': row.get('eletrajz', ''),
            'source': BIOGRAPHY_SOURCE
        })
        added_titles.append('biography')

    return added_titles


def _findByName(entries: Any, name: str) -> Optional[Dict[str, Any]]:
    """Egy dict vagy dict-lista közül a névre egyező elem megkeresése."""
    candidates = entries if isinstance(entries, list) else [entries]
    for candidate in candidates:
        if isinstance(candidate, dict) and candidate.get('name', '').strip() == name:
            return candidate
    return None


def findMatchingEntry(szentek_json: Dict[str, Any], date_id: str, name: str) -> Optional[Dict[str, Any]]:
    """
    A (date_id, name) párhoz tartozó meglévő JSON-bejegyzés megkeresése.

    Előbb a dátum-kulcs alatt néz (ez a tipikus eset), de ha ott nincs
    névre egyező találat, átnézi az ÖSSZES kulcsot is - ez kapja el a
    mozgóünnepeket, amik nem dátum-, hanem szezon/kód-kulcs alatt
    szerepelnek (pl. "PUNK01", "HUS106Szombat"), ugyanazzal a névvel,
    mint a CSV-ben.

    Returns:
        Optional[Dict[str, Any]]: a bejegyzésre mutató referencia
        (in-place módosítható), vagy None, ha nincs névre egyező találat
    """
    name = name.strip()

    existing = szentek_json.get(date_id)
    if existing is not None:
        match = _findByName(existing, name)
        if match is not None:
            return match

    for key, entries in szentek_json.items():
        if key == date_id:
            continue
        match = _findByName(entries, name)
        if match is not None:
            return match

    return None


def main() -> None:
    with open(CSV_PATH, 'r', encoding='utf8') as f:
        csv_rows = list(csv.DictReader(f))
    print(f"Betöltve: {CSV_PATH} ({len(csv_rows)} sor)")

    with open(JSON_PATH, 'r', encoding='utf8') as f:
        szentek_json: Dict[str, Any] = json.load(f)
    print(f"Betöltve: {JSON_PATH} ({len(szentek_json)} kulcs)\n")

    # CSV sorok csoportosítása kanonikus dátum szerint
    rows_by_date: Dict[str, List[Dict[str, str]]] = {}
    bad_date_rows: List[Dict[str, str]] = []

    for row in csv_rows:
        date_id = canonical_date_id(row.get('datum', ''))
        if not date_id:
            bad_date_rows.append(row)
            continue
        rows_by_date.setdefault(date_id, []).append(row)

    added: List[Tuple[str, List[str]]] = []
    enriched: List[Tuple[str, str, List[str]]] = []
    unmatched: List[Tuple[str, str]] = []

    for date_id, rows in sorted(rows_by_date.items()):
        if date_id not in szentek_json:
            # Teljesen új dátum - biztonságos, nincs mit ütköznie
            readings = []
            for row in rows:
                reading = buildReadingFromRow(row, date_id)
                addExtraParts(reading, row)
                readings.append(reading)
            szentek_json[date_id] = readings[0] if len(readings) == 1 else readings
            added.append((date_id, [r.get('nev', '') for r in rows]))
            continue

        # A dátum már létezik - soronként próbálunk névre párosítani
        for row in rows:
            name = row.get('nev', '')
            match = findMatchingEntry(szentek_json, date_id, name)

            if match is None:
                unmatched.append((date_id, name))
                continue

            added_titles = addExtraParts(match, row)
            if added_titles:
                enriched.append((date_id, name, added_titles))

    # Árva JSON-bejegyzések: a dátum-kulcs nincs a CSV-ben egyáltalán
    all_csv_date_ids = set(rows_by_date.keys())
    orphans = sorted(set(szentek_json.keys()) - all_csv_date_ids)

    # --- Riportok ---
    print("=" * 60)
    print(f"ÚJ DÁTUM BEILLESZTVE ({len(added)} - a JSON-ban eddig nem létezett):")
    for date_id, names in added:
        print(f"  {date_id}: {', '.join(names)}")

    print(f"\nMEGLÉVŐ BEJEGYZÉS KIEGÉSZÍTVE ({len(enriched)} - prayer_of_the_faithful/biography):")
    for date_id, name, titles in enriched:
        print(f"  {date_id} {name}: +{', +'.join(titles)}")

    print(f"\nNEM PÁROSÍTHATÓ CSV SOR, ÁTNÉZENDŐ ({len(unmatched)} - a dátum foglalt, de a név nem egyezik semmivel):")
    for date_id, name in unmatched:
        existing = szentek_json[date_id]
        existing_names = (
            [existing.get('name', '')] if isinstance(existing, dict)
            else [e.get('name', '') for e in existing]
        )
        print(f"  {date_id}: CSV -> {name!r}, JSON-ban van -> {', '.join(existing_names)}")

    print(f"\nÁRVA JSON-BEJEGYZÉSEK ({len(orphans)} - nincs CSV-sor a dátumhoz):")
    for date_id in orphans:
        existing = szentek_json[date_id]
        existing_names = (
            [existing.get('name', '')] if isinstance(existing, dict)
            else [e.get('name', '') for e in existing]
        )
        looks_like_date = bool(_DATE_PATTERN.match(date_id))
        marker = "" if looks_like_date else "  (nem dátum-formátumú kulcs - valószínűleg szándékos)"
        print(f"  {date_id}: {', '.join(existing_names)}{marker}")

    if bad_date_rows:
        print(f"\nHIBÁS DÁTUM-FORMÁTUMÚ CSV SOROK ({len(bad_date_rows)}):")
        for row in bad_date_rows:
            print(f"  {row.get('datum', '')!r}: {row.get('nev', '')}")

    print("=" * 60)

    if not added and not enriched:
        print("\nNincs beillesztendő/kiegészítendő tartalom - a JSON-t nem módosítom.")
        return

    # Csak a felső szintű kulcsok rendezése (hogy az új dátumok a helyükre
    # kerüljenek, ne a fájl végére) - sort_keys=False a json.dumps-ban,
    # hogy a meglévő bejegyzések belső mezősorrendje (és így a diff) a
    # lehető legkisebb maradjon
    szentek_json = dict(sorted(szentek_json.items()))

    with open(JSON_PATH, 'w', encoding='utf8') as f:
        f.write(json.dumps(szentek_json, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
    print(f"\n{JSON_PATH} elmentve ({len(added)} új dátum, {len(enriched)} kiegészített bejegyzés).")


if __name__ == "__main__":
    main()
