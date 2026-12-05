#!/usr/bin/env python3
"""add_evk046szombat_II.py - IDEIGLENES script: a "EVK046Szombat" (4. évközi
hét szombat) II. évi olvasmány/zsoltár REFERENCIÁJÁNAK hozzáadása (a
felhasználó egy naptári forrásból csak a hivatkozásokat találta meg, a
teljes szöveg még nincs meg):

    1Kir 3,4-13 (olvasmány), Zsolt 118 (zsoltár) - a Mk 6,30-34 evangélium
    mindkét évben ugyanaz, azt nem kell duplikálni.

A szentlecke/olvasmány lista már létezik (I. évi variánssal) - ehhez
hozzáadja a II. évi csonkot (csak ref+cause, text/teaser/title/ending
None, amíg nincs teljes szöveg). A zsoltár eddig egyetlen dict volt -
azt listává alakítja (I. évi + II. évi csonk), az EVK036Szombat
mintájához hasonlóan.

Idempotens: ha a II. évi variáns már megvan, nem csinál semmit.
"""

import json

JSON_PATH = "readings/olvasmanyok.json"
KEY = "EVK046Szombat"


def main() -> None:
    with open(JSON_PATH, encoding='utf8') as f:
        data = json.load(f)

    entry = data[KEY]
    parts = entry['parts']

    # parts[0]: szentlecke/olvasmány lista
    reading_list = parts[0]
    if any(p.get('cause') == 'II. évben' for p in reading_list):
        print(f"{KEY}: a II. évi olvasmány már megvan, nincs mit tenni.")
        return

    reading_list.append({
        "short_title": "olvasmány",
        "ref": "1Kir 3,4-13",
        "teaser": None,
        "title": None,
        "text": None,
        "ending": None,
        "cause": "II. évben",
    })

    # parts[1]: zsoltár - eddig egyetlen dict, listává alakítjuk.
    psalm = parts[1]
    assert psalm.get('short_title') == 'zsoltár', psalm
    psalm['cause'] = 'I. évben'
    parts[1] = [
        psalm,
        {
            "short_title": "zsoltár",
            "ref": "Zsolt 118",
            "teaser": None,
            "text": None,
            "cause": "II. évben",
        },
    ]

    with open(JSON_PATH, 'w', encoding='utf8') as f:
        f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
    print(f"{KEY}: II. évi olvasmány/zsoltár referencia hozzáadva, elmentve.")


if __name__ == "__main__":
    main()
