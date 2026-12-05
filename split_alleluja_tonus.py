#!/usr/bin/env python3
"""split_alleluja_tonus.py - IDEIGLENES script: az "alleluja" és
"evangélium előtti vers" part-ok text mezőjének végén lévő bibliai hely +
gregorián tónus jelölés (pl. " Lk 4,18 – 7 b. tónus.", "(Iz 55,6 – 8 G.
tónus.)") szétszedése külön "ref" és "tone" mezőkre.

Az eredmény: a "teaser" kulcs törölve (nem ""-re állítva - lásd
plans/2026-12-05-alleluja-tonus-ref-szetszedese.md Döntések), a "text"
csak a tiszta idézet, "ref" a bibliai hely (vagy None), "tone" a tónus
jelölés (vagy None).

Idempotens: a már konvertált part-okat (nincs benne "teaser" kulcs)
kihagyja. A már kézzel kitöltött "ref"-tel, de tónus nélküli
kivételeket (OrokFopap, EVK025Pentek) csak tisztítja (teaser törlése,
"tonus" elírás -> "tone").

Használat:
    python3 split_alleluja_tonus.py
"""

import json
import re
from typing import Any, Dict, List, Optional, Tuple

FILES = [
    "readings/olvasmanyok.json",
    "readings/szentek.json",
    "readings/vasA.json",
    "readings/vasB.json",
    "readings/vasC.json",
    "readings/custom.json",
]

TARGET_TITLES = {"alleluja", "evangélium előtti vers"}

# Kézzel ellenőrzött kivételek azokra az esetekre, ahol a forrásban hiányos
# vagy hibás a tónus-jelölés (nincs szám, vagy egyáltalán nincs "tónus" szó
# sem), de a pontosan megegyező szövegű, más napokon szereplő bejegyzésekből
# egyértelműen kiderül a helyes ref/tónus. Kulcs: az eredeti, teljes "text".
MANUAL_OVERRIDES: Dict[str, Tuple[str, Optional[str], Optional[str]]] = {
    # EVK192Kedd (olvasmanyok.json) - ugyanez a szöveg "Mt 11,29ab – 2. tónus."
    # formában szerepel máshol (pl. szentek.json, vasA/B/C.json).
    'Vegyétek magatokra igámat, és tanuljatok tőlem, * mert szelíd vagyok és alázatos szívű! Mt 11,29ab': (
        'Vegyétek magatokra igámat, és tanuljatok tőlem, * mert szelíd vagyok és alázatos szívű!',
        'Mt 11,29ab', '2',
    ),
    # EVK193Szerda (olvasmanyok.json) - a "hirdetését" szövegű változat
    # máshol mindig "2Kor 5,19 – 9. tónus." formában van (a "igéit"/"igéjét"
    # szövegű változat más tónust - "4 g" - használ, az nem ez).
    'Isten kiengesztelődött Krisztusban a bűnös világgal, * és ránk bízta a kiengesztelődés hirdetését. 2Kor 5,19': (
        'Isten kiengesztelődött Krisztusban a bűnös világgal, * és ránk bízta a kiengesztelődés hirdetését.',
        '2Kor 5,19', '9',
    ),
    # 02-21 (szentek.json) - ugyanez a szöveg "Jn 15,9b.5b – 1. tónus."
    # formában szerepel máshol is.
    'Jézus mondja: † Maradjatok meg szeretetemben! * Aki bennem marad, és én őbenne, az bőséges termést hoz. Jn 15,9b.5b – tónus.': (
        'Jézus mondja: † Maradjatok meg szeretetemben! * Aki bennem marad, és én őbenne, az bőséges termést hoz.',
        'Jn 15,9b.5b', '1',
    ),
    # 04-04 (szentek.json) - az "énbennem" szövegű változat máshol mindig
    # "Vö. Jn 15,5 – 4 g. tónus." (az "Aki bennem marad...hoz”." idézőjeles,
    # "bennem" szövegű változat más tónust - "9" - használ, az nem ez).
    'Jézus mondja: † Én vagyok a szőlőtő, ti pedig a szőlővesszők. * Aki énbennem marad, és én őbenne, az bő termést hoz. Vö. Jn 15,5 – g. tónus.': (
        'Jézus mondja: † Én vagyok a szőlőtő, ti pedig a szőlővesszők. * Aki énbennem marad, és én őbenne, az bő termést hoz.',
        'Vö. Jn 15,5', '4 g',
    ),
    # HUS074Csutortok (olvasmanyok.json) - a forrásban itt tényleg hiányzik
    # a tónus száma ("– tónus."), és nincs máshol ugyanilyen szövegű
    # bejegyzés, amiből ki lehetne következtetni - a ref szétszedhető, a
    # tónus marad None (lásd a terv "Nyitott kérdések" pontját).
    'Jézus mondja: † „Legyenek mindnyájan egy: amint te, Atyám bennem vagy és én tebenned, * s így elhiggye a világ, hogy te küldtél engem!” Jn 17,21 – tónus.': (
        'Jézus mondja: † „Legyenek mindnyájan egy: amint te, Atyám bennem vagy és én tebenned, * s így elhiggye a világ, hogy te küldtél engem!”',
        'Jn 17,21', None,
    ),
}

