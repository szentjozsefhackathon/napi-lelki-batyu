#!/usr/bin/env python3
"""
merge_konyorgesek_szentek.py - IDEIGLENES script: sources/konyorgesekszentek.csv
adatainak (kezdőének, könyörgés, felajánló könyörgés, prefáció, áldozási ének,
áldozás utáni könyörgés) beillesztése a readings/szentek.json meglévő
bejegyzéseibe.

Csak MEGLÉVŐ bejegyzéseket egészít ki - nem hoz létre új dátum-kulcsot és nem
ír felül meglévő mezőt. A párosítás dátum (MM-DD, utótag nélkül) + név alapján
történik, a névben a kis eltéréseket (nagybetűk, vessők, gondolatjelek, "– FÜ"/
"– Ü" utótagok) figyelmen kívül hagyva. Ami így sem párosítható, azt csak
riportolja - kézi döntésre.

A beillesztés helye a parts tömbben:
    Kezdőének, Könyörgés, <meglévő: olvasmány/zsoltár/.../Hívek könyörgése>,
    Felajánló könyörgés, Prefáció, Áldozási ének, Áldozás utáni könyörgés,
    <meglévő: Életrajz, ha van>

Egyelőre csak {"short_title": ..., "text": ...} kerül be (nyers CSV-szöveg,
formázás nélkül) - a szépen formázott változat egy későbbi lépés.

Idempotens: egy már meglévő short_title-t nem ír felül, nem duplikál.

Használat:
    python merge_konyorgesek_szentek.py
"""

import csv
import json
import re
from typing import Any, Dict, List, Optional, Tuple

CSV_PATH = "sources/konyorgesekszentek.csv"
JSON_PATH = "readings/szentek.json"

PRE_FIELDS = [
    ('kezdoenek', 'kezdőének'),
    ('konyorges', 'könyörgés'),
]
POST_FIELDS = [
    ('felajanlo', 'felajánló könyörgés'),
    ('prefacio', 'prefáció'),
    ('aldozasi', 'áldozási ének'),
    ('aldozasutani', 'áldozás utáni könyörgés'),
]

# Ugyanaz a mintázat, mint a merge_szentek.py-ban: MM-DD, opcionális
# betű-utótaggal (több szent/mise egy napon)
_DATE_PATTERN = re.compile(r'^(\d{2})-(\d{2})([a-z]{0,1})$')

_PUNCT_PATTERN = re.compile(r'[,.;:–\-()]')
_WS_PATTERN = re.compile(r'\s+')

# Névösszehasonlításnál elhanyagolható/ismert eltérések: "főünnep" vs "ünnep"
# (nem tartalmi különbség), és pár elírás a CSV-ben vagy a JSON-ban
# (Timóteusz/Timóteus, Lórinc/Lőrinc) - mindkét alakot egyre kanonizáljuk.
_NAME_ALIASES = [
    (re.compile(r'\bfőünnep\b'), 'ünnep'),
    (re.compile(r'\btimóteusz\b'), 'timóteus'),
    (re.compile(r'\blórinc\b'), 'lőrinc'),
]


def canonical_date_id(raw_datum: str) -> str:
    """A CSV 'datum' mezőjének kanonikus (utótag nélküli) MM-DD alakja."""
    match = _DATE_PATTERN.match(raw_datum)
    if not match:
        return ""
    return f"{match.group(1)}-{match.group(2)}"


def normalize_name(name: str) -> str:
    """Névösszehasonlításhoz: kisbetűsít, írásjeleket/kötőjeleket kiszedi,
    a szóközöket összevonja - hogy a "– FÜ"/"– Ü" utótagok, vesszők,
    nagybetűzés ne akadályozzák a párosítást."""
    name = (name or '').replace('\xad', '')
    name = _PUNCT_PATTERN.sub(' ', name.lower())
    name = _WS_PATTERN.sub(' ', name).strip()
    for pattern, replacement in _NAME_ALIASES:
        name = pattern.sub(replacement, name)
    return name


def names_match(csv_name: str, json_name: str) -> bool:
    a, b = normalize_name(csv_name), normalize_name(json_name)
    if not a or not b:
        return False
    return a == b or a.startswith(b) or b.startswith(a)


def _findByName(entries: Any, name: str) -> Optional[Dict[str, Any]]:
    candidates = entries if isinstance(entries, list) else [entries]
    for candidate in candidates:
        if isinstance(candidate, dict) and names_match(name, candidate.get('name', '')):
            return candidate
    return None


def findMatchingEntry(szentek_json: Dict[str, Any], date_id: str, name: str) -> Optional[Dict[str, Any]]:
    """A (date_id, name) párhoz tartozó meglévő JSON-bejegyzés megkeresése.

    Előbb a dátum-kulcs alatt néz, majd - ha ott nincs találat - az ÖSSZES
    kulcsot átnézi, hogy a mozgóünnepeket (nem dátum-kulcs alatt) is elkapja."""
    if date_id:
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


