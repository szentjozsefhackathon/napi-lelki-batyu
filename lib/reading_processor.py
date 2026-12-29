"""
reading_processor - Olvasmányok keresése és feldolgozása.

Ez a modul az olvasmányok keresésének, feldolgozásának, valamint
a kapcsolódó adatok (commentaries, level-10 olvasmányok) kezeléséért felelős.

Tartalmazza a komplex logikát, amely a zsolozsma azonosítóit összekapcsolja
a readings/ mappában tárolt olvasmányokkal.

Tipikus használat:

    from lib import reading_processor, data_loader
    
    readings = data_loader.loadKatolikusData()
    reading_processor.createReadingIds(celebration, day)
    reading_processor.findReadings(celebration, readings, lelki_batyu)
    reading_processor.findCommentaries(celebration, readings)
    reading_processor.addreadingstolevel10(celebration, readings)
"""

import copy
import re
from typing import Dict, Any, Optional, List

import Levenshtein

from .error_handler import error
from . import part_processor
from . import data_loader
from .data_transformer import sameSaint


# A Mise nézeten megjelenő tételek short_title-jei - lásd a web/src/lib/
# parts.ts MISE_TETELEK listáját, ez a Python-oldali megfelelője (a két
# oldal szándékosan nem oszt meg kódot, de a listának egyeznie kell).
# Kivétel a "szertartás" (hamvazás, lábmosás stb.): itt nem szerepel, mert ez a
# lista más napra átvihető tételeké, a szertartás pedig csak a saját napjáé.
MISE_TETELEK = [
    'kezdőének', 'könyörgés', 'felajánló könyörgés',
    'prefáció', 'áldozási ének', 'áldozás utáni könyörgés',
    'könyörgés a népért',
]

# A hét napjai az olvasmánykódokban
_HETKOZNAP_KODOK = {
    1: "Hetfo", 2: "Kedd", 3: "Szerda", 4: "Csutortok", 5: "Pentek", 6: "Szombat",
}


def hasOwnMiseTetelek(parts: Optional[List[Any]]) -> bool:
    """
    Igaz, ha a parts listában van legalább egy miseproprium-tétel ("vagy"-lista is).

    >>> hasOwnMiseTetelek([{'short_title': 'olvasmány'}]), hasOwnMiseTetelek([[{'short_title': 'könyörgés'}]])
    (False, True)
    """
    return any(partType(part) in MISE_TETELEK for part in (parts or []))


def extractMiseTetelek(parts: Optional[List[Any]]) -> List[Any]:
    """
    A parts listából csak a miseproprium-tételek (lásd MISE_TETELEK), az
    eredeti sorrendben megtartva, mélymásolatként - hogy egy később
    hozzáadott "propria" címke (vagy bármilyen más utólagos módosítás) ne
    hasson vissza a forrás (vasárnapi) celebration-re, se a korábban már
    kiszolgált napok másolataira.
    """
    return [copy.deepcopy(part) for part in (parts or []) if partType(part) in MISE_TETELEK]


# A mise rendje: a hiányzó tétel beillesztésének helyéhez. Az itt nem szereplő
# típus (info) helye közömbös.
MASS_ORDER = {
    "kezdőének": 0, "könyörgés": 1,
    **dict.fromkeys(("olvasmány", "zsoltár", "szentlecke", "szekvencia", "alleluja",
                     "evangélium előtti vers", "evangélium", "passió"), 2),
    "egyetemes könyörgések": 3, "felajánló könyörgés": 4, "prefáció": 5,
    "áldozási ének": 6, "áldozás utáni könyörgés": 7, "könyörgés a népért": 8, "életrajz": 9,
}


def partType(part: Any) -> Optional[str]:
    """Egy tétel (vagy "vagy"-lista) short_title-je."""
    return (part[0] if isinstance(part, list) else part).get('short_title')


def insertByMassOrder(parts: List[Any], part: Any) -> None:
    """
    A tétel beszúrása (in-place) a mise rendje szerinti helyre: az utolsó nála
    nem későbbi tétel mögé, de az "info" után.

    >>> parts = [{'short_title': 'info'}, {'short_title': 'könyörgés'}, {'short_title': 'evangélium'}]
    >>> for t in ('áldozási ének', 'kezdőének'):
    ...     insertByMassOrder(parts, {'short_title': t})
    >>> [p['short_title'] for p in parts]
    ['info', 'kezdőének', 'könyörgés', 'evangélium', 'áldozási ének']
    """
    position = 0
    while position < len(parts) and partType(parts[position]) == 'info':
        position += 1
    for i, existing in enumerate(parts):
        if MASS_ORDER.get(partType(existing), 99) <= MASS_ORDER[partType(part)]:
            position = i + 1
    parts.insert(position, part)


def saintShortName(name: str) -> Optional[str]:
    """
    A szent neve a közös misék "Szent N." helyőrzője helyére, vagy None, ha az
    ünneplés neve nem pontosan egy szentet nevez meg.

    >>> saintShortName('Marchiai Szent Jakab áldozópap'), saintShortName('Boldog Gizella')
    ('Szent Jakab', 'Boldog Gizella')
    >>> saintShortName('Szent II. János Pál pápa'), saintShortName('Páduai Szent Antal az I. Rendből')
    ('Szent II. János Pál', 'Szent Antal')
    >>> saintShortName('Szent Kozma és Damján vértanúk'), saintShortName('Szent Péter és Szent Pál apostolok')
    (None, None)
    >>> saintShortName('Miki Szent Pál és társai vértanúk'), saintShortName('Szűz Mária szombatja')
    (None, None)
    """
    upper = 'A-ZÁÉÍÓÖŐÚÜŰ'
    name = name.replace('\u00ad', '')
    if re.search(rf'\b(és|valamint) [{upper}]|társai|társnői|vértanúk', name):
        return None
    found = re.findall(rf'\b((?:Szent|Boldog) (?:[IVX]+\. )?[{upper}]\w+(?: [{upper}]\w+)*)', name)
    return found[0] if len(found) == 1 else None


def _withSaintName(part: Any, saint: Optional[str]) -> Any:
    """
    A "Szent N." kitöltése. A ragozott ("Szent N.-t") és a több szentről szóló
    ("Szent N. és Szent N.") szöveg marad, ahogy a könyvben áll.

    >>> _withSaintName({'text': 'Szent N. ünnepén'}, 'Boldog Gizella')['text']
    'Boldog Gizella ünnepén'
    >>> _withSaintName({'text': 'Szent N.-t dicsérjük'}, 'Szent Jakab')['text']
    'Szent N.-t dicsérjük'
    """
    if isinstance(part, list):
        return [_withSaintName(p, saint) for p in part]
    text = part.get('text')
    if saint and text and not re.search(r'N\.(-\w+)? és ', text):
        part['text'] = re.sub(r'Szent N\.(?!-)', saint, text)
    return part


def commonMasses(entry: Any, season: Optional[str]) -> List[Dict[str, Any]]:
    """
    Egy közös misecsoport időben illő miséi: ha van a liturgikus időre szóló
    (`season` lista), csak azok, különben az időhöz nem kötöttek.

    >>> group = [{'name': 'a'}, {'name': 'b', 'season': ['10', '11']}]
    >>> [m['name'] for m in commonMasses(group, '10')], [m['name'] for m in commonMasses(group, '5')]
    (['b'], ['a'])
    """
    masses = entry if isinstance(entry, list) else [entry]
    return ([m for m in masses if season in m.get('season', [])]
            or [m for m in masses if not m.get('season')])