# A tónus "törzse": szám, utána opcionálisan egy betű (a/b/g/G/...) vagy a
# "D" + felső index "2" jelölés (tonus peregrinus), köztük tetszőleges
# whitespace/pont engedve (pl. "8. G", "4g", "1 D<sup><small>2</small></sup>").
_D2_MARKUP = (
    r'D\s*(?:'
    r'<sup>\s*<small>\s*2\s*</small>\s*</sup>'
    r'|<small>\s*<sup>\s*2\s*</sup>\s*</small>'
    r'|2'
    r')'
)
_TONE_CORE = rf'\d+(?:\s*\.?\s*(?:{_D2_MARKUP}|[a-zA-Z]))?'
_TONE_RE = re.compile(_TONE_CORE + r'$')

# "tónus"/"Tónus" szó utolsó előfordulása, utána megengedett néhány záró
# karakter (pont, vessző, zárójel, whitespace) a string végéig.
_TONUS_WORD_RE = re.compile(r'[Tt]ónus\.?,?\)?\s*$')
_TONUS_WORD_FINDALL_RE = re.compile(r'[Tt]ónus')


def normalize_tone(raw: str) -> str:
    """A matchelt tónus-törzs egységes formára hozása: "8. G"->"8 G",
    "4g"->"4 g", "1D<small><sup>2</sup></small>"->"1 D<sup><small>2</small></sup>"."""
    raw = raw.strip()
    m = re.match(r'^(\d+)\s*\.?\s*(.*)$', raw, re.DOTALL)
    assert m, raw
    num, suffix = m.group(1), m.group(2).strip()
    if not suffix:
        return num
    d2 = re.match(
        r'^D\s*(?:<sup>\s*<small>\s*2\s*</small>\s*</sup>'
        r'|<small>\s*<sup>\s*2\s*</sup>\s*</small>'
        r'|2)$',
        suffix,
    )
    if d2:
        return f'{num} D<sup><small>2</small></sup>'
    return f'{num} {suffix}'


# Bibliai könyv-rövidítések (a Hivatalos kiadásokban és a korpuszban
# használt forma) - a nem zárójeles esetekben ez alapján ismerjük fel,
# honnan kezdődik a hivatkozás a megmaradt szövegben (ld.
# inspect_alleluja3.py riportja a zárójeles esetek alapján, kibővítve a
# teljes ÓSZ/ÚSZ könyvlistával).
BOOK_ABBREVS = {
    'Ter', 'Kiv', 'Lev', 'Szám', 'MTörv', 'Józs', 'Bír', 'Rút',
    '1Sám', '2Sám', '1Kir', '2Kir', '1Krón', '2Krón', 'Ezd', 'Neh',
    'Tób', 'Jud', 'Eszt', '1Makk', '2Makk', 'Jób', 'Zsolt', 'Péld',
    'Préd', 'Koh', 'Én', 'Bölcs', 'Sir', 'Iz', 'Jer', 'JSir', 'Siralm',
    'Bár', 'Ez', 'Dán', 'Óz', 'Jo', 'Joel', 'Ám', 'Abd', 'Jón', 'Mik',
    'Náh', 'Hab', 'Szof', 'Agg', 'Zak', 'Mal',
    'Mt', 'Mk', 'Lk', 'Jn', 'ApCsel', 'Róm', '1Kor', '2Kor', 'Gal',
    'Ef', 'Fil', 'Kol', '1Tessz', '2Tessz', '1Tim', '2Tim', 'Tit',
    'Filem', 'Zsid', 'Jak', '1Pét', '2Pét', '1Jn', '2Jn', '3Jn', 'Júd',
    'Jel',
}
_CONNECTOR_WORDS = {'és', 'idézi'}
_TOKEN_RE = re.compile(r'\S+')


