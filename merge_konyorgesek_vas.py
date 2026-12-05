#!/usr/bin/env python3
"""
merge_konyorgesek_vas.py - IDEIGLENES script: sources/konyorgesek.csv adatainak
(kezdőének, könyörgés, felajánló könyörgés, prefáció, áldozási ének, áldozás
utáni könyörgés) beillesztése a readings/vasA.json, vasB.json, vasC.json
bejegyzéseibe.

A konyorgesekszentek.csv-vel (lásd merge_konyorgesek_szentek.py) ellentétben itt
a CSV "kod" mezője KÖZVETLENÜL megegyezik a vasA/B/C.json kulcsaival (pl. ADV01,
EVK01, HUS09) - nincs szükség dátum- vagy névpárosításra. Mivel ezek a
könyörgések/prefációk/énekek a vasárnapi liturgiában évenként (A/B/C) NEM
változnak (csak az olvasmányok), minden sor mindhárom fájlba ugyanazzal a
tartalommal kerül be.

Csak MEGLÉVŐ bejegyzéseket egészít ki - nem hoz létre új kulcsot és nem ír
felül meglévő mezőt. Ami nem párosítható, azt csak riportolja.

Beillesztés helye (lásd merge_konyorgesek_szentek.compute_post_insert_index):
    Kezdőének, Könyörgés, <meglévő: olvasmány/.../evangélium>,
    Felajánló könyörgés, Prefáció, Áldozási ének, Áldozás utáni könyörgés

Idempotens.

Használat:
    python merge_konyorgesek_vas.py
"""

import csv
import json
from typing import Any, Dict, List, Tuple

from merge_konyorgesek_szentek import addExtraParts

CSV_PATH = "sources/konyorgesek.csv"
JSON_PATHS = {
    'A': "readings/vasA.json",
    'B': "readings/vasB.json",
    'C': "readings/vasC.json",
}

# A CSV "kod" mezőjének ismert elírásai - a vasA/B/C.json-ban a helyes kulcs
KOD_ALIASES = {
    'EViKe09': 'EVK09',
    'EViKe10': 'EVK10',
}


def main() -> None:
    with open(CSV_PATH, 'r', encoding='utf8') as f:
        csv_rows = list(csv.DictReader(f))
    print(f"Betöltve: {CSV_PATH} ({len(csv_rows)} sor)\n")

    FIELDS = ['kezdoenek', 'konyorges', 'felajanlo', 'prefacio', 'aldozasi', 'aldozasutani']
    filled_rows = [row for row in csv_rows if any((row.get(f) or '').strip() for f in FIELDS)]
    print(f"Tartalommal rendelkező CSV-sor: {len(filled_rows)} / {len(csv_rows)}\n")

    for year, json_path in JSON_PATHS.items():
        with open(json_path, 'r', encoding='utf8') as f:
            data: Dict[str, Any] = json.load(f)

        enriched: List[Tuple[str, str, List[str]]] = []
        unchanged: List[Tuple[str, str]] = []
        unmatched: List[Tuple[str, str]] = []

        for row in filled_rows:
            kod = KOD_ALIASES.get(row['kod'], row['kod'])
            entry = data.get(kod)
            if entry is None:
                unmatched.append((row['kod'], row.get('nev', '')))
                continue
            entry = entry if not isinstance(entry, list) else entry[0]

            added = addExtraParts(entry, row)
            if added:
                enriched.append((kod, row.get('nev', ''), added))
            else:
                unchanged.append((kod, row.get('nev', '')))

        print("=" * 60)
        print(f"{json_path}")
        print(f"KIEGÉSZÍTETT BEJEGYZÉS ({len(enriched)}):")
        for kod, name, titles in enriched:
            print(f"  {kod} {name}: +{', +'.join(titles)}")

        if unchanged:
            print(f"MÁR KORÁBBAN BEILLESZTVE ({len(unchanged)}): {', '.join(k for k, _ in unchanged)}")

        if unmatched:
            print(f"NEM PÁROSÍTHATÓ ({len(unmatched)}):")
            for kod, name in unmatched:
                print(f"  {kod}: {name!r}")

        if enriched:
            with open(json_path, 'w', encoding='utf8') as f:
                f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
            print(f"{json_path} elmentve ({len(enriched)} kiegészített bejegyzés).")
        else:
            print(f"{json_path}: nincs beillesztendő tartalom, nem módosítva.")


if __name__ == "__main__":
    main()
