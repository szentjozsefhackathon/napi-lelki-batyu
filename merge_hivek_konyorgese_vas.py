#!/usr/bin/env python3
"""merge_hivek_konyorgese_vas.py - IDEIGLENES script: a sources/vasA.csv,
vasB.csv, vasC.csv "egyetemeskonyorgesek" oszlopának beillesztése a
readings/vasA.json, vasB.json, vasC.json megfelelő (kod szerint
párosított) bejegyzéseibe, "egyetemes könyörgések" part-ként
title/intro/prayers/outro struktúrában (mint a meglévő OrokFopap minta).

Csak az 1. fázis (nyers/strukturált átvitel) - a szöveg szépítése külön,
későbbi lépés (lásd plans/2026-12-05-hivek-konyorgese-vasarnapok.md).

Sortörés-kezelés: a forrásban az intro/outro szövegek gyakran `<br>`
NÉLKÜL, puszta sorfolytatásként törnek - ezért előbb minden nyers
sortörést szóközzé alakítunk, és csak a `<br>` jelöli a valódi logikai
sorhatárt.

Több "egyetemes könyörgések" blokk egy mezőben (pl. HUS08 Pünkösdvasárnap,
"vagy pünkösdre II." jelzéssel elválasztva, 2 "Pap:"-pár) - ilyenkor a
part lista lesz (minden "Pap:"-pár egy-egy blokk).

Beillesztés helye: evangélium után, Felajánló könyörgés előtt (ha van
ilyen rész), különben a parts végére - lásd compute_post_insert_index
logikáját a merge_konyorgesek_szentek.py-ban, itt egyszerűsítve.

Idempotens: csak akkor nyúl egy bejegyzéshez, ha még nincs benne
"egyetemes könyörgések" part.

Használat:
    python3 merge_hivek_konyorgese_vas.py
"""

import copy
import csv
import json
import re
from typing import Any, Dict, List

JSON_PATHS = {
    'vasA': "readings/vasA.json",
    'vasB': "readings/vasB.json",
    'vasC': "readings/vasC.json",
}
CSV_PATHS = {
    'vasA': "sources/vasA.csv",
    'vasB': "sources/vasB.csv",
    'vasC': "sources/vasC.csv",
}

_ITALIC_FULL_RE = re.compile(r'^<i>.*</i>$')
_REQUEST_RE = re.compile(r'^(?:Lektor:\s*)?(\d+)\.\s*(.*)$')


def normalize_lines(raw: str) -> List[str]:
    """Nyers CSV-mező logikai sorokra bontása: a `<br>` a valódi
    sorhatár, a puszta `\\n` csak sorfolytatás (szóközzé alakítjuk), a
    csak-"<i>...</i>" jelölő sorokat (pl. "(Összetett kézzel)") kiszűrjük."""
    text = raw.replace('\r\n', '\n').replace('\r', '\n')
    text = re.sub(r'\n+', ' ', text)
    raw_parts = re.split(r'<br\s*/?>', text)
    lines = []
    for part in raw_parts:
        part = re.sub(r'\s+', ' ', part).strip()
        if part and not _ITALIC_FULL_RE.match(part):
            lines.append(part)
    return lines


def parse_prayer_blocks(raw: str) -> List[Dict[str, Any]]:
    """Egy "egyetemeskonyorgesek" mező szétszedése 1 (vagy ritkán 2+)
    "egyetemes könyörgések" blokkra. Minden egymást követő "Pap:"-pár egy
    blokk (intro, majd a köztük lévő számozott kérések, majd outro)."""
    lines = normalize_lines(raw)
    pap_indices = [i for i, line in enumerate(lines) if line.startswith('Pap:')]

    blocks = []
    for j in range(0, len(pap_indices) - 1, 2):
        intro_idx = pap_indices[j]
        outro_idx = pap_indices[j + 1]
        intro = lines[intro_idx][len('Pap:'):].strip()
        outro = lines[outro_idx][len('Pap:'):].strip()

        prayers = []
        for k in range(intro_idx + 1, outro_idx):
            m = _REQUEST_RE.match(lines[k])
            if m:
                prayers.append(m.group(2).strip())

        blocks.append({
            "short_title": "egyetemes könyörgések",
            "title": None,
            "intro": intro,
            "prayers": prayers,
            "outro": outro,
        })

    return blocks