def fillFromPropria(celebration: Dict[str, Any], keys: List[str], katolikus_data: Dict[str, Any]) -> bool:
    """
    A hiányzó misetételek kitöltése a bejegyzés `propria` hivatkozásaiból
    (readings/kozos.json, vagy bármely más kulcs). A szent saját tétele marad.

    A `parts`-ba az első választható mise tételei kerülnek, `propria` címkével;
    a celebration `propria` listája az összes választható misét tartalmazza
    (csak a hiányzó tételekkel), hogy a weben váltani lehessen köztük.

    >>> data = {'K1': [{'name': 'Papok miséje', 'parts': [{'short_title': 'kezdőének', 'text': 'x'},
    ...                {'short_title': 'könyörgés', 'text': 'közös'}]},
    ...               {'name': 'Papok miséje', 'parts': [{'short_title': 'kezdőének', 'text': 'y'}]}],
    ...         'K2': {'name': 'Szüzek miséje', 'parts': [{'short_title': 'kezdőének', 'text': 'Szent N. z'}]}}
    >>> cel = {'name': 'Szent Ágota szűz', 'season': '5', 'parts': [{'short_title': 'könyörgés', 'text': 'saját'}]}
    >>> fillFromPropria(cel, ['K1', 'K2'], data)
    True
    >>> [(p['short_title'], p['text'], p.get('propria')) for p in cel['parts']]
    [('kezdőének', 'x', 'Papok miséje, 1.'), ('könyörgés', 'saját', None)]
    >>> [(c['id'], c['number'], c['parts'][0]['text']) for c in cel['propria']]
    [('K1', 1, 'x'), ('K1', 2, 'y'), ('K2', None, 'Szent Ágota z')]
    >>> fillFromPropria({'name': 'X', 'parts': [{'short_title': 'kezdőének'}]}, ['K2'], data)
    False
    """
    own_types = {partType(p) for p in celebration['parts']}
    saint = saintShortName(celebration.get('name') or '')
    choices = []
    for key in keys:
        if key not in katolikus_data:
            error(f"Feloldhatatlan propria hivatkozás: '{key}'")
            continue
        masses = commonMasses(katolikus_data[key], celebration.get('season'))
        for number, mass in enumerate(masses, 1):
            label = f"{mass['name']}, {number}." if len(masses) > 1 else mass['name']
            parts = [
                _withSaintName(copy.deepcopy(p), saint) for p in mass['parts']
                if partType(p) in MISE_TETELEK and partType(p) not in own_types
            ]
            if not parts:
                continue
            for part in parts:
                for variant in part if isinstance(part, list) else [part]:
                    variant['propria'] = label
            choices.append({
                'id': key, 'name': mass['name'], 'number': number if len(masses) > 1 else None,
                'parts': part_processor.ensure_title_field(part_processor.restore_preface_dialogue(parts)),
            })
    if not choices:
        return False

    # Új lista: a celebration['parts'] a betöltött forrással közös lehet
    celebration['parts'] = list(celebration['parts'])
    for part in copy.deepcopy(choices[0]['parts']):
        insertByMassOrder(celebration['parts'], part)
    celebration['propria'] = choices
    return True


# Évközi köznapon a prefáció a közös prefációkból való; az évközi I-VIII. csak
# vasárnapra szól. A forrásban nincs rájuk sharedRef, a generátor teszi be őket.
KOZNAPI_EVKOZI_PREFACIO_CIMEK = [f"Közös prefáció {szam}." for szam in ("I", "II", "III", "IV", "V", "VI")]


def weekdayMassKey(celebration: Dict[str, Any]) -> Optional[str]:
    """
    Annak a köznapi misének a kulcsa a readings/ adataiban, amely nem az
    olvasmányok kulcsán áll:
    - a karácsonyi időben a misekönyv a hét napja szerint ad misét (Vízkereszt
      előtt KAR01…, utána KAR02…), az olvasmányaink viszont dátum szerintiek;
    - az évközi időben a hét vasárnapjának miséje, a hét SZÁMA szerint: ha a
      vasárnap helyén ünnep volt (pl. Szentháromság, Nagyboldogasszony), a
      köznapokra akkor sem az ünnep miséje való;
    - az évközi 1. és 34. vasárnap helyén mindig ünnep van, ezeknek a heteknek
      külön köznapi miséje van.

    >>> weekdayMassKey({'level': '13', 'season': '3', 'week': '2', 'dayofWeek': 1})
    'KAR011Hetfo'
    >>> weekdayMassKey({'level': '13', 'season': '4', 'week': '2', 'dayofWeek': 6})
    'KAR026Szombat'
    >>> weekdayMassKey({'level': '13', 'season': '5', 'week': '34', 'dayofWeek': 2})
    'EVK34hetkoznap'
    >>> weekdayMassKey({'level': '13', 'season': '5', 'week': '5', 'dayofWeek': 2, 'yearLetter': 'B'})
    'BEVK05'
    >>> weekdayMassKey({'level': '12', 'season': '4', 'week': '2', 'dayofWeek': 2}) is None
    True
    >>> weekdayMassKey({'level': '13', 'season': '6', 'week': '2', 'dayofWeek': 2}) is None
    True
    """
    day = celebration.get('dayofWeek')
    if celebration.get('level') != '13' or day not in _HETKOZNAP_KODOK:
        return None
    season = celebration.get('season')
    if season in ('3', '4'):
        return f"KAR0{'1' if season == '3' else '2'}{day}{_HETKOZNAP_KODOK[day]}"
    if season == '5':
        week = str(celebration.get('week')).zfill(2)
        return f"EVK{week}hetkoznap" if week in ('01', '34') else f"{celebration.get('yearLetter')}EVK{week}"
    return None


def addWeekdayMass(
    celebration: Dict[str, Any],
    katolikus_data: Dict[str, Any],
    katalogusok: Dict[str, Dict[str, Dict[str, Any]]],
) -> bool:
    """
    A weekdayMassKey() szerinti köznapi mise tételeinek hozzáadása (in-place).
    Csak a miseproprium-tételeket veszi át (a "vagy" listákat is), olvasmányt nem.
    Az évközi tételek "propria" címkéje a vasárnap neve ("Évközi 5. vasárnap"),
    mert a könyvben ott keresendő; a prefáció nem a vasárnapé, hanem a közös
    prefációk közül választható (KOZNAPI_EVKOZI_PREFACIO_CIMEK).

    >>> data = {'AEVK05': {'name': 'Évközi 5. vasárnap – X', 'parts': [
    ...     {'short_title': 'olvasmány'}, {'short_title': 'könyörgés', 'text': 'K'},
    ...     {'short_title': 'prefáció', 'title': 'vasárnapi', 'text': 'V'},
    ...     [{'short_title': 'áldozási ének', 'text': 'a'}, {'short_title': 'áldozási ének', 'text': 'b'}]]}}
    >>> kat = {'prefáció': {c: {'title': c, 'text': 'P'} for c in KOZNAPI_EVKOZI_PREFACIO_CIMEK}}
    >>> nap = {'level': '13', 'season': '5', 'week': '5', 'dayofWeek': 1, 'yearLetter': 'A',
    ...        'parts': [{'short_title': 'evangélium'}]}
    >>> addWeekdayMass(nap, data, kat)
    True
    >>> [partType(p) for p in nap['parts']]
    ['evangélium', 'könyörgés', 'prefáció', 'áldozási ének']
    >>> len(nap['parts'][2]), nap['parts'][2][0]['title'], nap['parts'][3][1]['propria']
    (6, 'Közös prefáció I.', 'Évközi 5. vasárnap')
    >>> addWeekdayMass(nap, data, kat)
    False
    """
    key = weekdayMassKey(celebration)
    if key is None or hasOwnMiseTetelek(celebration.get('parts')):
        return False
    source = katolikus_data.get(key)
    if source is None:
        error(f"Hiányzó köznapi mise: {key}")
        return False

    mass_parts = extractMiseTetelek(source['parts'])
    if celebration['season'] == '5':
        mass_parts = [part for part in mass_parts if partType(part) != 'prefáció']
        for part in mass_parts:
            for variant in part if isinstance(part, list) else [part]:
                variant['propria'] = f"Évközi {celebration['week']}. vasárnap"
        prefaces = [{'short_title': 'prefáció', 'sharedRef': title} for title in KOZNAPI_EVKOZI_PREFACIO_CIMEK]
        data_loader.resolveSharedRefs(prefaces, katalogusok)
        insertByMassOrder(mass_parts, prefaces)
    mass_parts = part_processor.ensure_title_field(part_processor.restore_preface_dialogue(mass_parts))
    celebration['parts'] = (celebration.get('parts') or []) + mass_parts
    return True


