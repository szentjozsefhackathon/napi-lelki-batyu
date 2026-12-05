#!/usr/bin/env python3
"""
fix_nested_alternative_konyorgesek.py - IDEIGLENES javító script.

Hiba: a merge_konyorgesek_vas.py (és a közös addExtraParts) azt feltételezte,
hogy egy entry['parts'] mindig lapos lista egyszerű short_title/text
part-okból. Van azonban egy harmadik alak is: amikor egy vasárnapnak KÉT
teljes alternatív olvasmány-készlete van (pl. Nagyböjt 3-5. vasárnapja B/C
évben, "Vagy vehető minden olvasmány az A évből"), a parts tömb 2 elemből
áll, mindegyik egy {"parts": [...]} (esetleg + "cause") dict, a TÉNYLEGES
olvasmányok ezen belül vannak.

Az addExtraParts ilyenkor a Kezdőének/Könyörgés-t a külső tömb elejére, a
Felajánló/Prefáció/Áldozási/Áldozás utáni könyörgés-t a végére szúrta be - a
2 beágyazott alternatíva KÖZÖTT/MELLETT, nem azokon BELÜL. Ez a
reading_processor.findReadings()-ben
    celebration['parts'] = possibility['parts'][0]['parts']
sort KeyError-ral hasalt el, mert possibility['parts'][0] immár a Kezdőének
dict volt, nem a beágyazott olvasmány-készlet.

Javítás: a 6 érintett bejegyzésnél (vasB/vasC NAB03/NAB04/NAB05) a külső
szintről kiszedi a 6 mezőt, és MINDKÉT beágyazott olvasmány-készlet elejére
(Kezdőének, Könyörgés) és végére (Felajánló könyörgés, Prefáció, Áldozási
ének, Áldozás utáni könyörgés) beilleszti - hiszen ezek a könyörgések
függetlenek attól, melyik olvasmány-alternatívát választják.

Idempotens: ha egy entry outer parts-ja már nem tartalmazza ezeket a
mezőket (mert már javítva van), nem nyúl hozzá.

Használat:
    python fix_nested_alternative_konyorgesek.py
"""

import json
from typing import Any, Dict, List

PRE_TITLES = ['Kezdőének', 'Könyörgés']
POST_TITLES = ['Felajánló könyörgés', 'Prefáció', 'Áldozási ének', 'Áldozás utáni könyörgés']
MOVABLE_TITLES = set(PRE_TITLES + POST_TITLES)

AFFECTED = {
    'readings/vasB.json': ['NAB03', 'NAB04', 'NAB05'],
    'readings/vasC.json': ['NAB03', 'NAB04', 'NAB05'],
}


def fix_entry(entry: Dict[str, Any]) -> bool:
    outer_parts: List[Any] = entry.get('parts') or []

    moved = {p.get('short_title'): p for p in outer_parts if isinstance(p, dict) and p.get('short_title') in MOVABLE_TITLES}
    if not moved:
        return False  # már javítva, vagy nincs mit javítani

    nested = [p for p in outer_parts if isinstance(p, dict) and 'parts' in p]
    if not nested:
        return False

    pre_items = [moved[t] for t in PRE_TITLES if t in moved]
    post_items = [moved[t] for t in POST_TITLES if t in moved]

    for nested_entry in nested:
        nested_entry['parts'][0:0] = [dict(item) for item in pre_items]
        nested_entry['parts'].extend(dict(item) for item in post_items)

    entry['parts'] = nested
    return True


def main() -> None:
    for json_path, keys in AFFECTED.items():
        with open(json_path, 'r', encoding='utf8') as f:
            data: Dict[str, Any] = json.load(f)

        fixed = []
        for key in keys:
            entry = data.get(key)
            if entry is None:
                continue
            entry = entry if not isinstance(entry, list) else entry[0]
            if fix_entry(entry):
                fixed.append(key)

        if fixed:
            with open(json_path, 'w', encoding='utf8') as f:
                f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
            print(f"{json_path}: javítva -> {', '.join(fixed)}")
        else:
            print(f"{json_path}: nincs javítandó (már rendben).")


if __name__ == "__main__":
    main()
