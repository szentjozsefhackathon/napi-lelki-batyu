#!/usr/bin/env python3
"""merge_karacsonyi_koznapok.py - IDEIGLENES script: a sources/olvasmanyok.csv
"KAR02{1..6}{Hetfo..Szombat}" kódú sorainak (azonosito 600-605) beillesztése
a readings/olvasmanyok.json-ba "01-07".."01-12" dátumkulcsok alá.

Háttér: a generátor ezekre a napokra ("karácsonyi idő 2. hét, hétfő..szombat")
a zsolozsma readingsBreviarId-jéből ("7.1.", "8.1." stb.) NAPTÁRI DÁTUM
alapú kódot képez ("01-07" stb.) - nem a CSV "kod" mezőjében lévő
hét+névnapi ("KAR021Hetfo" stb.) kódot. A CSV "nev" mezője (január 7./8./
9./10./11.) is megerősíti, hogy ezek FIX dátumhoz kötött olvasmányok,
ugyanúgy, mint a már meglévő readings/olvasmanyok.json "01-02"/"01-03"
bejegyzések. A 605-ös sor "nev"-je hibásan "Január 11."-et ír (duplikálva
a 604-et) - ez valójában január 12., a sorrend (Hetfo..Szombat =
jan.7..jan.12) alapján.

A "egyetemes könyörgések" blokk (title/intro/prayers/outro struktúra) a CSV
"egyetemeskonyorgesek" mezőjéből van kiparzolva (fordítva, mint a
lib/part_processor.flatten_prayer_of_the_faithful - az visszafelé rakja
össze a nyers szöveget).

Csak ÚJ (még nem létező) dátumkulcsokat hoz létre - nem ír felül
meglévőt. Idempotens.

Használat:
    python3 merge_karacsonyi_koznapok.py
"""

import csv
import json
import re
from typing import Any, Dict, List, Optional

from split_alleluja_tonus import split_tail

CSV_PATH = "sources/olvasmanyok.csv"
JSON_PATH = "readings/olvasmanyok.json"

# (azonosito, dátumkulcs) - a "nev" mező sorrendje alapján (lásd fent).
ROW_TO_DATE = {
    '600': '01-07',
    '601': '01-08',
    '602': '01-09',
    '603': '01-10',
    '604': '01-11',
    '605': '01-12',
}

_ITALIC_RE = re.compile(r'<i>\s*(.*?)\s*</i>', re.DOTALL)


def _strip_tags_ws(text: str) -> str:
    text = re.sub(r'<br\s*/?>', '', text)
    return re.sub(r'\s+', ' ', text).strip()


def parse_reading_block(raw: str, ending: str) -> Dict[str, Optional[str]]:
    """SZENTLECKE/EVANGÉLIUM jellegű mező szétszedése title/teaser/text/ending-re."""
    lines = [ln for ln in raw.split('\n')]
    # Üres (vagy csak "<br>") sorok eltávolítása az elejéről/végéről, de a
    # belső struktúra megtartása.
    while lines and lines[0].strip() == '':
        lines.pop(0)
    while lines and lines[-1].strip() == '':
        lines.pop()

    title = lines[0].strip()
    rest = lines[1:]

    # A cím utáni üres és/vagy önálló "<br>" sorok levágása (a forrásban
    # időnként egy üres sor ÉS egy külön "<br>" sor is van egymás után).
    while rest and rest[0].strip() in ('', '<br>'):
        rest.pop(0)

    teaser = None
    # Dőlt (<i>...</i>) teaser - akár több nyers soron át.
    if rest and rest[0].lstrip().startswith('<i>'):
        buf = []
        while rest:
            line = rest.pop(0)
            buf.append(line)
            if '</i>' in line:
                break
        joined = '\n'.join(buf)
        m = _ITALIC_RE.search(joined)
        if m:
            teaser = _strip_tags_ws(m.group(1))
        # A teaser blokk utáni üres/"<br>" sorok levágása.
        while rest and rest[0].strip() in ('', '<br>'):
            rest.pop(0)

    # Elől/hátul maradt üres sorok eltávolítása.
    while rest and rest[0].strip() == '':
        rest.pop(0)
    while rest and rest[-1].strip() == '':
        rest.pop()

    # A záró formula ("Ez az Isten igéje."/"Ezek az evangélium igéi.") és az
    # előtte álló üres/"<br>" sor levágása, ha ott van.
    if rest and rest[-1].strip() == ending:
        rest.pop()
        while rest and rest[-1].strip() in ('', '<br>'):
            rest.pop()

    text = '\n'.join(rest).strip()
    # Az utolsó bekezdés végén a forrásban gyakran marad egy felesleges
    # "<br>" (mert utána üres sor, majd a záró formula jön) - a már
    # meglévő bejegyzések (01-02/01-03) ezt nem tartalmazzák a text végén.
    text = re.sub(r'<br\s*/?>\s*$', '', text).strip()

    return {
        "short_title": None,  # a hívó tölti ki
        "ref": None,  # a hívó tölti ki
        "teaser": teaser,
        "title": title,
        "text": text,
        "ending": ending,
    }


