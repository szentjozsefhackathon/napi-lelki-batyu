#!/usr/bin/env python3
"""
apply_prayers.py - IDEIGLENES, egyszeri script: a parse_prayers.py-ban
kidolgozott és bevált (270/270 tiszta) parser alkalmazása - a
prayer_of_the_faithful part-ok nyers "text" mezőjét lecseréli a
title/intro/prayers/outro szerkezetre.

Egy blokk esetén:
    {"short_title": "prayer_of_the_faithful", "title": ..., "intro": ...,
     "prayers": [...], "outro": ...}

Több alternatív blokk esetén a part HELYÉN (a parts listában) egy nyers
lista áll, short_title nélkül:
    [{"title": ..., "intro": ..., "prayers": [...], "outro": ...}, ...]

Csak azokat a part-okat alakítja át, amelyeknek még van "text" mezőjük -
így kétszeri futtatás biztonságos (a már átalakított part-okat kihagyja).

Használat:
    python apply_prayers.py
"""

import json

from parse_prayers import FILES, iter_entries, parse_prayer


def transform_entry(entry):
    parts = entry.get("parts")
    if not parts:
        return False

    changed = False
    new_parts = []
    for part in parts:
        if not (
            isinstance(part, dict)
            and part.get("short_title") == "prayer_of_the_faithful"
            and "text" in part
        ):
            new_parts.append(part)
            continue

        result, errors, n_blocks = parse_prayer(part["text"])
        if result is None:
            raise RuntimeError(f"nem sikerült feldolgozni: {errors}")

        if isinstance(result, list):
            new_parts.append([
                {
                    "title": r["title"],
                    "intro": r["intro"],
                    "prayers": r["requests"],
                    "outro": r["outro"],
                }
                for r in result
            ])
        else:
            new_parts.append({
                "short_title": "prayer_of_the_faithful",
                "title": result["title"],
                "intro": result["intro"],
                "prayers": result["requests"],
                "outro": result["outro"],
            })
        changed = True

    if changed:
        entry["parts"] = new_parts
    return changed


def main():
    for fn in FILES:
        with open(fn, encoding="utf-8") as f:
            data = json.load(f)

        n_changed = 0
        for key, entry in iter_entries(data):
            if transform_entry(entry):
                n_changed += 1

        if n_changed:
            with open(fn, "w", encoding="utf-8") as f:
                f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
        print(f"{fn}: {n_changed} bejegyzés átalakítva")


if __name__ == "__main__":
    main()
