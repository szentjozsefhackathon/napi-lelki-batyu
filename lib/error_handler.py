"""
error_handler - Hibakezelés és hibanapló.

Ez a modul az alkalmazás hibáinak kezelésére és naplózására
szolgál. Minden hiba egy központi hibanapló fájlba kerül,
időbélyeggel ellátva.

A `set_context()`-tel beállított "jelenlegi kontextus" (jellemzően a
feldolgozott dátum) automatikusan bekerül minden ezután kiírt hibaüzenet
elé - így a hívóknak (reading_processor, data_transformer, stb.) nem
kell maguknak átadniuk a dátumot minden error() hívásnál.

Minden error()-ral kiírt üzenet emlékezetben is gyűlik
(get_collected_errors()), hogy a generate.py a futás végén csoportosított
összefoglalót tudjon adni, anélkül hogy újra be kellene olvasnia a
fájlt.

Tipikus használat:

    from lib import error_handler
    from lib.error_handler import error, exit_with_error

    error_handler.reset_error_log()  # futás elején
    error_handler.set_context("2024-03-02")
    error("Valami nem stimmel az olvasmánnyal")
    exit_with_error("Kritikus hiba - a program nem folytatható")
"""

import datetime
import re
import sys
from typing import Dict, List, Optional, Tuple

_current_context: Optional[str] = None
_collected_errors: List[Tuple[str, str]] = []

# Ekkora szélességre paddeljük ki a felülírt (\r-es) progress-sorokat,
# hogy egy hiba kiírása előtt teljesen eltüntethessük a maradékukat.
_OVERWRITE_LINE_WIDTH = 120

# Ismert hibaüzenet-sablonok a kódban lévő error() hívásokból: (regex,
# kategória-címke, a "részlet" formátuma a regex nevesített csoportjaiból).
# Ezekkel a summarize_errors() ugyanazt a fajta hibát (pl. "hiányzó
# olvasmánykód") egy csoportba tudja gyűjteni, függetlenül attól, hogy
# melyik konkrét kódra/ünnepre vonatkozott.
_KNOWN_ERROR_PATTERNS: List[Tuple["re.Pattern[str]", str, str]] = [
    (
        re.compile(r"^Ez az olvasmánykód \((?P<code>[^)]*)\) hiányzik a kulcsok között\. Ünnep: '(?P<name>.*)'$"),
        "Olvasmánykód hiányzik a kulcsok között",
        "{name}",
    ),
    (
        re.compile(r"^Nincs eléggé jól passzoló olvasmány\. Keresett: '(?P<name>.*)'$"),
        "Nincs eléggé jól passzoló olvasmány",
        "{name}",
    ),
    (
        re.compile(r"^A köznapi olvasmányok \((?P<code>[^)]*)\) nem találhatók meg az adatbázisunkban\.$"),
        "Köznapi olvasmányok nem találhatók az adatbázisban",
        "{code}",
    ),
]

# Általános, kódtól független heurisztika: az első idézőjeles vagy
# zárójeles rész a "részlet", a többi a "kategória" - arra az esetre,
# ha egy jövőbeli új error() hívás még nincs a fenti listában.
_GENERIC_DETAIL_PATTERN = re.compile(r"'([^']*)'|\(([^)]*)\)")


def set_context(context: Optional[str]) -> None:
    """
    A "jelenlegi kontextus" (jellemzően a feldolgozott dátum) beállítása.

    Minden ezután hívott error() ezzel a kontextussal prefixeli az
    üzenetet, hogy a hiba scrollbackben is lássa, melyik naphoz tartozik.

    Args:
        context (Optional[str]): a kontextus szövege (pl. "2024-03-02"),
            vagy None, ha nincs aktuális kontextus
    """
    global _current_context
    _current_context = context


def get_collected_errors() -> List[Tuple[str, str]]:
    """
    Az aktuális futás alatt eddig összegyűlt hibák listája.

    Returns:
        List[Tuple[str, str]]: (kontextus, hibaüzenet) páros minden
        error()-ral kiírt üzenetre; a kontextus "" ha nem volt beállítva
    """
    return list(_collected_errors)