# Megemlékezés (T-10): dec. 17-24-én,
# karácsony nyolcadában és nagyböjtben a szentek emléknapjai nem ünnepelhetők,
# csak megemlékezésül vehető a napi kollekta helyett a szent kollektája.
COMMEMORATION_TYPE = 'megemlékezésül'
MEMORIAL_TYPES = ('emléknap', 'tetszés szerinti emléknap')


def isCommemorationPeriod(date_iso: str, season_text: Optional[str]) -> bool:
    """
    Igaz, ha a napon az emléknapok csak megemlékezésül vehetők: nagyböjti idő,
    karácsony nyolcada, vagy adventi idő dec. 17-24. között.

    >>> isCommemorationPeriod('2027-03-04', 'nagyböjti idő')
    True
    >>> isCommemorationPeriod('2026-12-21', 'adventi idő')
    True
    >>> isCommemorationPeriod('2026-12-13', 'adventi idő')
    False
    >>> isCommemorationPeriod('2026-12-29', 'karácsony nyolcada')
    True
    >>> isCommemorationPeriod('2027-01-05', 'karácsonyi idő')
    False
    >>> isCommemorationPeriod('2027-03-23', 'nagyhét')
    False
    """
    if season_text in ('nagyböjti idő', 'karácsony nyolcada'):
        return True
    return season_text == 'adventi idő' and '12-17' <= date_iso[5:] <= '12-24'


def applyCommemoration(celebration: Dict[str, Any], ferial_name: Optional[str]) -> bool:
    """
    Az emléknapból megemlékezést csinál, ha a nap ilyen időszakra esik.
    In-place módosítja az ünneplést:
    - a `celebrationType` "megemlékezésül" lesz (a `level` marad), a `title` is;
    - saját olvasmánya nincs: a `parts2` kulcs törlődik (üres), a `parts` a köznapi tételeket tartja;
    - a kollekta (`könyörgés`) a szenté, ha megvan a `parts2`-ben: a köznap kollektája
      helyére kerül, `propria` címkéje "Megemlékezésül: <név>"; a szent többi
      miseproprium-tétele elmarad;
    - a többi miseproprium-tétel a köznapról marad, `propria` címkéje a köznap neve.
    Ha a szentnek nincs kollektája nálunk, a köznap kollektája marad (a "Megemlékezésül"
    címke ilyenkor nincs sehol: a megjelenítés ebből látja, hogy a szent kollektája hiányzik).

    Args:
        celebration: egy már feldolgozott ünneplés (parts, parts2 megvan)
        ferial_name: a nap első (köznapi) ünneplésének neve, a `propria` címkéhez

    Returns:
        bool: True, ha történt átalakítás

    >>> koznap = [{'short_title': 'kezdőének'}, {'short_title': 'könyörgés', 'text': 'napi'},
    ...           {'short_title': 'olvasmány'}]
    >>> szent = {'dateISO': '2026-12-29', 'seasonText': 'karácsony nyolcada', 'name': 'Szent Tamás',
    ...          'celebrationType': 'emléknap', 'title': 'Szent Tamás (emléknap)', 'level': '11',
    ...          'parts': koznap, 'parts2': [{'short_title': 'szentlecke'},
    ...          {'short_title': 'könyörgés', 'text': 'szenté'}, {'short_title': 'prefáció'}]}
    >>> applyCommemoration(szent, 'karácsony nyolcada 1. hét, hétfő')
    True
    >>> szent['celebrationType'], szent['title'], 'parts2' in szent
    ('megemlékezésül', 'Szent Tamás (megemlékezésül)', False)
    >>> [(p['short_title'], p.get('text'), p.get('propria')) for p in szent['parts']]
    [('kezdőének', None, 'karácsony nyolcada 1. hét, hétfő'), ('könyörgés', 'szenté', 'Megemlékezésül: Szent Tamás'), ('olvasmány', None, None)]
    >>> koznap[1]['text'], 'propria' in koznap[0]
    ('napi', False)
    >>> helyi = {'dateISO': '2026-12-29', 'seasonText': 'karácsony nyolcada', 'name': 'Becket', 'celebrationType': 'emléknap',
    ...          'parts': [{'short_title': 'info', 'text': 'Magyarország: Becket; emléknap.'}]}
    >>> applyCommemoration(helyi, None), helyi['parts'][0]['text']
    (True, 'Magyarország: Becket; megemlékezésül.')
    >>> latin = {'dateISO': '2027-03-04', 'seasonText': 'nagyböjti idő', 'name': 'Szent Kázmér',
    ...          'celebrationType': 'tetszés szerinti emléknap', 'title': 'Szent Kázmér (tetszés szerinti emléknap)',
    ...          'parts': [{'short_title': 'olvasmány'}], 'parts2': [{'short_title': 'szentlecke'}]}
    >>> applyCommemoration(latin, 'nagyböjti idő 3. hét, csütörtök'), 'parts2' in latin, latin['parts']
    (True, False, [{'short_title': 'olvasmány'}])
    >>> evkozi = {'dateISO': '2026-08-14', 'seasonText': 'évközi idő', 'name': 'X', 'celebrationType': 'emléknap'}
    >>> applyCommemoration(evkozi, 'köznap')
    False
    >>> unnep = {'dateISO': '2027-03-19', 'seasonText': 'nagyböjti idő', 'name': 'Szent József', 'celebrationType': 'főünnep'}
    >>> applyCommemoration(unnep, 'köznap')
    False
    """
    if celebration.get('celebrationType') not in MEMORIAL_TYPES:
        return False
    if not isCommemorationPeriod(celebration['dateISO'], celebration.get('seasonText')):
        return False

    # A köznapi tételek másolata: a címkézés ne hasson vissza a köznap ünneplésére
    parts = copy.deepcopy(celebration.get('parts') or [])
    own_collect = next(
        (copy.deepcopy(p) for p in (celebration.get('parts2') or [])
         if isinstance(p, dict) and p.get('short_title') == 'könyörgés'),
        None,
    )

    if own_collect is not None:
        own_collect['propria'] = f"Megemlékezésül: {celebration['name']}"
        for i, part in enumerate(parts):
            if isinstance(part, dict) and part.get('short_title') == 'könyörgés':
                parts[i] = own_collect
                break
        else:  # a köznapnak nincs kollektája nálunk: a kezdőének után, az olvasmányok előtt
            position = 0
            while position < len(parts) and isinstance(parts[position], dict) \
                    and parts[position].get('short_title') in ('info', 'kezdőének'):
                position += 1
            parts.insert(position, own_collect)

    for part in parts:
        if (isinstance(part, dict) and part.get('short_title') in MISE_TETELEK
                and not part.get('propria') and ferial_name):
            part['propria'] = ferial_name

    old_type = celebration['celebrationType']
    # A helyi/rendi "info" rész szövege a rangot is kiírja ("...; tetszés szerinti emléknap.")
    info_end = f"; {old_type}."
    for part in parts:
        if (isinstance(part, dict) and part.get('short_title') == 'info'
                and isinstance(part.get('text'), str) and part['text'].endswith(info_end)):
            part['text'] = f"{part['text'][:-len(info_end)]}; {COMMEMORATION_TYPE}."
    suffix = f" ({old_type})"
    title = celebration.get('title')
    if isinstance(title, str) and title.endswith(suffix):
        celebration['title'] = f"{title[:-len(suffix)]} ({COMMEMORATION_TYPE})"
    celebration['celebrationType'] = COMMEMORATION_TYPE
    celebration['parts'] = parts
    celebration.pop('parts2', None)  # a kulcs hiánya a "nincs saját rész" a többi ünneplésen is
    celebration.pop('propria', None)  # a kollektán kívül minden a köznapról van, nem a közösből
    return True