def compute_insert_index(parts: List[Any]) -> int:
    """Hová kerüljön a "egyetemes könyörgések": evangélium után, Felajánló
    könyörgés előtt - ha nincs ilyen határ, a parts végére."""
    def short_title_of(part):
        if isinstance(part, dict):
            return part.get('short_title')
        if isinstance(part, list) and part and isinstance(part[0], dict):
            return part[0].get('short_title')
        return None

    for i, part in enumerate(parts):
        if short_title_of(part) == 'Felajánló könyörgés':
            return i

    insert_at = None
    for i, part in enumerate(parts):
        if short_title_of(part) == 'evangélium':
            insert_at = i + 1
    if insert_at is not None:
        return insert_at

    return len(parts)


def is_nested_alternative(part: Any) -> bool:
    """Beágyazott TELJES alternatíva (pl. NAB03-05 vasB/C: "Vagy vehető
    minden olvasmány az A évből") - saját "parts" kulccsal, nem leveles
    dict."""
    return isinstance(part, dict) and 'parts' in part


def has_hivek_konyorgese(parts: List[Any]) -> bool:
    for part in parts:
        if is_nested_alternative(part):
            if has_hivek_konyorgese(part['parts']):
                return True
            continue
        if isinstance(part, dict) and part.get('short_title') == 'egyetemes könyörgések':
            return True
        if isinstance(part, list) and part and isinstance(part[0], dict) \
                and part[0].get('short_title') == 'egyetemes könyörgések':
            return True
    return False


def insert_hivek_konyorgese(parts: List[Any], new_part: Any) -> None:
    """A "egyetemes könyörgések" beillesztése - ha a parts beágyazott TELJES
    alternatívákat tartalmaz (lásd is_nested_alternative), mindegyikbe
    külön (saját másolattal) kerül be, nem a külső szintre."""
    nested = [p for p in parts if is_nested_alternative(p)]
    if nested:
        for alt in nested:
            insert_hivek_konyorgese(alt['parts'], copy.deepcopy(new_part))
        return

    insert_at = compute_insert_index(parts)
    parts[insert_at:insert_at] = [new_part]


def main() -> None:
    for name, json_path in JSON_PATHS.items():
        csv_path = CSV_PATHS[name]
        with open(csv_path, encoding='utf8') as f:
            rows = list(csv.DictReader(f))

        with open(json_path, encoding='utf8') as f:
            data: Dict[str, Any] = json.load(f)

        added = []
        skipped_existing = []
        skipped_empty = []
        multi_block = []

        for row in rows:
            kod = row['kod']
            entry = data.get(kod)
            if entry is None:
                print(f"  {name}: HIÁNYZIK a JSON-ból: {kod}")
                continue
            entry = entry if not isinstance(entry, list) else entry[0]
            parts = entry['parts']

            if has_hivek_konyorgese(parts):
                skipped_existing.append(kod)
                continue

            raw = row.get('egyetemeskonyorgesek') or ''
            if not raw.strip():
                skipped_empty.append(kod)
                continue

            blocks = parse_prayer_blocks(raw)
            if not blocks:
                print(f"  {name}: NEM SIKERÜLT SZÉTSZEDNI: {kod}")
                continue

            new_part = blocks[0] if len(blocks) == 1 else blocks
            insert_hivek_konyorgese(parts, new_part)
            added.append(kod)
            if len(blocks) > 1:
                multi_block.append(kod)

        print(f"=== {json_path} ===")
        print(f"  hozzáadva ({len(added)}): {', '.join(added)}")
        if multi_block:
            print(f"  TÖBB BLOKKOS (lista): {', '.join(multi_block)}")
        if skipped_existing:
            print(f"  már megvolt ({len(skipped_existing)}): {', '.join(skipped_existing)}")
        if skipped_empty:
            print(f"  üres CSV mező ({len(skipped_empty)}): {', '.join(skipped_empty)}")

        if added:
            with open(json_path, 'w', encoding='utf8') as f:
                f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
            print(f"  {json_path} elmentve.")
        else:
            print(f"  {json_path}: nincs módosítandó, nem mentve.")


if __name__ == "__main__":
    main()
