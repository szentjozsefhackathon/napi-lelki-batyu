#!/usr/bin/env python3
"""
fix_short_titles.py - IDEIGLENES, egyszeri script: két utólagos javítás a
prayer_of_the_faithful/biography part-okon (lásd parse_prayers.py,
apply_prayers.py):

1. "prayer_of_the_faithful" short_title -> "Hívek könyörgése"
   "biography" short_title -> "életrajz"
2. a több-alternatívás esetben (ahol a part helyén egy nyers lista áll,
   short_title nélkül) minden listaelem is kapjon short_title: "Hívek
   könyörgése" mezőt.

Idempotens: ha egy part már az új névvel/mezővel rendelkezik, nem nyúl hozzá.

Használat:
    python fix_short_titles.py
"""

import json

FILES = [
    "readings/szentek.json",
    "readings/vasA.json",
    "readings/vasB.json",
    "readings/vasC.json",
]

RENAME = {
    "prayer_of_the_faithful": "Hívek könyörgése",
    "biography": "életrajz",
}


def iter_entries(data):
    for key, val in data.items():
        items = val if isinstance(val, list) else [val]
        for item in items:
            if isinstance(item, dict):
                yield key, item


def fix_entry(entry):
    parts = entry.get("parts")
    if not parts:
        return False

    changed = False
    new_parts = []
    for part in parts:
        if isinstance(part, dict) and part.get("short_title") in RENAME:
            part["short_title"] = RENAME[part["short_title"]]
            changed = True
            new_parts.append(part)
        elif isinstance(part, list) and part and isinstance(part[0], dict) and "prayers" in part[0]:
            new_block = []
            for block in part:
                if "short_title" not in block:
                    block = {"short_title": "Hívek könyörgése", **block}
                    changed = True
                new_block.append(block)
            new_parts.append(new_block)
        else:
            new_parts.append(part)

    if changed:
        entry["parts"] = new_parts
    return changed


def main():
    for fn in FILES:
        with open(fn, encoding="utf-8") as f:
            data = json.load(f)

        n_changed = 0
        for key, entry in iter_entries(data):
            if fix_entry(entry):
                n_changed += 1

        if n_changed:
            with open(fn, "w", encoding="utf-8") as f:
                f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
        print(f"{fn}: {n_changed} bejegyzés javítva")


if __name__ == "__main__":
    main()