_HETKOZNAP_NEVEK = {
    1: "hétfő", 2: "kedd", 3: "szerda", 4: "csütörtök", 5: "péntek", 6: "szombat",
}

# A readings/egyetemes_konyorgesek.json "Köznapokra évközi időre I./II.
# (<nap>)" tételei - ezekre NEM a readings/*.json forrás hivatkozik
# sharedRef-fel, hanem addFerialOrdinaryTimeUniversalPrayers() illeszti be
# generáláskor, ezért a validate_igenaptar.py árva-ellenőrzésének ismernie
# kell ezt a listát, különben hamisan árvának jelezné (lásd a felhasználó
# visszajelzését).
KOZNAPI_EVKOZI_EGYETEMES_KONYORGES_CIMEK = [
    f"Köznapokra évközi időre {szam} ({nap})"
    for szam in ("I.", "II.")
    for nap in _HETKOZNAP_NEVEK.values()
]


# A readings/egyetemes_konyorgesek.json "Köznapokra nagyböjtre I./II."
# tételei - nincs napi bontásuk (a hétfői és keddi szöveg szó szerint
# egyezik, lásd a felhasználó visszajelzését), ezért ez a lista csak 2
# elemű, szemben az évközi idő napi bontású 12 tételével.
KOZNAPI_NAGYBOJTI_EGYETEMES_KONYORGES_CIMEK = [
    "Köznapokra nagyböjtre I.",
    "Köznapokra nagyböjtre II.",
]


def _appendFerialUniversalPrayerAlternation(
    celebration: Dict[str, Any],
    katalogusok: Dict[str, Dict[str, Dict[str, Any]]],
    cimek: List[str],
) -> bool:
    """
    Közös beillesztő logika addFerialOrdinaryTimeUniversalPrayers(),
    addLentenFerialUniversalPrayers() és addEasterFerialUniversalPrayers()
    alatt: a megadott katalógus-címeket a hét sorszáma szerint elforgatva
    VAGY-alternatívaként illeszti celebration['parts'] végére, ha még
    nincs saját "egyetemes könyörgések" tétele. Lásd a hívó függvények
    docstringjét a pontos feltételekért.

    A forgatás: `(hét + 1) % len(cimek)` adja a kezdő indexet, onnantól
    ciklikusan a `cimek` eredeti sorrendjében - 2 elemű `cimek`-nél ez
    pontosan a korábbi "páros héten a második, páratlanon az első áll
    elöl" szabályt adja (lásd a felhasználó visszajelzését), 3 elemű
    (húsvéti) `cimek`-nél pedig ennek a mod-3 kiterjesztése (lásd a
    felhasználó visszajelzését).

    Args:
        celebration: Az ünnep adatai
        katalogusok: data_loader.loadSharedCatalogs() eredménye
        cimek: a választható katalógus-címek, a forgatás 0. fázisának
            (hét == -1 mod len(cimek)) megfelelő sorrendben

    Returns:
        bool: True, ha történt beillesztés
    """
    if 'parts' not in celebration:
        return False
    if any(
        isinstance(part, dict) and part.get('short_title') == 'egyetemes könyörgések'
        for part in celebration['parts']
    ):
        return False

    try:
        het = int(celebration.get('week'))
    except (TypeError, ValueError):
        return False

    kezdo = (het + 1) % len(cimek)
    sorrend = cimek[kezdo:] + cimek[:kezdo]

    uj_alternativa = [
        {"short_title": "egyetemes könyörgések", "sharedRef": cim}
        for cim in sorrend
    ]
    data_loader.resolveSharedRefs(uj_alternativa, katalogusok)

    celebration['parts'] = celebration['parts'] + [uj_alternativa]
    return True


def addFerialOrdinaryTimeUniversalPrayers(
    celebration: Dict[str, Any],
    katalogusok: Dict[str, Dict[str, Dict[str, Any]]],
) -> bool:
    """
    Évközi idő köznapjainak (hétfő-szombat) egyetemes könyörgése: a
    "Köznapokra évközi időre I./II. (<nap>)" katalógustételek (lásd
    readings/egyetemes_konyorgesek.json) VAGY-alternatívaként beillesztése
    celebration['parts'] végére, ha még nincs saját "egyetemes könyörgések"
    tétele.

    Csak season == '5' (évközi idő) ÉS level == '13' (köznap, nincs
    felülíró ünnep/emléknap) esetén fut - ugyanaz a feltétel, mint
    weekdayMassKey()-nél: azokon a napokon, ahol a mise
    "szabadon választható", az egyetemes könyörgésnek is a köznapi
    formulák közül kell választania, nem egy felülíró ünnep saját
    szövegéből (azt a sharedRef már a parts-ban hordozza, ezért ott ez a
    függvény nem csinál semmit).

    A sorrend a hét paritásától függ (celebration['week'], az évközi idő
    hányadik hete): páros héten II., majd I., páratlanon I., majd II. -
    mindkettő VAGY-alternatívaként (nincs "cause", szabadon választható,
    lásd a felhasználó visszajelzését).

    A katalógus-hivatkozást (sharedRef) azonnal fel is oldja
    (data_loader.resolveSharedRefs), mert a loadKatolikusData() már
    korábban lefutott egyszer a betöltéskor - ez az itt frissen
    létrehozott rész különben feloldatlanul kerülne a kimenetbe.

    Args:
        celebration: Az ünnep adatai (már a findReadings/
            addWeekdayMass lefutott rajta)
        katalogusok: data_loader.loadSharedCatalogs() eredménye

    Returns:
        bool: True, ha történt beillesztés
    """
    if celebration.get('season') != '5':
        return False
    if celebration.get('level') != '13':
        return False

    nap_neve = _HETKOZNAP_NEVEK.get(celebration.get('dayofWeek'))
    if not nap_neve:
        return False

    return _appendFerialUniversalPrayerAlternation(
        celebration, katalogusok,
        [f"Köznapokra évközi időre I. ({nap_neve})", f"Köznapokra évközi időre II. ({nap_neve})"],
    )


def addLentenFerialUniversalPrayers(
    celebration: Dict[str, Any],
    katalogusok: Dict[str, Dict[str, Dict[str, Any]]],
) -> bool:
    """
    Nagyböjt köznapjainak (hétfő-szombat) egyetemes könyörgése: a
    "Köznapokra nagyböjtre I./II." katalógustételek (lásd
    readings/egyetemes_konyorgesek.json) VAGY-alternatívaként beillesztése
    celebration['parts'] végére, ha még nincs saját "egyetemes könyörgések"
    tétele.

    Csak season == '6' (nagyböjt) ÉS level == '9' ÉS hétfő-szombat
    (dayofWeek 1-6) esetén fut: ez a nevesített ünnep NÉLKÜLI köznapi
    féria - nagyböjtben ez kapja a 9-es rangot, nem 13-at, mert a
    nagyböjti féria mindig megelőzi a tetszés szerinti emléknapokat
    (ellentétben az évközi idővel, ahol a 13-as "szabadon választható"
    szint a semleges köznap).

    Hamvazószerda és Nagyhétfő/Nagykedd/Nagyszerda SZÁNDÉKOSAN nincs itt
    kezelve: azoknak a readings/olvasmanyok.json-beli saját tételéhez
    közvetlenül, forrásban van felvéve a sharedRef-es VAGY-lista (lásd a
    felhasználó visszajelzését - nem futásidejű beillesztést kért rájuk).

    A nagyböjti I./II. - az évközi idős napi bontású változattól eltérően
    - NEM napi bontású (a hétfői és keddi szöveg szó szerint egyezik,
    lásd a felhasználó visszajelzését), ezért itt a cím nem tartalmaz
    napnevet. A sorrend a hét paritásától függ, mint
    addFerialOrdinaryTimeUniversalPrayers()-nél.

    Args:
        celebration: Az ünnep adatai (már a findReadings/
            addWeekdayMass lefutott rajta)
        katalogusok: data_loader.loadSharedCatalogs() eredménye

    Returns:
        bool: True, ha történt beillesztés
    """
    if celebration.get('season') != '6':
        return False
    if celebration.get('level') != '9':
        return False
    if celebration.get('dayofWeek') not in _HETKOZNAP_NEVEK:
        return False

    return _appendFerialUniversalPrayerAlternation(
        celebration, katalogusok,
        KOZNAPI_NAGYBOJTI_EGYETEMES_KONYORGES_CIMEK,
    )


