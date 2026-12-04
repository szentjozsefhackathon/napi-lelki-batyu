#!/usr/bin/env python3
"""
merge_orokfopap.py - IDEIGLENES, egyszeri script: az "Örök Főpap" ünnep
egyetemeskönyörgésének (sources/szentek.csv, 05-23 sor) kézi átmásolása
a readings/vasA.json, vasB.json, vasC.json "OrokFopap" bejegyzéseibe.

Ez az ünnep NEM a szentek.json-ba tartozik (lásd lib/reading_processor.py
special_names: "A mi Urunk, Jézus Krisztus, az Örök Főpap" -> "OrokFopap"),
hanem a vasA/B/C.json-ba, évfolyam-specifikusan - de a könyörgés szövege
évfolyamtól független, ezért mindhárom fájlba ugyanaz kerül.

A CSV 'eletrajz' mezője ennél a sornál üres, ezért csak a
prayer_of_the_faithful part kerül be (nincs biography).

Idempotens: ha a part már ott van, nem ad hozzá újat.
"""

import csv
import json

CSV_PATH = "sources/szentek.csv"
TARGET_KEY = "OrokFopap"
TARGET_FILES = ["readings/vasA.json", "readings/vasB.json", "readings/vasC.json"]


def main() -> None:
    with open(CSV_PATH, 'r', encoding='utf8') as f:
        rows = list(csv.DictReader(f))

    row = next(
        r for r in rows
        if r.get('datum') == '05-23' and 'Főpap' in r.get('nev', '')
    )
    prayer_text = row.get('egyetemeskonyorgesek', '')
    print(f"CSV sor: {row['nev']!r}")
    print(f"egyetemeskonyorgesek hossza: {len(prayer_text)} karakter")

    for path in TARGET_FILES:
        with open(path, 'r', encoding='utf8') as f:
            data = json.load(f)

        entry = data[TARGET_KEY]
        parts = entry['parts']

        existing_titles = {
            p.get('short_title') for p in parts if isinstance(p, dict)
        }
        if 'prayer_of_the_faithful' in existing_titles:
            print(f"{path}: {TARGET_KEY} - már megvan, kihagyva")
            continue

        insert_at = len(parts)
        for i, part in enumerate(parts):
            if isinstance(part, dict) and part.get('short_title') == 'evangélium':
                insert_at = i + 1
                break

        parts.insert(insert_at, {
            'short_title': 'prayer_of_the_faithful',
            'text': prayer_text
        })

        with open(path, 'w', encoding='utf8') as f:
            f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
        print(f"{path}: {TARGET_KEY} kiegészítve prayer_of_the_faithful-lel (pozíció: {insert_at})")


if __name__ == "__main__":
    main()