def _generalize_message(text: str) -> Tuple[str, str]:
    """
    Egy hibaüzenet "kategória-címkére" és "részletre" bontása.

    Előbb az ismert, kódból származó sablonokat próbálja
    (_KNOWN_ERROR_PATTERNS), majd egy általános heurisztikát: az első
    idézőjeles vagy zárójeles részt veszi "részletnek", a maradékot
    (azzal a résszel kivágva) "kategóriának". Ha semmi nem illik, a
    teljes szöveg lesz a kategória, részlet nélkül - ez visszaadja a
    pontos szövegegyezés szerinti csoportosítást.

    Args:
        text (str): a nyers hibaüzenet (kontextus-prefix nélkül)

    Returns:
        Tuple[str, str]: (kategória-címke, részlet)
    """
    for pattern, label, detail_template in _KNOWN_ERROR_PATTERNS:
        match = pattern.match(text)
        if match:
            return label, detail_template.format(**match.groupdict())

    generic_match = _GENERIC_DETAIL_PATTERN.search(text)
    if generic_match:
        detail = generic_match.group(1)
        if detail is None:
            detail = generic_match.group(2)
        label = (text[:generic_match.start()] + text[generic_match.end():]).strip()
        return label, detail

    return text, ''


def summarize_errors(entries: List[Tuple[str, str]]) -> List[Tuple[str, List[Tuple[str, str]]]]:
    """
    (kontextus, hibaüzenet) páronkénti lista csoportosítása kategória
    szerint (lásd _generalize_message).

    Ugyanaz a fajta hiba (pl. "hiányzó olvasmánykód") egy csoportba
    kerül, függetlenül a konkrét kódtól/névtől - ezeket a csoporton
    belüli (kontextus, részlet) páros listája különbözteti meg.

    Args:
        entries (List[Tuple[str, str]]): (kontextus, hibaüzenet) páros
            lista, pl. get_collected_errors() vagy egy naplófájl
            beolvasásának eredménye

    Returns:
        List[Tuple[str, List[Tuple[str, str]]]]: (kategória-címke,
        [(kontextus, részlet), ...]) páronként, darabszám szerint
        csökkenő sorrendben; csoportonként a (kontextus, részlet) páros
        lista dátum (kontextus) szerint növekvő sorrendben
    """
    groups: Dict[str, List[Tuple[str, str]]] = {}
    for context, text in entries:
        label, detail = _generalize_message(text)
        groups.setdefault(label, []).append((context, detail))

    for items in groups.values():
        items.sort(key=lambda item: item[0])

    return sorted(groups.items(), key=lambda kv: -len(kv[1]))


def format_error_group(items: List[Tuple[str, str]]) -> Tuple[List[str], bool]:
    """
    Egy summarize_errors()-csoport (kontextus, részlet) páronkénti
    listájának kiírható sorokká alakítása.

    Args:
        items (List[Tuple[str, str]]): egy csoport (kontextus, részlet)
            páronkénti listája (summarize_errors eredménye)

    Returns:
        Tuple[List[str], bool]: a kiírható sorok listája (minden elem
        "{kontextus} {részlet}" alakban, üres résszel csak a kontextus),
        és egy jelző, hogy van-e legalább egy elemnek részlete - ha
        igen, a hívónak célszerű soronként kiírnia (jobban látható), ha
        nem (csak dátumok), egy sorba, elválasztóval összefűzve
    """
    lines = [f"{context} {detail}".strip() for context, detail in items]
    has_detail = any(detail for _, detail in items)
    return lines, has_detail


def reset_error_log(error_file: str = 'readings/errors.txt') -> None:
    """
    A hibanapló fájl és az emlékezetben gyűjtött hibalista kiürítése.

    Ezt a generate.py minden futás elején meghívja, hogy a
    readings/errors.txt mindig csak a LEGUTÓBBI futás problémáit
    tartalmazza, ne évekre visszamenőleg halmozódjon.

    Args:
        error_file (str): A hibanapló fájl elérési útja.
    """
    global _collected_errors
    _collected_errors = []

    try:
        with open(error_file, 'w', encoding='utf8') as f:
            pass
    except IOError as e:
        print(f"[HIBAKEZELÉS] Nem sikerült a hibanapló kiürítése: {e}")


