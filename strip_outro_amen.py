#!/usr/bin/env python3
"""
strip_outro_amen.py - IDEIGLENES, egyszeri script: a "Hívek könyörgése"
part-ok "outro" mezőjének végéről leszedi a "Hívek: Ámen." záradékot.

Ez a szöveg mindig ugyanaz, ezért nem a forrásban (readings/*.json) kell
tárolni - a megjelenítéskor a part_processor.py teszi oda (lásd
_format_prayer_of_the_faithful_block).

Idempotens: ha egy outro már nem végződik rá, nem nyúl hozzá.

Használat:
    python strip_outro_amen.py
"""

import json
import re

FILES = [
    "readings/szentek.json",
    "readings/vasA.json",
    "readings/vasB.json",
    "readings/vasC.json",
]

TRAILING_AMEN_PATTERN = re.compile(r'\s*Hívek:\s*Ámen\.?\s*$')


def iter_entries(data):
    for key, val in data.items():
        items = val if isinstance(val, list) else [val]
        for item in items:
            if isinstance(item, dict):
                yield key, item


def strip_block(block):
    outro = block.get('outro')
    if not outro:
        return False
    new_outro = TRAILING_AMEN_PATTERN.sub('', outro).strip()
    if new_outro != outro:
        block['outro'] = new_outro
        return True
    return False


def fix_entry(entry):
    changed = False
    for part in entry.get('parts') or []:
        if isinstance(part, dict) and part.get('short_title') == 'Hívek könyörgése':
            changed = strip_block(part) or changed
        elif isinstance(part, list):
            for block in part:
                if isinstance(block, dict) and block.get('short_title') == 'Hívek könyörgése':
                    changed = strip_block(block) or changed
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