def _token_is_citation(tok: str) -> bool:
    bare = tok.rstrip('.,;')
    if bare in {'Vö', ''}:
        return True
    if bare in _CONNECTOR_WORDS:
        return True
    if bare and bare[0].isdigit():
        return True
    if bare in BOOK_ABBREVS:
        return True
    for abbr in BOOK_ABBREVS:
        if bare.startswith(abbr) and len(bare) > len(abbr) and bare[len(abbr)].isdigit():
            return True
    return False


def _extract_ref(ref_part: str) -> Tuple[str, Optional[str]]:
    """ref_part (az idézet + a ráragasztott bibliai hely, elválasztó és
    tónus nélkül) végéről lefejti a bibliai hivatkozást, ha talál ilyet.
    Visszaad (clean_text, ref_or_None) páros."""
    tokens = list(_TOKEN_RE.finditer(ref_part))
    start_idx = len(ref_part)
    consumed = 0
    for tok_match in reversed(tokens):
        if not _token_is_citation(tok_match.group(0)):
            break
        start_idx = tok_match.start()
        consumed += 1

    if consumed == 0:
        return ref_part.strip(), None

    ref_candidate = ref_part[start_idx:].strip()
    if not any(ch.isdigit() for ch in ref_candidate):
        # Csupa kötőszó/"Vö." lenne a hivatkozás - nincs tényleges hely.
        return ref_part.strip(), None

    clean_text = ref_part[:start_idx].rstrip()
    ref = re.sub(r'\s+', ' ', ref_candidate).strip().rstrip('.,;').strip()
    return clean_text, ref


def split_tail(text: str) -> Optional[Tuple[str, Optional[str], str]]:
    """Megkísérli levágni a text végéről a "<ref> – <tónus>. tónus."
    lezárást. Siker esetén (clean_text, ref_or_None, tone) hármast ad
    vissza, kudarc esetén None-t (nincs felismerhető minta)."""
    # Ha a "tónus" szó TÖBBSZÖR szerepel, az összetett, egy text mezőbe
    # írt "Vagy:"/"<i>vagy</i>" alternatívákat jelez (mindegyiknek saját
    # tónus-jelölése van) - ezt nem lehet biztonságosan csak az utolsó
    # előfordulás alapján szétszedni, inkább kézi átnézésre hagyjuk.
    if len(_TONUS_WORD_FINDALL_RE.findall(text)) > 1:
        return None

    m = _TONUS_WORD_RE.search(text)
    if not m:
        return None
    before = text[:m.start()]
    # A tónus-szám és a "tónus" szó közötti záró pont helyett néhol vessző
    # áll elírásból (pl. "12, tónus.") - ezt is levágjuk.
    before = re.sub(r'[.,\s]+$', '', before)

    tm = _TONE_RE.search(before)
    if not tm:
        return None
    tone_raw = tm.group(0)
    before2 = before[:tm.start()]

    # Elválasztó (szóköz/tab/sortörés, esetleg "-"/"–") levágása.
    ref_part = re.sub(r'[\s\-–]+$', '', before2)

    # Esetleges nyitó "(" levágása, ha a teljes idézet zárójelben volt - a
    # záró ")"-t a _TONUS_WORD_RE már lenyelte.
    ref: Optional[str] = None
    if ref_part.rstrip().endswith('('):
        # Nincs ref, csak "(<tónus>. tónus.)".
        clean_text = ref_part.rstrip()[:-1].rstrip()
    else:
        paren_idx = ref_part.rfind('(')
        if paren_idx != -1 and ref_part[paren_idx + 1:].strip():
            # "(<ref> – <tónus>. tónus.)" - a "(" után kezdődik a ref,
            # előtte a tiszta idézet.
            ref = re.sub(r'\s+', ' ', ref_part[paren_idx + 1:]).strip().rstrip('.,;').strip()
            clean_text = ref_part[:paren_idx].rstrip()
        else:
            clean_text, ref = _extract_ref(ref_part)

    clean_text = clean_text.strip()
    tone = normalize_tone(tone_raw)
    return clean_text, ref, tone