def parse_psalm_block(raw: str) -> str:
    lines = [ln for ln in raw.split('\n') if ln.strip() != '']
    return '\n'.join(lines).strip()


def parse_prayer_of_the_faithful(raw: str) -> Dict[str, Any]:
    """Az "egyetemeskonyorgesek" nyers szöveg szétszedése title/intro/
    prayers/outro mezőkre - a lib.part_processor._format_prayer_of_the_faithful_block
    inverze."""
    lines = [ln.strip() for ln in raw.split('\n') if ln.strip() != '']

    intro = None
    outro_lines: List[str] = []
    prayers: List[str] = []

    i = 0
    if lines and lines[0].startswith('Pap:'):
        intro = lines[0][len('Pap:'):].strip().rstrip('<br>').strip()
        i = 1

    request_re = re.compile(r'^(?:Lektor:\s*)?(\d+)\.\s*(.*)$')
    last_pap_idx = None
    for idx in range(i, len(lines)):
        if lines[idx].startswith('Pap:'):
            last_pap_idx = idx

    for idx in range(i, len(lines)):
        line = lines[idx]
        if idx == last_pap_idx:
            continue
        m = request_re.match(line)
        if m:
            text = m.group(2).strip()
            text = re.sub(r'<br\s*/?>\s*$', '', text).strip()
            prayers.append(text)

    if last_pap_idx is not None:
        outro_line = lines[last_pap_idx][len('Pap:'):].strip()
        outro_line = re.sub(r'<br\s*/?>\s*$', '', outro_line).strip()
        outro_lines.append(outro_line)

    outro = ' '.join(outro_lines) if outro_lines else None

    return {
        "short_title": "egyetemes könyörgések",
        "title": None,
        "intro": intro,
        "prayers": prayers,
        "outro": outro,
    }


def main() -> None:
    with open(CSV_PATH, encoding='utf8') as f:
        rows_by_id = {r['azonosito']: r for r in csv.DictReader(f)}

    with open(JSON_PATH, encoding='utf8') as f:
        data: Dict[str, Any] = json.load(f)

    added = []
    skipped = []

    for azonosito, date_key in ROW_TO_DATE.items():
        row = rows_by_id.get(azonosito)
        if row is None:
            print(f"HIÁNYZIK a CSV-ből: azonosito={azonosito}")
            continue

        if date_key in data:
            skipped.append(date_key)
            continue

        szentlecke = parse_reading_block(row['elsoolv'], "Ez az Isten igéje.")
        szentlecke['short_title'] = 'szentlecke'
        szentlecke['ref'] = row['elsoolvhely'].strip()

        zsoltar = {
            "short_title": "zsoltár",
            "ref": row['zsoltarhely'].strip(),
            "teaser": parse_psalm_block(row['zsoltar']).split('\n', 1)[0],
            "text": parse_psalm_block(row['zsoltar']),
        }

        alleluja_raw = row['alleluja'].strip()
        split_result = split_tail(alleluja_raw)
        if split_result is not None:
            clean_text, ref, tone = split_result
            alleluja = {"short_title": "alleluja", "ref": ref, "text": clean_text, "tone": tone}
        else:
            print(f"  FIGYELEM ({date_key}): alleluja nem illeszkedik, nyers marad: {alleluja_raw!r}")
            alleluja = {"short_title": "alleluja", "ref": None, "teaser": alleluja_raw, "text": alleluja_raw}

        evangelium = parse_reading_block(row['evangelium'], "Ezek az evangélium igéi.")
        evangelium['short_title'] = 'evangélium'
        evangelium['ref'] = row['evhely'].strip()

        hivek = parse_prayer_of_the_faithful(row['egyetemeskonyorgesek'])

        day_num = int(date_key.split('-')[1])
        data[date_key] = {
            "igenaptarId": date_key,
            "name": f"Karácsonyi idő - január {day_num}.",
            "parts": [szentlecke, zsoltar, alleluja, evangelium, hivek],
        }
        added.append(date_key)

    print(f"Hozzáadva: {', '.join(added) if added else '(semmi)'}")
    print(f"Már létezett (kihagyva): {', '.join(skipped) if skipped else '(semmi)'}")

    if added:
        with open(JSON_PATH, 'w', encoding='utf8') as f:
            f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
        print(f"{JSON_PATH} elmentve.")


if __name__ == "__main__":
    main()