# A readings/egyetemes_konyorgesek.json "Köznapokra húsvétra I./II./III."
# tételei - nincs napi bontásuk, mint a nagyböjti verziónak sincs; a
# nagyböjtitől eltérően ez HÁROM változatból forgat (lásd a felhasználó
# visszajelzését és _appendFerialUniversalPrayerAlternation()-t).
KOZNAPI_HUSVETI_EGYETEMES_KONYORGES_CIMEK = [
    "Köznapokra húsvétra I.",
    "Köznapokra húsvétra II.",
    "Köznapokra húsvétra III.",
]


def addEasterFerialUniversalPrayers(
    celebration: Dict[str, Any],
    katalogusok: Dict[str, Dict[str, Dict[str, Any]]],
) -> bool:
    """
    Húsvéti idő köznapjainak (hétfő-szombat, beleértve húsvét nyolcadát
    is) egyetemes könyörgése: a "Köznapokra húsvétra I./II./III."
    katalógustételek (lásd readings/egyetemes_konyorgesek.json)
    VAGY-alternatívaként beillesztése celebration['parts'] végére, ha még
    nincs saját "egyetemes könyörgések" tétele.

    Két eset fut le (lásd a felhasználó visszajelzését):
    1. season == '9' (húsvét nyolcada) ÉS level == '2' - a nyolcad napjai
       mindig ezt a rangot kapják, nincs önálló "köznap" szintjük.
    2. season == '10' VAGY '11' (húsvéti idő a nyolcad után, egészen
       pünkösdig) ÉS level == '13' - itt, ellentétben a nagyböjttel, a
       sima köznapi féria a 13-as "szabadon választható" szintet kapja,
       az évközi időhöz hasonlóan (az emléknapok itt felülírhatják).
    Mindkét esetben csak hétfő-szombat (dayofWeek 1-6).

    A sorrend a hét sorszáma szerint forgat 3 változat között (mod 3) -
    lásd _appendFerialUniversalPrayerAlternation().

    Args:
        celebration: Az ünnep adatai (már a findReadings/
            addWeekdayMass lefutott rajta)
        katalogusok: data_loader.loadSharedCatalogs() eredménye

    Returns:
        bool: True, ha történt beillesztés
    """
    nyolcadi_feria = celebration.get('season') == '9' and celebration.get('level') == '2'
    kesobbi_feria = celebration.get('season') in ('10', '11') and celebration.get('level') == '13'
    if not (nyolcadi_feria or kesobbi_feria):
        return False
    if celebration.get('dayofWeek') not in _HETKOZNAP_NEVEK:
        return False

    return _appendFerialUniversalPrayerAlternation(
        celebration, katalogusok,
        KOZNAPI_HUSVETI_EGYETEMES_KONYORGES_CIMEK,
    )


def createReadingIds(celebration: Dict[str, Any], day: Dict[str, Any]) -> bool:
    """
    Olvasmánykódok generálása regex alapján és speciális esetek kezelése.
    
    Ez a függvény az olvasmánykódokat (readingsId) generálja, amelyek
    alapján majd megkeressük a readings mappában a megfelelő szövegeket.
    
    A feldolgozás során:
    - A readingsBreviarId-ből (amit a zsolozsma ad) kódot generál
    - Regex minták alapján azonosítja a típust (évközi, húsvéti, stb.)
    - Speciális napokra (Karácsony után, Szűz Mária, stb.) hardcoded kódokat használ
    - Köznapokon a fériai olvasmánykódokat is létrehozza
    
    In-place módosítja a celebration objektumot: hozzáadja a readingsId
    és opcionálisan a ferialReadingsId mezőket.
    
    Args:
        celebration (Dict[str, Any]): Az ünnep adatai (readingsBreviarId-vel)
        day (Dict[str, Any]): A nap adatai (DateDay, DateMonth, DateYear)
    
    Returns:
        bool: True, ha sikerült az azonosítót generálni, False ha valami gond
    
    Examples:
        >>> cel = {'readingsBreviarId': '1C1', 'level': '13', 'season': '5', 'week': '1', 'dayofWeek': 1}
        >>> createReadingIds(cel, {'DateDay': '1', 'DateMonth': '1', 'DateYear': '2024'})
        True
        >>> cel['readingsId']
        'EVK011Hetfo'
    """
    # Szezon -> kód mappák
    season_codes = {
        '0': "ADV", '1': "ADV", '2': "KAR", '3': "KAR", '4': "KAR",
        '5': "EVK", "6": "NAB", "10": "HUS", "11": "HUS"
    }
    
    weekday_codes = _HETKOZNAP_KODOK


    # A data_transformer-ben a addCustomCelebrationstoBreviarData()-ban már van egy lépés, ahol a readingsId-ket előre generáljuk bizonyos ünnepekre.
    if(celebration.get('readingsId')):
        return True  # Már van readingsId, nem kell újra generálni

    # 1. Ha nincs readingsBreviarId, akkor összeállítjuk (dátum alapján)
    if celebration.get('readingsBreviarId') is None:
        celebration['readingsBreviarId'] = f"{day['DateDay']}.{day['DateMonth']}."
    
    readings_breviar_id = celebration['readingsBreviarId']
    readings_code = "False"  # Default értékből indulunk
    
    # 2. Regex: évközi (C), húsvéti (V), nagyböjti (P), adventi (A), köznapok (K)
    # Formátum: "1C1" -> nap, év-betű, dayofweek (opcionális)
    match = re.search(r"^(\d{1,2})([ACVPK]{1})(\d{0,1})$", readings_breviar_id)
    if match:
        # Évhez és szezonhoz kötött kód
        breviar_code = {
            "A": "ADV", "C": "EVK", "P": "NAB", "V": "HUS", "K": "KAR"
        }
        readings_code = breviar_code[match.group(2)] + str(match.group(1)).zfill(2)
        
        # Ha van dayofweek addon, azt is hozzáadja
        if match.group(3):
            dayofweek_num = int(match.group(3))
            if dayofweek_num in weekday_codes:
                readings_code += str(dayofweek_num) + weekday_codes[dayofweek_num]
    
    # 3. Regex: konkrét dátumon alapuló kód
    # Formátum: "12.25." -> december 25
    match = re.search(r"^(\d{1,2})\.(\d{1,2})\.$", readings_breviar_id)
    if match:
        readings_code = f"{match.group(2).zfill(2)}-{match.group(1).zfill(2)}"
    
    # 4. Speciális ünnepek - hardcoded kódok
    celebration_name = celebration.get('name', '')
    
    if readings_breviar_id == 'SvR':
        readings_code = "KAR01"  # Szentcsalád vasárnapja

    if readings_breviar_id == '2NP':
        readings_code = "KAR02"  # Karácsony utáni 2. vasárnap

    # Speciális nevek kezelése
    special_names = {
        "Szűz Mária az Egyház Anyja": "PUNK01",
        "Votív mise a Szentlélekről": "PUNKOSDHetfo",
        "A mi Urunk, Jézus Krisztus, az Örök Főpap": "OrokFopap",
        "Krisztus Szent Teste és Vére": "HUS10",
        "Jézus Szent Szíve": "HUS105Pentek",
        "A Boldogságos Szűz Mária Szeplőtelen Szíve": "HUS106Szombat",
        "Pannonhalma: a bazilika felszentelése": "SzekesegyhazFelszentelése",
        "A Boldogságos Szűz Mária szeplőtelen fogantatása": "12-08",
    }
    
    for special_name, special_code in special_names.items():
        if celebration_name == special_name:
            readings_code = special_code
            break
    
    # 5. Köznapok fériai olvasmányainak kódja
    # Ha az ünnep nagy (level >= 10), akkor szükség lehet a köznapok olvasmányaira is
    if int(celebration.get('level', '13')) >= 10:
        season = celebration.get('season')
        week = str(celebration.get('week')).zfill(2)
        dayofweek = celebration.get('dayofWeek')
        
        # Általánosított fériai kód
        if season in season_codes and dayofweek in weekday_codes:
            ferial_readings_id = (
                season_codes[season] +
                week +
                str(dayofweek) +
                weekday_codes[dayofweek]
            )
        else:
            ferial_readings_id = ""
        
        # Karácsony után/előtt, és az ádventi "Ó-antifónák" idején (dec.
        # 17-24.) speciális kezelés: ezeken a napokon a readings/szentek.json
        # dátum-kulcsú (pl. "12-21"), nem hét-alapú ("ADV041Hetfo")
        # olvasmányokat tartalmaz.
        day_month = int(day['DateMonth'])
        day_day = int(day['DateDay'])

        if ((day_month == 1 and day_day <= 12) or
            (day_month == 12 and day_day >= 17)):
            ferial_readings_id = f"{day_month:02d}-{day_day:02d}"
        
        # Hozzáadja a fériai azonosítót - akkor is, ha megegyezik a
        # readings_code-dal (pl. karácsony utáni köznapokon a szent saját
        # olvasmánya ÉS a köznapi olvasmány is ugyanazt a dátum-alapú
        # kódot kapja, mert nincs külön "saját" szövege - ilyenkor a
        # parts/parts2 ugyanarra a tartalomra mutat, ez nem hiba).
        if ferial_readings_id:
            celebration['ferialReadingsId'] = ferial_readings_id
    
    # 6. Végső értékek beállítása
    celebration['readingsId'] = readings_code

    # Siker?
    return readings_code != 'False'


