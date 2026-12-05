#!/usr/bin/env python3
"""split_zsoltar.py - a "zsoltár" part-ok "teaser"/"text" nyers HTML-blobjának
szétszedése "response"/"responseRef"/"tone"/"verses" mezőkre.

A nyers "text" szerkezete:
    Válasz: <b>RESPONSE</b> EXTRA_INFO<br>
    Előénekes: V1 sor1<br>
    V1 sor2<br>
    Hívek: <b>RESPONSE</b><br>
    E: V2 sor1<br>
    V2 sor2<br>
    H: <b>RESPONSE</b><br>
    ...
    H: <b>RESPONSE</b>                      (utolsó, lezáró válasz-sor)

Az "EXTRA_INFO" (a RESPONSE-t záró </b> után, a sor végéig) a
versszám-jelzőt ("responseRef", pl. "Vö. 8a. vers.") és/vagy a
gregorián tónust ("tone") tartalmazza, a split_alleluja_tonus.py
tónus-kinyerő logikáját újrahasznosítva (ugyanazok a formátum-
variánsok: szám + opcionális betű/D-jelölés + "tónus" szó).

A "Hívek:"/"H:" válasz-megismétlő sorokat NEM tároljuk - azokat a
generálás építi vissza. A "verses" lista minden eleme egy
"Előénekes:"/"E:" blokk nyers szövege (a 2 félsoros versszak, belső
<br>-vel, ha eredetileg is 2 soros volt).

Idempotens: a már "response"+"verses" mezőkkel rendelkező part-okat
csak átnevezi (ha még "answer" a mezőnév), újra nem parse-olja.

Használat:
    python3 split_zsoltar.py
"""

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from split_alleluja_tonus import _TONE_RE, normalize_tone

FILES = [
    "readings/olvasmanyok.json",
    "readings/szentek.json",
    "readings/vasA.json",
    "readings/vasB.json",
    "readings/vasC.json",
    "readings/custom.json",
]

_TONUS_WORD_RE = re.compile(r'[Tt]ónus\.?,?\)?\s*$')
_HEADER_LABEL_RE = re.compile(r'^Válasz[.:]\s*', re.IGNORECASE)
_BOLD_RE = re.compile(r'^<b>(.*?)</b>(.*)$', re.DOTALL)
_TRAILING_PAREN_RE = re.compile(r'\s*(\([^()]*\))\s*$')
_LABEL_RE = re.compile(r'^(Előénekes|E|Hívek|H):\s*(.*)$')


def parse_header(line: str) -> Optional[Tuple[str, str]]:
    """A fejsor ("Válasz:"/"Válasz.") szétszedése (response, extra_info)
    páros. None, ha a sor nem fejsor."""
    m = _HEADER_LABEL_RE.match(line)
    if not m:
        return None
    rest = line[m.end():]

    star_prefix = ''
    sm = re.match(r'^(\*\s*)', rest)
    if sm:
        star_prefix = sm.group(1)
        rest = rest[sm.end():]

    bm = _BOLD_RE.match(rest)
    if bm:
        response = star_prefix + bm.group(1).strip()
        extra = bm.group(2)
    else:
        pm = _TRAILING_PAREN_RE.search(rest)
        if pm:
            response = star_prefix + rest[:pm.start()].strip()
            extra = pm.group(1)
        else:
            response = star_prefix + rest.strip()
            extra = ''

    return response.strip(), extra.strip()


def normalize_lines(raw: str) -> List[str]:
    """Nyers mező logikai sorokra bontása: a `<br>` a valódi sorhatár, a
    puszta `\\n` csak sorfolytatás (szóközzé alakítjuk)."""
    text = raw.replace('\r\n', '\n').replace('\r', '\n')
    text = re.sub(r'\n+', ' ', text)
    raw_parts = re.split(r'<br\s*/?>', text)
    lines = [re.sub(r'\s+', ' ', p).strip() for p in raw_parts]
    return [l for l in lines if l]


def split_extra_info(extra: str) -> Tuple[Optional[str], Optional[str]]:
    """A válasz utáni "EXTRA_INFO" szétszedése (responseRef, tone)."""
    extra = extra.strip()
    if not extra:
        return None, None

    m_paren = re.match(r'^\((.*)\)\.?$', extra)
    if m_paren:
        extra = m_paren.group(1).strip()

    m = _TONUS_WORD_RE.search(extra)
    if not m:
        ref = extra.rstrip('.,;').strip()
        return (ref or None), None

    before = extra[:m.start()]
    before = re.sub(r'[.,\s]+$', '', before)

    tm = _TONE_RE.search(before)
    if not tm:
        # "tónus" szó van, de nem sikerül számot/betűt kinyerni előtte -
        # a hívó jelzi "nem illeszkedik"-ként.
        raise ValueError(f"tónus nem elemezhető: {extra!r}")

    tone = normalize_tone(tm.group(0))
    before2 = before[:tm.start()]
    ref = before2.rstrip(' \t-–(').strip()
    ref = ref.rstrip('.,;').strip()
    return (ref or None), tone