def _short_title_of(part: Any) -> Optional[str]:
    if isinstance(part, dict):
        return part.get('short_title')
    if isinstance(part, list) and part and isinstance(part[0], dict):
        return part[0].get('short_title')
    return None


def compute_post_insert_index(parts: List[Any]) -> int:
    """Hova kerüljenek a Felajánló könyörgés/Prefáció/Áldozási ének/Áldozás
    utáni könyörgés részek: a "Hívek könyörgése" (vagy ha az nincs, az
    "evangélium") UTÁN, de az "életrajz" ELŐTT."""
    idx_biography = len(parts)
    for i, part in enumerate(parts):
        if _short_title_of(part) == 'életrajz':
            idx_biography = i
            break

    insert_at = None
    for i, part in enumerate(parts):
        if _short_title_of(part) == 'Hívek könyörgése':
            insert_at = i + 1

    if insert_at is None:
        for i, part in enumerate(parts):
            if _short_title_of(part) == 'evangélium':
                insert_at = i + 1

    if insert_at is None:
        insert_at = idx_biography

    return min(insert_at, idx_biography)


def addExtraParts(entry: Dict[str, Any], row: Dict[str, str]) -> List[str]:
    """A CSV sorból a még hiányzó short_title-ek beillesztése az entry
    parts tömbjébe, in-place. Visszaadja a tényleg hozzáadott short_title-eket."""
    parts = entry.setdefault('parts', [])
    existing_titles = {_short_title_of(p) for p in parts}
    added: List[str] = []

    pre_items = []
    for field, short_title in PRE_FIELDS:
        text = (row.get(field) or '').strip()
        if text and short_title not in existing_titles:
            pre_items.append({'short_title': short_title, 'text': row.get(field, '')})
            added.append(short_title)
    if pre_items:
        parts[0:0] = pre_items

    post_items = []
    for field, short_title in POST_FIELDS:
        text = (row.get(field) or '').strip()
        if text and short_title not in existing_titles:
            post_items.append({'short_title': short_title, 'text': row.get(field, '')})
            added.append(short_title)
    if post_items:
        insert_at = compute_post_insert_index(parts)
        parts[insert_at:insert_at] = post_items

    return added


def main() -> None:
    with open(CSV_PATH, 'r', encoding='utf8') as f:
        csv_rows = list(csv.DictReader(f))
    print(f"Betöltve: {CSV_PATH} ({len(csv_rows)} sor)")

    with open(JSON_PATH, 'r', encoding='utf8') as f:
        szentek_json: Dict[str, Any] = json.load(f)
    print(f"Betöltve: {JSON_PATH} ({len(szentek_json)} kulcs)\n")

    relevant_fields = [f for f, _ in PRE_FIELDS + POST_FIELDS]
    filled_rows = [
        row for row in csv_rows
        if any((row.get(f) or '').strip() for f in relevant_fields)
    ]
    print(f"Tartalommal rendelkező CSV-sor: {len(filled_rows)} / {len(csv_rows)}\n")

    enriched: List[Tuple[str, str, List[str]]] = []
    unmatched: List[Tuple[str, str]] = []
    unchanged: List[Tuple[str, str]] = []

    for row in filled_rows:
        date_id = canonical_date_id(row.get('datum', ''))
        name = row.get('nev', '')

        match = findMatchingEntry(szentek_json, date_id, name)
        if match is None:
            unmatched.append((row.get('datum', ''), name))
            continue

        added_titles = addExtraParts(match, row)
        if added_titles:
            enriched.append((row.get('datum', ''), name, added_titles))
        else:
            unchanged.append((row.get('datum', ''), name))

    print("=" * 60)
    print(f"KIEGÉSZÍTETT BEJEGYZÉS ({len(enriched)}):")
    for date_id, name, titles in enriched:
        print(f"  {date_id} {name}: +{', +'.join(titles)}")

    if unchanged:
        print(f"\nMÁR KORÁBBAN BEILLESZTVE, NEM VÁLTOZOTT ({len(unchanged)}):")
        for date_id, name in unchanged:
            print(f"  {date_id} {name}")

    print(f"\nNEM PÁROSÍTHATÓ CSV SOR, ÁTNÉZENDŐ ({len(unmatched)}):")
    for date_id, name in unmatched:
        print(f"  {date_id}: {name!r}")
    print("=" * 60)

    if not enriched:
        print("\nNincs beillesztendő tartalom - a JSON-t nem módosítom.")
        return

    with open(JSON_PATH, 'w', encoding='utf8') as f:
        f.write(json.dumps(szentek_json, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
    print(f"\n{JSON_PATH} elmentve ({len(enriched)} kiegészített bejegyzés).")


if __name__ == "__main__":
    main()