def isOrderCelebration(celebration: Dict[str, Any]) -> bool:
    """
    Szerzetesrendi ünneplés-e (a rendi köznap nem az: annak köznapi olvasmánya van).

    >>> isOrderCelebration({"level": "11", "local": {"id": "ofm"}}), isOrderCelebration({"level": "11", "local": None})
    (True, False)
    """
    return bool((celebration.get('local') or {}).get('id')) and celebration.get('level') != '13'


def findReadings(
    celebration: Dict[str, Any],
    katolikus_data: Dict[str, Any],
    lelki_batyu: Dict[str, Any],
    order_readings: Optional[Dict[str, Dict[str, Any]]] = None
) -> bool:
    """
    Olvasmányok keresése a katholikusData szótárban.
    
    Ez a függvény megtalálja az adott ünnephez szükséges olvasmányokat.
    A keresés több lépésből áll:
    
    1. Levenshtein-távolságon alapuló fuzzy matching az ünnep nevével
    2. Regex-alapú speciális párosítások (pl. advent vasárnapjai)
    3. Ha még mindig nincs találat, hibát dob
    
    In-place módosítja a celebration-t: hozzáadja a parts, parts2, title
    és egyéb mezőket.
    
    Args:
        celebration (Dict[str, Any]): Az ünnep adatai (readingsId-vel már)
        katolikus_data (Dict[str, Any]): A readings/ mappából betöltött adatok
        lelki_batyu (Dict[str, Any]): A teljes napi batyú (kontextushoz)
    
    Returns:
        bool: True, ha találat, False, ha nem
    
    Examples:
        >>> found = findReadings(celebration, readings_data, lelki_batyu)
        >>> if found:
        ...     print(f"Olvasmányok: {celebration['name']}")
    """
    readings_id = celebration.get('readingsId')
    if not readings_id:
        return False

    # 0. Szerzetesrendi ünneplés: csak névegyezéssel (a köznapja a szokásos úton megy)
    if isOrderCelebration(celebration):
        possibility = findOrderPossibility(celebration, katolikus_data, order_readings or {})
        return _applyPossibility(celebration, possibility, katolikus_data) if possibility else False

    # Szűz Mária szombati emléknapja: a dátumkulcs a köznapé, ezért névről kapja a sajátját
    if celebration.get('name') == 'Szűz Mária szombati emléknapja' and 'SzuzMariaSzombatja' in katolikus_data:
        return _applyPossibility(celebration, katolikus_data['SzuzMariaSzombatja'], katolikus_data)

    # 1. Kód alapján keres
    if readings_id not in katolikus_data:
        # 2. Év-betűvel próbálkozik
        year_letter = celebration.get('yearLetter', '')
        year_letter_key = year_letter + readings_id
        
        if year_letter_key not in katolikus_data:
            # Speciális eset: székesegyháza felszentelése
            if (re.search("székesegyház felszentelése", celebration.get('name', '')) or
                re.search("bazilika felszentelése", celebration.get('name', ''))):
                celebration['readingsId'] = "SzekesegyhazFelszentelése"
                return findReadings(celebration, katolikus_data, lelki_batyu)
            else:
                error(f"Ez az olvasmánykód ({readings_id}) hiányzik a kulcsok között. "
                      f"Ünnep: '{celebration.get('name', '')}'")
                return False
        else:
            readings_id = year_letter_key
            celebration['readingsId'] = readings_id
    
    # 3. Olvasmány-lehetőségek összegyűjtése
    readings_data = katolikus_data[readings_id]
    
    if isinstance(readings_data, dict):
        possibilities = [readings_data]
    else:
        possibilities = readings_data
    
    # 4. Székesegyháza felszentelése hozzáadása speciális esetben
    if re.search("székesegyház felszentelése", celebration.get('name', '')):
        if 'SzekesegyhazFelszentelése' in katolikus_data:
            possibilities.append(katolikus_data['SzekesegyhazFelszentelése'])
    
    
    if isinstance(readings_data, dict):
        possibility = readings_data
        # Székesegyház felszentelése olyan napon, ahol nálunk csak egy szent van:
        # nem az ő szövegeit kapja (pl. 05-07: Eger - Boldog Gizella)
        if (re.search("székesegyház felszentelése", celebration.get('name', '')) and
                'felszentelése' not in possibility.get('name', '')):
            possibility = katolikus_data.get('SzekesegyhazFelszentelése', possibility)
    # Van, hogy egyetlen readingsId-hez több szent is tartozik, például amikor egy napon több szentet is ünnepelhetünk. 
    # Ilyenkor valami alapján ki kell találni, hogy épp melyik szenthez tartozó olvasmányt kell használni. 
    # Ezért van a possibilities lista, amiben az összes lehetséges olvasmány benne van, és ezek közül kell kiválasztani a megfelelőt.
    else:
        

        # 6. Levenshtein-alapú fuzzy matching
        celebration_name = celebration.get('name', '')
        best_match = None
        best_ratio = 0.65  # Minimum 65% hasonlóság
        
        for possibility in possibilities:
            possibility_name = possibility.get('name', '')
            ratio = Levenshtein.ratio(celebration_name, possibility_name)
            
            if ratio > best_ratio:
                best_ratio = ratio
                best_match = possibility
        
        # 7. Ha nincs fuzzy match, regex-alapú párosítást próbál
        if not best_match:
            # Speciális regex párosítások
            pairs = [
                ["^A Szent Család", "^Szent Család"],
                ["^adventi idő", "^Adventi köznapok - december"],
                [r"^adventi idő ([0-9]{1})\. hét, vasárnap$", r"^Advent ([0-9]{1})\. vasárnapja"],
                [r"^nagyböjti idő ([0-9]{1})\. hét, vasárnap$", r"^Nagyböjt ([0-9]{1})\. vasárnapja"],
                ["Rózsafüzér Királynője", "Rózsafüzér Királynője"],
                ["Kármelhegyi Boldogasszony", "Kármelhegyi Boldogasszony"],
                ["Krisztus Király", "Évközi 34. vasárnap – Krisztus, a Mindenség Királya"],
                ["karácsony nyolcada 1. hét", "Karácsonyi idő - december"],
                [r"karácsonyi idő \d\. hét", "Karácsonyi idő - január"],
                [r"^(évközi idő ([0-9]{1,2})\. hét, vasárnap)", r"^(Évközi ([0-9]{1,2})\. vasárnap)"],
                [r"^évközi idő \d{1,2}\. hét, \w+$", r"^\d{1,2}\. évközi hét \w+"],
                ["Vasárnap Húsvét nyolcadában", "Húsvét 2. vasárnapja"],
                ["Virágvasárnap", "Virágvasárnap"],
                ["\nKrisztus feltámadása$", "Húsvétvasárnap"],
                [r"nagyböjti idő 0\. hét", "hamvazószerda után"],
                ["a bazilika felszentelése", "Székesegyház felszentelése"],
                ["főszékesegyház felszentelése", "Székesegyház felszentelése"]
            ]
            
            for pattern_celebration, pattern_possibility in pairs:
                if re.search(pattern_celebration, celebration_name):
                    for possibility in possibilities:
                        if re.search(pattern_possibility, possibility.get('name', '')):
                            best_match = possibility
                            break
                    if best_match:
                        break
        
        # 8. Ha még mindig nincs találat
        if not best_match:
                error(f"Nincs eléggé jól passzoló olvasmány. Keresett: '{celebration_name}'")
                return False
        
        # 9. Ünnep adatainak frissítése az olvasmánnyal
        possibility = best_match

    return _applyPossibility(celebration, possibility, katolikus_data)