def walk_parts(parts: List[Any], found: List[Dict[str, Any]]) -> None:
    for part in parts:
        if isinstance(part, dict):
            if 'parts' in part and isinstance(part['parts'], list):
                walk_parts(part['parts'], found)
            elif part.get('short_title') in TARGET_TITLES:
                found.append(part)
        elif isinstance(part, list):
            walk_parts(part, found)


def process_part(part: Dict[str, Any], unmatched: List[Dict[str, Any]]) -> Optional[str]:
    """Egy part feldolgozása in-place. Visszatér: "already" / "fixed" /
    "split" / "unmatched" (ez utóbbinál a part-ot hozzáadja az unmatched
    listához, de nem nyúl hozzá)."""
    if 'teaser' not in part:
        return 'already'

    text = part.get('text', '')
    result = split_tail(text)

    if result is not None:
        clean_text, ref, tone = result
        part['text'] = clean_text
        part['ref'] = ref
        part['tone'] = tone
        part.pop('teaser', None)
        part.pop('tonus', None)
        return 'split'

    # Nincs felismerhető tónus-minta a text végén. Ha a ref már korábban
    # kézzel ki van töltve (pl. OrokFopap, EVK025Pentek), akkor csak
    # tisztítunk (teaser törlése, "tonus" elírás -> "tone", normalizálva).
    if part.get('ref') is not None:
        if 'tonus' in part:
            part['tone'] = normalize_tone(part.pop('tonus').rstrip('.,;').strip())
        part.pop('teaser', None)
        return 'fixed'

    # Egyedi, kézzel ellenőrzött kivételek: a forrásban hiányos vagy hibás
    # a tónus-jelölés, de a megegyező szövegű más bejegyzésekből (más
    # napokon) kiderül a helyes ref/tónus - lásd
    # plans/2026-12-05-alleluja-tonus-ref-szetszedese.md "Nyitott kérdések".
    override = MANUAL_OVERRIDES.get(text)
    if override is not None:
        clean_text, ref, tone = override
        part['text'] = clean_text
        part['ref'] = ref
        part['tone'] = tone
        part.pop('teaser', None)
        part.pop('tonus', None)
        return 'split'

    unmatched.append(part)
    return 'unmatched'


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

        counts = {'already': 0, 'fixed': 0, 'split': 0, 'unmatched': 0}
        unmatched: List[Dict[str, Any]] = []
        for part in found:
            status = process_part(part, unmatched)
            counts[status] += 1

        print(f"=== {fp}: {len(found)} alleluja/ev.e.vers part ===")
        print(f"  already={counts['already']} fixed={counts['fixed']} "
              f"split={counts['split']} unmatched={counts['unmatched']}")
        for part in unmatched:
            print(f"  NEM ILLESZKEDIK: {part.get('text')!r}")

        if counts['fixed'] or counts['split']:
            with open(fp, 'w', encoding='utf8') as f:
                f.write(json.dumps(data, indent=4, sort_keys=False, ensure_ascii=False) + "\n")
            print(f"  {fp} elmentve.")
        else:
            print(f"  {fp}: nincs módosítandó, nem mentve.")


if __name__ == "__main__":
    main()