def parse_psalm(text: str) -> Optional[Dict[str, Any]]:
    """A teljes "text" mező szétszedése. None, ha nem "Válasz:"-szal
    kezdődik (nem illeszkedik)."""
    lines = normalize_lines(text)
    if not lines:
        return None

    # Ha több "Válasz:"-sor is van (pl. "<i>vagy</i>"-jelzéssel elválasztott
    # összetett alternatívák egy mezőben), ezt nem szedjük szét - kézi
    # átnézésre hagyjuk, mint az alleluja hasonló eseteit.
    if sum(1 for line in lines if _HEADER_LABEL_RE.match(line)) > 1:
        return None

    # "Vagy: Alleluja. N. szám." - a válasz helyett (minden Hívek:/H:
    # ismétlésnél) választható egyszerű "Alleluja" is. A szám mindig a
    # tónus alapszámával egyezik (redundáns), ezért csak egy bool
    # jelzőt tárolunk, a "Vagy:" sorokat kiszűrjük a feldolgozás előtt.
    alleluia_valasz = any(re.match(r'^Vagy[.:]', line, re.IGNORECASE) for line in lines)
    lines = [line for line in lines if not re.match(r'^Vagy[.:]', line, re.IGNORECASE)]

    header = parse_header(lines[0])
    if header is None:
        return None

    response, extra = header

    try:
        response_ref, tone = split_extra_info(extra)
    except ValueError:
        return None

    # Ha a tónus a RESPONSE szövegébe ragadt bele (ritka eset: "Válasz:
    # <b>... (4 g. tónus)</b>" - a zárójel a </b>-n BELÜL van).
    if response_ref is None and tone is None:
        m_inline = re.search(r'\(([^()]*tónus[^()]*)\)\s*$', response, re.IGNORECASE)
        if m_inline:
            try:
                response_ref, tone = split_extra_info(m_inline.group(0))
            except ValueError:
                response_ref, tone = None, None
            if tone is not None:
                response = response[:m_inline.start()].strip()

    verses: List[str] = []
    current: List[str] = []
    for line in lines[1:]:
        lm = _LABEL_RE.match(line)
        if not lm:
            # Váratlan sor (nincs E:/Előénekes:/H:/Hívek: jelölő) -
            # hozzáfűzzük az aktuális vers-blokkhoz, ha van ilyen.
            if current:
                current.append(line)
            continue
        label, content = lm.group(1), lm.group(2).strip()
        if label in ('Előénekes', 'E'):
            if current:
                verses.append('<br>\n'.join(current))
            current = [content] if content else []
        elif label in ('Hívek', 'H'):
            if current:
                verses.append('<br>\n'.join(current))
                current = []
            # a válasz-ismétlés tartalmát nem tároljuk
        else:
            current.append(line)
    if current:
        verses.append('<br>\n'.join(current))

    if not verses:
        return None

    return {
        "response": response,
        "responseRef": response_ref,
        "tone": tone,
        "verses": verses,
        "alleluiaValasz": alleluia_valasz,
    }


def walk_parts(parts: List[Any], found: List[Dict[str, Any]]) -> None:
    for part in parts:
        if isinstance(part, dict):
            if 'parts' in part and isinstance(part['parts'], list):
                walk_parts(part['parts'], found)
            elif part.get('short_title') == 'zsoltár':
                found.append(part)
        elif isinstance(part, list):
            walk_parts(part, found)


def process_part(part: Dict[str, Any], unmatched: List[Dict[str, Any]]) -> str:
    # Már migrált (régi "answer" mezővel) - csak átnevezés.
    if 'answer' in part and 'verses' in part:
        part['response'] = part.pop('answer')
        part.setdefault('responseRef', None)
        part.setdefault('alleluiaValasz', False)
        part.pop('teaser', None)
        part.pop('text', None)
        return 'renamed'

    if 'response' in part and 'verses' in part:
        return 'already'

    text = part.get('text')
    if not text:
        unmatched.append(part)
        return 'unmatched'

    result = parse_psalm(text)
    if result is None:
        unmatched.append(part)
        return 'unmatched'

    part['response'] = result['response']
    part['responseRef'] = result['responseRef']
    part['tone'] = result['tone']
    part['verses'] = result['verses']
    part['alleluiaValasz'] = result['alleluiaValasz']
    part.pop('teaser', None)
    part.pop('text', None)
    return 'split'


def main() -> None:
    for fp in FILES:
        with open(fp, 'r', encoding='utf8') as f:
            data: Dict[str, Any] = json.load(f)

        found: List[Dict[str, Any]] = []
        for entry in data.values():
            entries = entry if isinstance(entry, list) else [entry]
            for e in entries:
                if isinstance(e, dict) and 'parts' in e:
                    walk_parts(e['parts'], found)

        counts = {'already': 0, 'renamed': 0, 'split': 0, 'unmatched': 0}
        unmatched: List[Dict[str, Any]] = []
        for part in found:
            status = process_part(part, unmatched)
            counts[status] += 1

        print(f"=== {fp}: {len(found)} zsoltár part ===")
        print(f"  already={counts['already']} renamed={counts['renamed']} "
              f"split={counts['split']} unmatched={counts['unmatched']}")
        for part in unmatched[:30]:
            print(f"  NEM ILLESZKEDIK: {part.get('text')!r:.200}")

        if counts['split'] or counts['renamed']:
            with open(fp, 'w', encoding='utf8') as f:
                f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
            print(f"  {fp} elmentve.")
        else:
            print(f"  {fp}: nincs módosítandó, nem mentve.")


if __name__ == "__main__":
    main()