def findOrderPossibility(
    celebration: Dict[str, Any],
    katolikus_data: Dict[str, Any],
    order_readings: Dict[str, Dict[str, Any]]
) -> Optional[Dict[str, Any]]:
    """
    Szerzetesrendi ünneplés (RR-24) olvasmánya: először a rend saját fájljából,
    aztán az általánosból, de MINDIG csak névegyezéssel. A dátumkulcs önmagában
    kevés: azon a napon máshol más szentet ünnepelnek.

    >>> data = {"05-16": {"name": "Nepomuki Szent János"}, "06-13": {"name": "Páduai Szent Antal áldozópap"}}
    >>> cel = lambda name, key: {"name": name, "readingsId": key, "local": {"id": "proba"}}
    >>> findOrderPossibility(cel("Cortonai Szent Margit", "05-16"), data, {}) is None
    True
    >>> findOrderPossibility(cel("Páduai Szent Antal az I. Rendből", "06-13"), data, {})["name"]
    'Páduai Szent Antal áldozópap'
    >>> sajat = {"proba": {"06-13": {"name": "Páduai Szent Antal", "parts": []}}}
    >>> findOrderPossibility(cel("Páduai Szent Antal", "06-13"), data, sajat)["name"]
    'Páduai Szent Antal'
    >>> findOrderPossibility(cel("Cortonai Szent Margit", "05-16"), data, sajat) is None
    True
    """
    name = celebration.get('name', '')
    key = celebration.get('readingsId')
    for source in (order_readings.get(celebration['local']['id'], {}), katolikus_data):
        entries = source.get(key, [])
        for entry in [entries] if isinstance(entries, dict) else entries:
            if sameSaint(name, entry.get('name') or ''):
                return entry
    # A forrásban elírva is előfordul ("feleszentelése")
    if re.search(r"templom fele?szentelés", name):
        return katolikus_data.get("SzekesegyhazFelszentelése")
    return None


def _applyPossibility(celebration: Dict[str, Any], possibility: Dict[str, Any],
                      katolikus_data: Dict[str, Any]) -> bool:
    """A megtalált olvasmány-bejegyzés adatainak átvétele az ünneplésbe (in-place)."""
    # Title frissítése - a rangot jelző zárójeles toldalék ("(főünnep)",
    # "(ünnep)", "(emléknap)", "(tetszés szerinti emléknap)") hasznos
    # infó, de a "köznap" és a "saját szöveg" (belső, technikai
    # típuscímke, nem liturgikus rang) csak technikai szemét a címben -
    # lásd a felhasználó visszajelzését (RR-2: "Húsvéthétfő (köznap)",
    # "Nagypéntek (saját szöveg)").
    NEM_JELZENDO_TIPUSOK = {'köznap', 'saját szöveg'}
    if possibility.get('name'):
        if celebration.get('celebrationType') in NEM_JELZENDO_TIPUSOK:
            celebration['title'] = celebration.get('name')
        else:
            celebration['title'] = (
                f"{celebration.get('name')} ({celebration.get('celebrationType')})"
            )
    
    # Parts hozzáadása
    if 'parts' in possibility:
        celebration['parts'] = possibility['parts']
        
        # Ellenőrzés: van-e többrészes struktúra?
        has_multiple_parts = any('parts' in part for part in possibility['parts'])
        
        if has_multiple_parts:
            # Parts szétbontása
            celebration['parts'] = possibility['parts'][0]['parts']
            if len(possibility['parts']) > 1:
                celebration['parts2'] = possibility['parts'][1]['parts']
                
                # Oka a parts2-nak
                if 'cause' in possibility['parts'][1]:
                    celebration['parts2cause'] = possibility['parts'][1]['cause']
        
        # Psalm szövegek generálása (verses + answer mezőkből)
        if 'parts' in celebration:
            celebration['parts'] = part_processor.merge_weekday_choice_reading(
                celebration['parts'], celebration.get('level'), celebration.get('dayofWeek'))
            celebration['parts'] = part_processor.label_vigil_readings(celebration['parts'])
            celebration['parts'] = part_processor.suppress_lenten_alleluja(
                celebration['parts'], celebration.get('season'))
            celebration['parts'] = part_processor.process_psalm_texts(celebration['parts'])
            celebration['parts'] = part_processor.process_missing_endings(celebration['parts'])
            celebration['parts'] = part_processor.remove_biography(celebration['parts'])
            celebration['parts'] = part_processor.flatten_prayer_of_the_faithful(celebration['parts'])
            celebration['parts'] = part_processor.restore_alleluja_tone_ref(celebration['parts'])
            celebration['parts'] = part_processor.restore_preface_dialogue(celebration['parts'])
            celebration['parts'] = part_processor.ensure_title_field(celebration['parts'])
        if 'parts2' in celebration:
            celebration['parts2'] = part_processor.merge_weekday_choice_reading(
                celebration['parts2'], celebration.get('level'), celebration.get('dayofWeek'))
            celebration['parts2'] = part_processor.label_vigil_readings(celebration['parts2'])
            celebration['parts2'] = part_processor.suppress_lenten_alleluja(
                celebration['parts2'], celebration.get('season'))
            celebration['parts2'] = part_processor.process_psalm_texts(celebration['parts2'])
            celebration['parts2'] = part_processor.process_missing_endings(celebration['parts2'])
            celebration['parts2'] = part_processor.remove_biography(celebration['parts2'])
            celebration['parts2'] = part_processor.flatten_prayer_of_the_faithful(celebration['parts2'])
            celebration['parts2'] = part_processor.restore_alleluja_tone_ref(celebration['parts2'])
            celebration['parts2'] = part_processor.restore_preface_dialogue(celebration['parts2'])
            celebration['parts2'] = part_processor.ensure_title_field(celebration['parts2'])

    # A katalógusból való prefációban is a szent neve álljon ("Szent N.")
    if 'parts' in celebration:
        saint = saintShortName(celebration.get('name') or '')
        celebration['parts'] = [
            _withSaintName(copy.deepcopy(part), saint) if partType(part) == 'prefáció' else part
            for part in celebration['parts']
        ]

    # A hiányzó misetételek a közös misékből. Itt a `parts` még biztosan a
    # szenté: emléknapon az addreadingstolevel10 teszi át a parts2-be.
    if possibility.get('propria') and 'parts' in celebration:
        fillFromPropria(celebration, possibility['propria'], katolikus_data)

    # Egyéb mezők másolása
    if 'excerpt' in possibility:
        celebration['teaser'] = possibility['excerpt']
    
    if 'content' in possibility:
        celebration['commentary'] = {
            "type": "object",
            "short_title": "Élete",
            "title": None,
            "text": possibility['content']
        }
    
    if 'image' in possibility:
        celebration['image'] = possibility['image']
    
    return True