def error(text: str, error_file: str = 'readings/errors.txt', print_immediately: bool = False) -> None:
    """
    Hibaüzenet naplózása fájlba és emlékezetben gyűjtése, opcionálisan
    azonnali konzol-kiírással.

    Ez a függvény egy hibaüzenetet mindig elment a hibanapló fájlba és
    az emlékezetben gyűjtött listába (get_collected_errors,
    summarize_errors) - ez utóbbiból a generate.py a futás végén
    csoportosított összefoglalót ad. Minden üzenet időbélyeggel lesz
    ellátva.

    A konzolra ALAPÉRTELMEZÉSBEN NEM ír azonnal - ez a futás közbeni
    rengeteg kis figyelmeztetés helyett egyetlen, folyamatosan frissülő
    progress-sort hagy a képernyőn, a figyelmeztetések pedig a futás
    végi összefoglalóban (vagy a readings/errors.txt-ben) látszanak. Ez
    biztonságos: semmi nem vész el, csak az AZONNALI konzol-láthatóság
    szűnik meg (ha a program menet közben elszakadna, a fájlban az addig
    történtek még megvannak). Kritikus hibáknál (exit_with_error) viszont
    `print_immediately=True`-val kell hívni, mert utána a program rögtön
    leáll - azt mindig azonnal látni kell.

    Ha print_immediately=True, a kiírás előtt a konzolon lecseréli az
    esetleg ott lévő, \\r-rel felülírt progress-sor maradékát, hogy a
    hiba sosem keveredjen azzal. Ha van beállított kontextus
    (set_context), az bekerül az üzenet elé.

    Args:
        text (str): A hibaüzenet szövege
        error_file (str): A hibanapló fájl elérési útja.
                         Alapértelmezés: 'readings/errors.txt'
        print_immediately (bool): Ha True, a konzolra is azonnal kiírja.
                         Alapértelmezés: False.

    Returns:
        None

    Raises:
        IOError: Ha a fájlba nem lehet írni

    Examples:
        >>> error("Hiányzó olvasmánykód: ABC123")
        # Fájlban: "[2024-03-02 21:00:00.123456] Hiányzó olvasmánykód: ABC123"
        # (konzolra nem ír, csak a futás végi összefoglalóban jelenik meg)
    """
    # Formázott üzenet időbélyeggel és (ha van) kontextussal
    timestamp = datetime.datetime.now()
    context_prefix = f"{_current_context}: " if _current_context else ""
    formatted_message = f"{context_prefix}{text}"

    _collected_errors.append((_current_context or '', text))

    if print_immediately:
        # A konzolon lévő, \r-rel felülírt progress-sor maradékának
        # törlése, mielőtt a hibát kiírnánk - így a kettő sosem keveredik
        print('\r' + ' ' * _OVERWRITE_LINE_WIDTH + '\r', end='')
        print(formatted_message)

    # Naplózás a fájlba - ez mindig megtörténik, függetlenül attól, hogy
    # a konzolra is kiírtuk-e
    try:
        with open(error_file, 'a', encoding='utf8') as f:
            f.write(f"{timestamp} -- {formatted_message}\n")
    except IOError as e:
        # Ha nem lehet írni, még a konzolra kiírjuk az eredetit
        print(f"[HIBAKEZELÉS] Nem sikerült a hibanapló írása: {e}")


def exit_with_error(text: str, error_file: str = 'readings/errors.txt', exit_code: int = 1) -> None:
    """
    Kritikus hibaüzenet kiírása és a program leállítása.

    Ez a függvény egy kritikus hibaüzenetet mind a konzolra ír ki,
    mind pedig egy hibanapló fájlba menti, majd a programot
    exit_code-dal leállítja.

    Args:
        text (str): A hibaüzenet szövege
        error_file (str): A hibanapló fájl elérési útja.
                         Alapértelmezés: 'readings/errors.txt'
        exit_code (int): A kilépési kód. Alapértelmezés: 1 (hiba)

    Returns:
        None (a függvény nem tér vissza, a program leáll)

    Examples:
        >>> exit_with_error("Hibás JSON fájl - a program nem folytatható")
        # Kiírja a hibát és sys.exit(1)-gyel leállít
    """
    # Hibakezelés az error() függvénnyel - ez kritikus, a program rögtön
    # leáll, ezért mindig azonnal látni kell a konzolon is
    error(f"KRITIKUS HIBA: {text}", error_file, print_immediately=True)

    # Program leállítása hibajelzéssel
    sys.exit(exit_code)
