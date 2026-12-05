#!/usr/bin/env python3
"""
merge_konyorgesek_szive.py - IDEIGLENES script: a sources/konyorgesekszentek.csv
3 "Jézus Szentséges Szíve" sorának beillesztése - ezek NEM a readings/szentek.json-ba
kerülnek, hanem a megfelelő vasA/vasB/vasC.json "HUS105Pentek" bejegyzésébe (mert ez
mozgóünnep: a dátuma a Húsvéttól számított hét, nem egy fix MM-DD, ezért a
liturgikus év (A/B/C) szerint van tárolva, nem naptári dátum szerint - lásd
merge_konyorgesek_szentek.py riportját, ami ezt a 3 sort párosíthatatlannak jelezte).

A CSV "nev" mezőjében lévő évszámból (pl. "... - 2023") a liturgikus év betűje
kiszámolható: a lectionary 3 éves ciklusa szerint 2023=A, 2024=B, 2025=C (és így
periodikusan) - lásd readings/szentek.json meglévő, évszámmal ellátott bejegyzéseit
("2023 A év", "2024 B év", "2025 C év"), amik ugyanezt igazolják.

Ugyanazt az addExtraParts/compute_post_insert_index logikát használja, mint a
merge_konyorgesek_szentek.py (import), ugyanúgy idempotens.

Használat:
    python merge_konyorgesek_szive.py
"""

import csv
import json
import re
from typing import Any, Dict

from merge_konyorgesek_szentek import addExtraParts

CSV_PATH = "sources/konyorgesekszentek.csv"
JSON_PATHS = {
    'A': "readings/vasA.json",
    'B': "readings/vasB.json",
    'C': "readings/vasC.json",
}
ENTRY_KEY = "HUS105Pentek"

_YEAR_PATTERN = re.compile(r'(\d{4})')


def year_to_letter(year: int) -> str:
    """A 3 éves lectionary-ciklus szerint: ...2022=C, 2023=A, 2024=B, 2025=C..."""
    return {1: 'A', 2: 'B', 0: 'C'}[year % 3]


def main() -> None:
    with open(CSV_PATH, 'r', encoding='utf8') as f:
        csv_rows = list(csv.DictReader(f))

    szive_rows = [r for r in csv_rows if 'Szentséges Szíve' in (r.get('nev') or '')]
    print(f"'Jézus Szentséges Szíve' sor a CSV-ben: {len(szive_rows)}\n")

    rows_by_letter: Dict[str, Dict[str, str]] = {}
    for row in szive_rows:
        match = _YEAR_PATTERN.search(row.get('nev') or '')
        if not match:
            print(f"  KIHAGYVA (nincs évszám a névben): {row.get('nev')!r}")
            continue
        year = int(match.group(1))
        letter = year_to_letter(year)
        print(f"  {row.get('nev')!r} -> {year} -> {letter} év")
        rows_by_letter[letter] = row

    for letter, json_path in JSON_PATHS.items():
        row = rows_by_letter.get(letter)
        if row is None:
            print(f"\n{json_path}: nincs hozzá CSV-sor, kihagyva.")
            continue

        with open(json_path, 'r', encoding='utf8') as f:
            data: Dict[str, Any] = json.load(f)

        entry = data[ENTRY_KEY]
        entry = entry if not isinstance(entry, list) else entry[0]

        added = addExtraParts(entry, row)
        if added:
            with open(json_path, 'w', encoding='utf8') as f:
                f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
            print(f"\n{json_path} ({ENTRY_KEY}): +{', +'.join(added)}")
        else:
            print(f"\n{json_path} ({ENTRY_KEY}): nincs új mező (már korábban beillesztve).")


if __name__ == "__main__":
    main()