def findCommentaries(celebration: Dict[str, Any], katolikus_data: Dict[str, Any]) -> None:
    """
    Kommentárok és teasers keresése az olvasmányokhoz.
    
    Ez a függvény külön kommentárokat keres az olvasmányokhoz,
    amelyeket később a felület megjelenítheti.
    
    In-place módosítja a celebration-t: hozzáadja a teaser és commentary mezőket.
    
    Args:
        celebration (Dict[str, Any]): Az ünnep adatai
        katolikus_data (Dict[str, Any]): A readings/ mappából betöltött adatok
    
    Returns:
        None
    """
    readings_id = celebration.get('readingsId')
    if not readings_id:
        return
    
    # Kommentáriák szótárában keresünk
    commentaries = katolikus_data.get('commentaries', {})
    
    for commentary_key in commentaries:
        commentary_data = commentaries[commentary_key]
        
        # Az olvasmánykód alapján keresünk
        if commentary_data.get('readingsBreviarId') == readings_id:
            # Teaser hozzáadása
            if 'teaser' in commentary_data:
                celebration['teaser'] = commentary_data['teaser'].get('text', '')

            # Image: a file name inside static/images.zip, or a full https URL
            if 'image' in commentary_data:
                celebration['image'] = commentary_data['image']

            # Commentary hozzáadása
            if 'commentary' in commentary_data:
                celebration['commentary'] = {
                    "type": "object",
                    "short_title": "Gondolatok a mai napról",
                    "title": None,
                    "text": commentary_data['commentary'].get('text', '')
                }
            
            break


def addreadingstolevel10(
    celebration: Dict[str, Any],
    katolikus_data: Dict[str, Any]
) -> Optional[bool]:
    """
    Kötelező emléknapokon (level 10, 11, 12) köznapok olvasmányainak hozzáadása.
    
    Ezeken a napokon az ünnep saját olvasmánya és a köznapi olvasmány is
    választható. Az alapértelmezés általában a köznapok, a parts2 pedig
    az ünnep saját olvasmánya.
    
    In-place módosítja a celebration-t: parts és parts2 összeállítása.
    
    Args:
        celebration (Dict[str, Any]): Az ünnep adatai
        katolikus_data (Dict[str, Any]): A readings/ mappából betöltött adatok
    
    Returns:
        Optional[bool]: None ha siker (in-place módosítás)
    """
    level = celebration.get('level', '13')
    
    # Csak kötelező emléknapok (level 10, 11, 12)
    if level not in ['10', '11', '12']:
        return None
    
    ferial_readings_id = celebration.get('ferialReadingsId')
    if not ferial_readings_id:
        error("Köznapi olvasmányoknak is kéne lenniük, de nem találjuk az azonosítójukat.")
        return False
    
    # Köznapok olvasmányainak keresése
    if ferial_readings_id not in katolikus_data:
        error(f"A köznapi olvasmányok ({ferial_readings_id}) nem találhatók meg az adatbázisunkban.")
        return False
    
    ferial_readings = None
    ferial_data = katolikus_data[ferial_readings_id]
    
    # Ha lista, megpróbáljuk kiválasztani az egyiket
    if not isinstance(ferial_data, dict):
        # Többféle köznapok között keresünk
        for item in ferial_data:
            # "Karácsonyi idő -" december VÉGÉN (29-31.) és január ELEJÉN
            # (2-5.) is előfordul (a karácsonyi idő átnyúlik az évváltáson,
            # pl. 12-31: "Karácsonyi idő - december 31.") - a hónapnév
            # korábban csak "január"-ra illeszkedett, "december"-re nem,
            # ezért nem talált a kereső pl. 12-31-nél (Szent I. Szilveszter
            # pápa, level 12 - lásd a felhasználó visszajelzését).
            if re.search(
                r"^(Karácsonyi idő - (január|december)|Adventi köznapok - december|\d{1,2}\. évközi hét)",
                item.get('name', '')
            ):
                ferial_readings = item
                break
        
        if not ferial_readings:
            error("Több köznapi olvasmányos csoport van itt, vagy csak nehéz megtalálni?")
            return False
    else:
        ferial_readings = ferial_data
    
    # Saját olvasmányok parts2-be mennek
    own_readings = True
    if 'parts' in celebration:
        celebration['parts2'] = celebration['parts']
    elif isOrderCelebration(celebration):
        # Rendi emléknap saját szöveg nélkül: csak a köznapi olvasmány (nem hiba)
        own_readings = False
    else:
        celebration['parts2'] = [{
            "teaser": "Saját olvasmányokat nem találtunk. Elnézést.",
            "text": "Saját olvasmányokat nem találtunk. Elnézést."
        }]
        error("Kéne legyen saját olvasmánya is, de csak a közös olvasmányokat találtunk meg.")
    
    if own_readings:
        celebration['parts2cause'] = "(Vagy) saját olvasmányok"

    # Köznapok lesznek az alapértelmezés (parts)
    if 'parts' in ferial_readings:
        celebration['parts'] = ferial_readings["parts"]
    
    # Psalm szövegek generálása (verses + answer mezőkből)
    if 'parts' in celebration:
        celebration['parts'] = part_processor.suppress_lenten_alleluja(
            celebration['parts'], celebration.get('season'))
        celebration['parts'] = part_processor.process_psalm_texts(celebration['parts'])
        celebration['parts'] = part_processor.process_missing_endings(celebration['parts'])
        celebration['parts'] = part_processor.remove_biography(celebration['parts'])
        celebration['parts'] = part_processor.flatten_prayer_of_the_faithful(celebration['parts'])
        celebration['parts'] = part_processor.restore_alleluja_tone_ref(celebration['parts'])
        celebration['parts'] = part_processor.restore_preface_dialogue(celebration['parts'])
        celebration['parts'] = part_processor.ensure_title_field(celebration['parts'])
    if 'parts2' in celebration:
        celebration['parts2'] = part_processor.process_psalm_texts(celebration['parts2'])
        celebration['parts2'] = part_processor.process_missing_endings(celebration['parts2'])
        celebration['parts2'] = part_processor.remove_biography(celebration['parts2'])
        celebration['parts2'] = part_processor.flatten_prayer_of_the_faithful(celebration['parts2'])
        celebration['parts2'] = part_processor.restore_alleluja_tone_ref(celebration['parts2'])
        celebration['parts2'] = part_processor.restore_preface_dialogue(celebration['parts2'])
        celebration['parts2'] = part_processor.ensure_title_field(celebration['parts2'])

    return None
